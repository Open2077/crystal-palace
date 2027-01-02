// SPDX-License-Identifier: GPL-3.0-only
// The palace's walking map (the navigation people find their way by), worked out from the collision of all its world projects and written as
// navigation sectors of its own. It is NCWE-CE's own code that does both (Recast through NCWE.Core's tiles; NavigationExporter with the change of
// Open2077/NCWE-CE#13 by glitchbunny0, "write navigation where the game has none"), called without the Studio: hence this file's licence.
// Started by walkmap.py:  NavigationExport <zones.json> <folder> <project.ncwe> ...
//   folder\<the sectors, the streaming block> by their paths in the game, folder\tiles.json: every tile's triangles, for the checks and the pictures
using System.Collections.Concurrent;
using System.Collections.Immutable;
using System.Numerics;
using System.Text.Json;
using NCWE.Core;
using NCWE.Core.Navigation;
using NCWE.Formats;
using NCWE.Formats.Navigation;
using WolvenKit.Core.Compression;
using WolvenKit.RED4.Archive.IO;

CompressionSettings.Get().UseOodle = false;
var want = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement; string target = args[1];
var project = want.GetProperty("project").GetGuid();
float F(JsonElement e, int i) => e[i].GetSingle();
var zones = want.GetProperty("zones").EnumerateArray().Select(z =>
{
    var low = z.GetProperty("low"); var high = z.GetProperty("high");
    Vector3 a = new(F(low, 0), F(low, 1), F(low, 2)), b = new(F(high, 0), F(high, 1), F(high, 2));
    return new NavZone(z.GetProperty("id").GetString()!, z.GetProperty("name").GetString()!, Enum.Parse<NavZoneKind>(z.GetProperty("kind").GetString()!), (a + b) / 2, b - a, 0)
        { Agents = NavAgents.Human }.Validated();
}).ToArray();

// what one stands on and bumps into: every collision of the projects, with the box it reaches
var solids = new List<(AuthoredCollision Body, Vector3 Low, Vector3 High)>(); var ids = new HashSet<string>(StringComparer.Ordinal); int meshes = 0;
foreach (string path in args.Skip(2))
{
    var changes = ProjectStorage.Read(path).Changes; int before = solids.Count;
    foreach (var body in changes.Collisions.Values)
    {
        if (!ids.Add(body.Id)) throw new InvalidDataException($"{path}: collision {body.Id} is in two projects");
        Vector3 low = new(float.MaxValue), high = new(float.MinValue); var at = body.Transform.GameMatrix;
        foreach (var shape in body.Shapes)
        {
            if (shape.IsMesh) { meshes++; continue; }
            var m = Matrix4x4.CreateFromQuaternion(shape.Rotation) * Matrix4x4.CreateTranslation(shape.Position) * at; var half = shape.HalfExtents;
            for (int i = 0; i < 8; i++)
            {
                var p = Vector3.Transform(new Vector3((i & 1) == 0 ? -half.X : half.X, (i & 2) == 0 ? -half.Y : half.Y, (i & 4) == 0 ? -half.Z : half.Z), m);
                low = Vector3.Min(low, p); high = Vector3.Max(high, p);
            }
        }
        if (low.X <= high.X) solids.Add((body, low, high));
    }
    Console.WriteLine($"{Path.GetFileName(path)}: {solids.Count - before} collisions");
}
if (meshes > 0) Console.WriteLine($"{meshes} collision meshes are left out");

var agent = NavAgentSettings.Human; var mesher = new RecastMesher(); var tiles = new ConcurrentDictionary<string, (NavTile Tile, NavTileData Data)>(StringComparer.Ordinal);
var places = zones.Where(z => z.Kind == NavZoneKind.Rebuild).SelectMany(z => z.Tiles()).Distinct().ToArray(); int done = 0;
Parallel.ForEach(places, new ParallelOptions { MaxDegreeOfParallelism = Environment.ProcessorCount }, place =>
{
    var here = NavZones.For(zones, NavAgent.Human, place.X, place.Y);
    // (every tile's heights are counted from the same depth: its neighbours' edges then lie on the same steps)
    var tile = NavPatcher.Patch(new(place.X, place.Y, agent, null, want.GetProperty("floor").GetSingle(), want.GetProperty("roof").GetSingle(), here), new RecastMesher(), (low, high) =>
    {
        var builder = new NavCollisionBuilder(low, high, NavAgent.Human, (_, _) => null);
        foreach (var (body, a, b) in solids) if (builder.Near(a, b)) builder.Add(body.Transform, body.Shapes, body.CookedSector, NavArea.Regular);
        return builder.Build();
    });
    if (tile is not null && tile.GroundCount > 0) tiles[new NavTileKey(NavAgent.Human, place.X, place.Y, 0).ToString()] = (tile, NavTileData.From(tile, NavZones.Signature(here)));
    int n = Interlocked.Increment(ref done); if (n % 50 == 0) Console.WriteLine($"{n} of {places.Length} tiles");
});

