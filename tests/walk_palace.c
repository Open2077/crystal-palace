/* walk_palace.c (r44): a body walks out of every lift and through the whole palace -- where can it fall?
 *
 *     walk_palace <boxes> <seeds> <out>      (walk_palace.py writes the two files, and reads the third)
 *
 * boxes: int32 n, then n times 21 doubles: middle, half sizes, the axes (3 x 3, row by row), lower and upper corner in the world.
 * seeds: int32 n, then n times 3 doubles: places to start from, a hand's breadth over the floor.
 * out:   "F x y z drop"   from here one more step is a fall of DROP metres (-1: nothing at all below), for a body 50 cm wide
 *        "P x y z"        a place one can stand, every metre
 *
 * The boxes become voxels of 10 cm, chunk by chunk, as the walk gets there; the walk is a flood fill over the levels one can
 * stand on: 50 cm up, 2.5 m down, clear from 60 cm to 1.7 m over the floor and 20 cm round the body. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define S 0.1                      /* a voxel */
#define NC 256                     /* a chunk: 25.6 m square ... */
#define NZ 128                     /* ... and 12.8 m high; */
#define MG 8                       /* what is looked at round it, */
#define BELOW 120                  /* under it, */
#define ABOVE 40                   /* and over it */
#define W (NC + 2 * MG)
#define H (BELOW + NZ + ABOVE)
#define WORDS ((H + 63) / 64)
#define UP 5
#define DOWN 6                     /* as far down it is a step, */
#define SAFE 25                    /* as far a jump, farther a fall */
#define HEAD 17
#define RADIUS 2                   /* walls: 20 cm round the body */
#define RIM 2                      /* a floor within 20 cm of its middle carries it */
#define LEVELS 6                   /* floors over each other in one column of one chunk */
#define GX 64
#define GZ 80                      /* the palace: 1,638 m square and 1,024 m high from ORIGIN on */

typedef struct { double c[3], h[3], m[9], lo[3], hi[3]; } Box;
typedef struct {
    int x, y, z;
    int16_t *level;                /* NC x NC x LEVELS: where one has stood */
    uint8_t *count;
    int *todo, n, room, head;      /* places to go on from */
    uint64_t *col;                 /* the voxels, one bit each, a column after the other */
} Chunk;

static const double ORIGIN[3] = {-16000.0, 9500.0, 14600.0};
static Box *box;
static int boxes;
static int *cell[GX][GX][GZ], cells[GX][GX][GZ];               /* which boxes touch which chunk */
#define TABLE 65536
static Chunk *table[TABLE], **list;
static int chunks;

static Chunk *chunk(int x, int y, int z) {
    unsigned h = ((unsigned)x * 73856093u ^ (unsigned)y * 19349663u ^ (unsigned)z * 83492791u) & (TABLE - 1);
    for (; table[h]; h = (h + 1) & (TABLE - 1))
        if (table[h]->x == x && table[h]->y == y && table[h]->z == z) return table[h];
    Chunk *c = calloc(1, sizeof *c);
    c->x = x; c->y = y; c->z = z;
    c->level = malloc(NC * NC * LEVELS * sizeof *c->level);
    c->count = calloc(NC * NC, 1);
    table[h] = c;
    list = realloc(list, (chunks + 1) * sizeof *list);
    return list[chunks++] = c;
}

static int stood(const Chunk *c, int i, int j, int k) {
    int id = i * NC + j;
    for (int t = 0; t < c->count[id]; t++) if (abs(c->level[id * LEVELS + t] - k) <= 2) return 1;
    return 0;
}

static void go(Chunk *c, int i, int j, int k) {
    if (stood(c, i, j, k)) return;
    if (c->n == c->room) {
        if (c->head > c->room / 2) { memmove(c->todo, c->todo + c->head, (c->n - c->head) * sizeof(int)); c->n -= c->head; c->head = 0; }
        else { c->room = c->room ? c->room * 2 : 1024; c->todo = realloc(c->todo, c->room * sizeof(int)); }
    }
    c->todo[c->n++] = (i << 20) | (j << 10) | k;
}

static inline uint64_t *column(const Chunk *c, int i, int j) { return c->col + ((size_t)(i + MG) * W + j + MG) * WORDS; }
static inline int is(const uint64_t *c, int e) { return e >= 0 && e < H && (c[e >> 6] >> (e & 63) & 1); }
static int top(const uint64_t *c, int from) {                  /* the highest level, FROM at most, that one can stand on; -1: none */
    for (int t = from; t > 0; t--) if (is(c, t - 1) && !is(c, t)) return t;
    return -1;
}

