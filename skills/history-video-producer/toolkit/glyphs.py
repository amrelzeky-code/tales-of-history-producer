"""Simple hieroglyph-style glyph drawings."""
GLYPHS = ["ankh", "eye", "water", "reed", "sun", "djed", "feather", "loaf", "hand", "basket", "scarab", "cobra"]


def draw_glyph(d, s, g, cx, cy, k=1.0):
    P = lambda pts: [((cx + x * k) * s, (cy + y * k) * s) for x, y in pts]
    E = lambda x0, y0, x1, y1: [(cx + x0 * k) * s, (cy + y0 * k) * s, (cx + x1 * k) * s, (cy + y1 * k) * s]
    w = int(9 * k * s)
    if g == "ankh":
        d.ellipse(E(-22, -60, 22, -10), outline=255, width=w); d.line(P([(0, -12), (0, 60)]), fill=255, width=w); d.line(P([(-38, 0), (38, 0)]), fill=255, width=w)
    elif g == "eye":
        d.arc(E(-50, -30, 50, 20), 200, 340, fill=255, width=w); d.arc(E(-50, -20, 50, 20), 20, 160, fill=255, width=w)
        d.ellipse(E(-12, -14, 12, 10), fill=255); d.line(P([(-10, 14), (-20, 50), (-36, 56)]), fill=255, width=w); d.line(P([(10, 14), (30, 50)]), fill=255, width=w)
    elif g == "water":
        d.line(P([(-55, -10), (-40, 10), (-25, -10), (-10, 10), (5, -10), (20, 10), (35, -10), (50, 10)]), fill=255, width=w)
    elif g == "reed":
        d.polygon(P([(0, 60), (-14, 0), (-6, -40), (8, -62), (14, -10), (6, 60)]), fill=255)
    elif g == "sun":
        d.ellipse(E(-40, -40, 40, 40), outline=255, width=w); d.ellipse(E(-8, -8, 8, 8), fill=255)
    elif g == "djed":
        d.line(P([(0, -60), (0, 60)]), fill=255, width=int(w * 1.6))
        for y in (-50, -32, -14): d.line(P([(-32, y), (32, y)]), fill=255, width=w)
    elif g == "feather":
        d.polygon(P([(0, 60), (-8, 20), (-14, -30), (0, -62), (12, -30), (8, 20)]), outline=255, width=w); d.line(P([(0, 60), (0, -62)]), fill=255, width=int(w * 0.6))
    elif g == "loaf":
        d.pieslice(E(-40, -20, 40, 40), 180, 360, fill=255)
    elif g == "hand":
        d.polygon(P([(-55, 10), (30, 0), (52, 6), (30, 16), (-55, 22)]), fill=255); d.line(P([(10, 2), (30, -14)]), fill=255, width=w)
    elif g == "basket":
        d.chord(E(-45, -30, 45, 40), 0, 180, fill=255); d.ellipse(E(38, -6, 56, 12), outline=255, width=w)
    elif g == "scarab":
        d.ellipse(E(-26, -36, 26, 40), fill=255); d.ellipse(E(-16, -56, 16, -30), fill=255)
        for y in (-10, 10, 30): d.line(P([(-24, y), (-46, y + 10)]), fill=255, width=w); d.line(P([(24, y), (46, y + 10)]), fill=255, width=w)
    elif g == "cobra":
        d.line(P([(-40, 50), (20, 50), (24, 30), (0, 10), (-10, -20), (0, -50)]), fill=255, width=w); d.ellipse(E(-12, -62, 14, -40), fill=255)