// Only what one can walk to stays: table tops, the insides of walls and ceilings make islands of their own. "ground": points of the floors a body
// comes to out of the lifts (walkmap.py: tests/walk_palace.py), x y z as 32-bit numbers. A piece of the map with none of them under it goes, and so does
// one that is smaller than "least" square metres: what stands about on the floors.
if (want.TryGetProperty("ground", out var groundFile))
{
    var raw = File.ReadAllBytes(groundFile.GetString()!); var ground = new float[raw.Length / 4]; Buffer.BlockCopy(raw, 0, ground, 0, raw.Length);
    var names = tiles.Keys.OrderBy(k => k, StringComparer.Ordinal).ToArray(); var first = new Dictionary<string, int>(); int count = 0;
    foreach (string n in names) { first[n] = count; count += tiles[n].Tile.GroundCount; }
    var parent = Enumerable.Range(0, count).ToArray();
    int Root(int i) { while (parent[i] != i) i = parent[i] = parent[parent[i]]; return i; }
    void Join(int a, int b) { a = Root(a); b = Root(b); if (a != b) parent[a] = b; }
    // inside a tile by its neighbours, over a border by the edges that lie on it at the same height
    var borders = new Dictionary<(bool, int), List<(float From, float To, float Up, int Poly, bool Far)>>();
    foreach (string n in names)
    {
        var tile = tiles[n].Tile; int at = first[n];
        for (int i = 0; i < tile.GroundCount; i++)
            for (int c = 0; c < 3; c++)
            {
                var poly = tile.Polys[i]; int across = poly.Neighbour(c); if (across == 0) continue;
                if (across < NavTile.BorderEdge) { Join(at + i, at + across - 1); continue; }
                Vector3 a = tile.Vertices[poly.Vertex(c)], b = tile.Vertices[poly.Vertex((c + 1) % 3)]; bool alongY = MathF.Abs(a.X - b.X) < MathF.Abs(a.Y - b.Y);
                int line = (int)MathF.Round((alongY ? a.X : a.Y) * 10); bool far = alongY ? MathF.Abs(a.X - tile.Maximum.X) < .05f : MathF.Abs(a.Y - tile.Maximum.Y) < .05f;
                float p = alongY ? a.Y : a.X, q = alongY ? b.Y : b.X;
                if (!borders.TryGetValue((alongY, line), out var list)) borders[(alongY, line)] = list = [];
                list.Add((MathF.Min(p, q), MathF.Max(p, q), (a.Z + b.Z) / 2, at + i, far));
            }
    }
    foreach (var list in borders.Values)
    {
        var near = list.Where(e => !e.Far).OrderBy(e => e.From).ToArray();
        foreach (var e in list.Where(e => e.Far))
            foreach (var o in near)
            {
                if (o.From >= e.To - .01f) break;
                if (o.To > e.From + .01f && MathF.Abs(o.Up - e.Up) <= agent.Climb) Join(e.Poly, o.Poly);
            }
    }
    var reached = new HashSet<int>();
    for (int g = 0; g + 2 < ground.Length; g += 3)
    {
        var p = new Vector3(ground[g], ground[g + 1], ground[g + 2]); var (tx, ty) = NavTile.At(p.X, p.Y); string n = new NavTileKey(NavAgent.Human, tx, ty, 0).ToString();
        if (!tiles.TryGetValue(n, out var t)) continue;
        for (int i = 0; i < t.Tile.GroundCount; i++)
        {
            var poly = t.Tile.Polys[i]; Vector3 a = t.Tile.Vertices[poly.A], b = t.Tile.Vertices[poly.B], c = t.Tile.Vertices[poly.C];
            float d1 = (p.X - b.X) * (a.Y - b.Y) - (a.X - b.X) * (p.Y - b.Y), d2 = (p.X - c.X) * (b.Y - c.Y) - (b.X - c.X) * (p.Y - c.Y), d3 = (p.X - a.X) * (c.Y - a.Y) - (c.X - a.X) * (p.Y - a.Y);
            if ((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0)) continue;
            if (p.Z > MathF.Min(a.Z, MathF.Min(b.Z, c.Z)) - .5f && p.Z < MathF.Max(a.Z, MathF.Max(b.Z, c.Z)) + .5f) reached.Add(Root(first[n] + i));
        }
    }
    var wide = new Dictionary<int, float>();
    foreach (string n in names)
    {
        var tile = tiles[n].Tile;
        for (int i = 0; i < tile.GroundCount; i++)
        {
            var poly = tile.Polys[i]; Vector3 a = tile.Vertices[poly.A], b = tile.Vertices[poly.B], c = tile.Vertices[poly.C]; int r = Root(first[n] + i);
            wide[r] = wide.GetValueOrDefault(r) + MathF.Abs((b.X - a.X) * (c.Y - a.Y) - (c.X - a.X) * (b.Y - a.Y)) / 2;
        }
    }
    float least = want.GetProperty("least").GetSingle(); reached.RemoveWhere(r => wide[r] < least);
    int gone = 0; var size = new Dictionary<int, int>();
    foreach (string n in names)
    {
        var tile = tiles[n].Tile; var (triangles, links) = NavTileBuilder.Sources(tile); var keep = Enumerable.Range(0, triangles.Length).Where(i => reached.Contains(Root(first[n] + i))).ToArray();
        foreach (int i in keep) { int r = Root(first[n] + i); size[r] = size.GetValueOrDefault(r) + 1; }
        if (keep.Length == triangles.Length) continue;
        gone += triangles.Length - keep.Length;
        if (keep.Length == 0) { tiles.TryRemove(n, out _); continue; }
        // (the vertices nobody uses any more go too)
        var number = new Dictionary<int, int>(); var vertices = new List<Vector3>(); int V(int v) { if (!number.TryGetValue(v, out int w)) { number[v] = w = vertices.Count; vertices.Add(tile.Vertices[v]); } return w; }
        var left = keep.Select(i => triangles[i] with { A = V(triangles[i].A), B = V(triangles[i].B), C = V(triangles[i].C) }).ToArray();
        var made = NavTileBuilder.Build(tile.X, tile.Y, agent, tile.Minimum.Z, tile.Maximum.Z, vertices, left, links);
        tiles[n] = (made, NavTileData.From(made, tiles[n].Data.Source));
    }
    Console.WriteLine($"{gone} triangles nobody can walk to are gone; {reached.Count} separate pieces stay, the largest {string.Join(", ", size.Values.OrderDescending().Take(8))} triangles; {reached.Sum(r => wide[r]):0} m2 in all");
}