static void voxels(Chunk *c) {
    static int *mark, stamp;
    if (!mark) mark = calloc(boxes + 1, sizeof *mark);
    stamp++;
    c->col = calloc((size_t)W * W * WORDS, sizeof *c->col);
    double o[3] = {ORIGIN[0] + (c->x * NC - MG) * S, ORIGIN[1] + (c->y * NC - MG) * S, ORIGIN[2] + (c->z * NZ - BELOW) * S};
    int size[3] = {W, W, H};
    for (int X = c->x - 1; X <= c->x + 1; X++) for (int Y = c->y - 1; Y <= c->y + 1; Y++) for (int Z = c->z - 1; Z <= c->z + 1; Z++) {
        if (X < 0 || Y < 0 || Z < 0 || X >= GX || Y >= GX || Z >= GZ) continue;
        for (int q = 0; q < cells[X][Y][Z]; q++) {
            int b_ = cell[X][Y][Z][q], a[3], z[3], out = 0;
            if (mark[b_] == stamp) continue;
            mark[b_] = stamp;
            const Box *b = box + b_;
            double half[3];
            for (int k = 0; k < 3; k++) {
                half[k] = b->h[k] > S * 0.55 ? b->h[k] : S * 0.55;             /* never thinner than a voxel */
                a[k] = (int)floor((b->lo[k] - o[k]) / S) - 1;
                z[k] = (int)floor((b->hi[k] - o[k]) / S) + 2;
                if (a[k] < 0) a[k] = 0;
                if (z[k] > size[k]) z[k] = size[k];
                if (a[k] >= z[k]) out = 1;
            }
            if (out) continue;
            for (int i = a[0]; i < z[0]; i++) for (int j = a[1]; j < z[1]; j++) {
                double dx = o[0] + (i + 0.5) * S - b->c[0], dy = o[1] + (j + 0.5) * S - b->c[1], t0 = -1e9, t1 = 1e9;
                int in = 1;
                for (int k = 0; k < 3 && in; k++) {                            /* the run of z inside the box: three slabs */
                    double p = dx * b->m[k] + dy * b->m[3 + k], g = b->m[6 + k];
                    if (fabs(g) < 1e-9) { in = fabs(p) <= half[k]; continue; }
                    double u = (-half[k] - p) / g, v = (half[k] - p) / g;
                    if (u > v) { double t = u; u = v; v = t; }
                    if (u > t0) t0 = u;
                    if (v < t1) t1 = v;
                }
                if (!in || t1 < t0) continue;
                int e0 = (int)ceil((b->c[2] + t0 - o[2]) / S - 0.5), e1 = (int)floor((b->c[2] + t1 - o[2]) / S - 0.5);
                if (e0 < a[2]) e0 = a[2];
                if (e1 >= z[2]) e1 = z[2] - 1;
                uint64_t *col = c->col + ((size_t)i * W + j) * WORDS;
                for (int e = e0; e <= e1; e++) col[e >> 6] |= 1ull << (e & 63);
            }
        }
    }
}

