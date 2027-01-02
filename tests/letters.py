"""How much room words take in the picture of a table (r45): the letters' widths of the interface's typeface (Rajdhani Medium, thousandths of
its size; Chakra Petch is taken as a fifth wider), and whether a word is cut off at the picture's rim or lies over another."""
FIRST = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"
WIDE = [254, 237, 337, 675, 511, 724, 603, 186, 290, 290, 404, 535, 194, 312, 194, 400, 520, 322, 482, 500, 526, 489, 505, 395, 526, 505, 194, 194, 528, 542, 542, 471, 751, 540, 549,
        541, 556, 480, 457, 541, 572, 241, 505, 538, 451, 705, 581, 553, 526, 560, 537, 555, 427, 554, 506, 797, 514, 500, 493, 297, 400, 297, 479, 372, 277, 507, 510, 399, 510, 492, 318,
        510, 512, 221, 221, 443, 221, 777, 512, 500, 510, 507, 323, 433, 349, 512, 431, 686, 427, 463, 418, 303, 214, 303, 535]
WIDTH = dict(zip(FIRST, WIDE))


def width(text, size, led=False):
    return sum(WIDTH.get(c, 540) for c in text) / 1000 * size * (1.2 if led else 1.0)


def size_of(cls):
    """the classes of ui/table.rml, in dp"""
    for name, size in (("huge", 54), ("big", 34), ("dim", 18)):
        if name in cls: return size
    return 21


def boxes(labels, say, keys, w, h, low=False):
    """labels: (text, class, x in %, y in %, pixels high or None) -> [(text, left, top, right, bottom)] as they stand in a picture of w x h;
    low: the dealer's words and the help stand at its bottom (ui/table.rml: .low)"""
    dp, out = h / 1080, []
    for text, cls, x, y, px in labels:
        size = px or size_of(cls) * dp
        half = width(text, size, "led" in cls) / 2
        out.append((text, x / 100 * w - half, y / 100 * h - size * 0.42, x / 100 * w + half, y / 100 * h + size * 0.42))
    for text, size, top, high in ((say, 28, 1080 - 92 - 34 if low else 44, 34), (keys, 19, 1080 - 44 - 24 if low else 84, 24)):
        if text:
            half = width(text, size * dp) / 2
            out.append((text, w / 2 - half, top * dp, w / 2 + half, (top + high) * dp))
    return out


def troubles(bs, w, h, plates=()):
    """plates: (word, left, top, right, bottom), what is to be read and pressed: no words over them"""
    bad = []
    for name, l, t, r, b in plates:
        for a in bs:
            over = max(0, min(a[3], r) - max(a[1], l)) * max(0, min(a[4], b) - max(a[2], t))
            if over > 0.12 * (r - l) * (b - t): bad.append('"%s" lies over the plate %s' % (a[0], name))
    for i, a in enumerate(bs):
        if a[1] < 0 or a[2] < 0 or a[3] > w or a[4] > h: bad.append('"%s" is cut off at the rim' % a[0])
        for b in bs[i + 1:]:
            if min(a[3], b[3]) - max(a[1], b[1]) > 1 and min(a[4], b[4]) - max(a[2], b[2]) > 0.15 * min(a[4] - a[2], b[4] - b[2]): bad.append('"%s" lies over "%s"' % (b[0], a[0]))
    return bad