var export = NavigationExporter.Build(_ => null, project, tiles.ToDictionary(t => t.Key, t => t.Value.Data, StringComparer.Ordinal));
foreach (string skipped in export.Skipped) Console.WriteLine("LEFT OUT: " + skipped);
void Put(string path, byte[] bytes)
{
    string file = Path.Combine(target, path.Replace('\\', '/')); Directory.CreateDirectory(Path.GetDirectoryName(file)!); File.WriteAllBytes(file, bytes);
}
foreach (var file in export.Files) Put(file.Path, file.Bytes);
var world = WorldResourceWriter.Build(project, [], new Dictionary<ulong, ExportMeshInfo>(), navigation: export.Sectors);
foreach (var resource in world.Resources)
{
    using var stream = new MemoryStream(); using (var writer = new CR2WWriter(stream, System.Text.Encoding.UTF8, true)) writer.WriteFile(resource.File);
    Put(resource.Path, stream.ToArray());
}
File.WriteAllText(Path.Combine(target, "tiles.json"), JsonSerializer.Serialize(new
{
    block = world.BlockPath, sectors = export.Sectors.Select(s => new { path = s.Path, tiles = s.Tiles, low = new[] { s.Streaming.Min.X, s.Streaming.Min.Y, s.Streaming.Min.Z }, high = new[] { s.Streaming.Max.X, s.Streaming.Max.Y, s.Streaming.Max.Z } }),
    tiles = tiles.OrderBy(t => t.Key, StringComparer.Ordinal).Select(t => new
    {
        key = t.Key, x = t.Value.Tile.X, y = t.Value.Tile.Y, low = t.Value.Tile.Minimum.Z, high = t.Value.Tile.Maximum.Z,
        v = t.Value.Tile.Vertices.SelectMany(v => new[] { MathF.Round(v.X, 3), MathF.Round(v.Y, 3), MathF.Round(v.Z, 3) }),
        t = t.Value.Tile.Polys.Take(t.Value.Tile.GroundCount).SelectMany(p => new int[] { p.A, p.B, p.C, p.NeighbourA, p.NeighbourB, p.NeighbourC })
    })
}));
Console.WriteLine($"{tiles.Count} tiles, {tiles.Values.Sum(t => t.Tile.GroundCount)} triangles, {export.Sectors.Count} sectors; block {world.BlockPath}");