static void *load(const char *name, size_t size, int *n) {
    FILE *f = fopen(name, "rb");
    void *p = NULL;
    if (!f || fread(n, 4, 1, f) != 1 || !(p = malloc(*n * size + 1)) || fread(p, size, *n, f) != (size_t)*n) { fprintf(stderr, "walk_palace: cannot read %s\n", name); exit(2); }
    fclose(f);
    return p;
}

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "walk_palace <boxes> <seeds> <out>\n"); return 2; }
    int seeds;
    box = load(argv[1], sizeof *box, &boxes);
    double *seed = load(argv[2], 3 * sizeof(double), &seeds), span[3] = {NC * S, NC * S, NZ * S};
    for (int i = 0; i < boxes; i++) {
        int a[3], z[3];
        for (int k = 0; k < 3; k++) { a[k] = (int)floor((box[i].lo[k] - ORIGIN[k]) / span[k]); z[k] = (int)floor((box[i].hi[k] - ORIGIN[k]) / span[k]); }
        for (int x = a[0]; x <= z[0]; x++) for (int y = a[1]; y <= z[1]; y++) for (int w = a[2]; w <= z[2]; w++) {
            if (x < 0 || y < 0 || w < 0 || x >= GX || y >= GX || w >= GZ) continue;
            int n = cells[x][y][w]++;
            if ((n & (n - 1)) == 0) cell[x][y][w] = realloc(cell[x][y][w], (n ? n * 2 : 1) * sizeof(int));
            cell[x][y][w][n] = i;
        }
    }
    int disc[64][2], nd = 0;
    for (int a = -RADIUS; a <= RADIUS; a++) for (int b = -RADIUS; b <= RADIUS; b++) if (a * a + b * b <= RADIUS * RADIUS + 0.5) { disc[nd][0] = a; disc[nd++][1] = b; }
    for (int i = 0; i < seeds; i++) {
        int g[3];
        for (int k = 0; k < 3; k++) g[k] = (int)floor((seed[3 * i + k] - ORIGIN[k]) / S + (k == 2 ? 0.5 : 0.0));
        go(chunk(g[0] / NC, g[1] / NC, g[2] / NZ), g[0] % NC, g[1] % NC, g[2] % NZ);
    }
    FILE *out = fopen(argv[3], "w");
    if (!out) return 2;
    long falls = 0, places = 0;
    for (int busy = 1; busy;) {
        busy = 0;
        for (int ci = 0; ci < chunks; ci++) {
            Chunk *c = list[ci];
            if (c->head == c->n) continue;
            busy = 1;
            voxels(c);
            while (c->head < c->n) {
                int v = c->todo[c->head++], i = v >> 20, j = v >> 10 & 1023, k = v & 1023, here = k + BELOW, id = i * NC + j;
                if (stood(c, i, j, k) || c->count[id] >= LEVELS) continue;
                c->level[id * LEVELS + c->count[id]++] = (int16_t)k;
                places++;
                for (int way = 0; way < 4; way++) {
                    int a = i + (way == 0) - (way == 1), b = j + (way == 2) - (way == 3), hit = 0;
                    for (int q = 0; q < nd && !hit; q++) {                     /* a wall: between a high step and the head */
                        const uint64_t *n = column(c, a + disc[q][0], b + disc[q][1]);
                        for (int e = here + UP + 1; e < here + HEAD; e++) if (is(n, e)) { hit = 1; break; }
                    }
                    const uint64_t *n = column(c, a, b);
                    if (hit || is(n, here + UP)) continue;
                    int t = top(n, here + UP), to = t;
                    if (t < here - DOWN) {
                        int rim = -1;                                          /* (a slit its feet bridge?) */
                        for (int q = 0; q < nd; q++) if (abs(disc[q][0]) <= RIM && abs(disc[q][1]) <= RIM) {
                            int u = top(column(c, a + disc[q][0], b + disc[q][1]), here + UP);
                            if (u >= here - DOWN && u > rim) rim = u;
                        }
                        if (rim >= 0) to = rim < here ? rim : here;
                        else if (t < 0 || here - t > SAFE) {
                            fprintf(out, "F %.2f %.2f %.2f %.1f\n", ORIGIN[0] + (c->x * NC + a + 0.5) * S, ORIGIN[1] + (c->y * NC + b + 0.5) * S,
                                    ORIGIN[2] + (c->z * NZ + k) * S, t < 0 ? -1.0 : (here - t) * S);
                            falls++;
                            continue;
                        }
                    }
                    int x = c->x * NC + a, y = c->y * NC + b, z = c->z * NZ + to - BELOW;
                    if (x < 0 || y < 0 || z < 0) continue;
                    go(chunk(x / NC, y / NC, z / NZ), x % NC, y % NC, z % NZ);
                }
            }
            free(c->col);
            c->col = NULL;
        }
    }
    for (int ci = 0; ci < chunks; ci++) for (int i = 5; i < NC; i += 10) for (int j = 5; j < NC; j += 10) for (int t = 0; t < list[ci]->count[i * NC + j]; t++)
        fprintf(out, "P %.2f %.2f %.2f\n", ORIGIN[0] + (list[ci]->x * NC + i + 0.5) * S, ORIGIN[1] + (list[ci]->y * NC + j + 0.5) * S,
                ORIGIN[2] + (list[ci]->z * NZ + list[ci]->level[(i * NC + j) * LEVELS + t]) * S);
    fclose(out);
    fprintf(stderr, "walk_palace: %.0f m2 walked in %d chunks, %ld places to fall from\n", places * S * S, chunks, falls);
    return 0;
}
