# -*- coding: utf-8 -*-
"""Mirai Times daily edition — drawing helpers (Pillow). Same look as the front page of the kit: paper, ink, serif body, vertical setting.
Vertical text needs Pillow's Raqm layout (libraqm + fribidi + harfbuzz) and the Noto CJK fonts."""
import math, os, json, random
from PIL import Image, ImageDraw, ImageFont, features

PAPER = (232, 227, 213); INK = (30, 28, 26); GREY = (120, 116, 108); LIGHT = (196, 190, 176); RED = (150, 38, 30); BLUE = (40, 70, 130)
FONT_DIRS = ["/usr/share/fonts/opentype/noto/", "/usr/share/fonts/noto-cjk/", "/usr/share/fonts/truetype/noto/"]
_fonts = {}


def _font_file(family, weight):
    for w in (weight, "Bold" if weight in ("Black", "SemiBold", "Medium") else "Regular", "Regular"):
        for d in FONT_DIRS:
            p = os.path.join(d, "Noto%sCJK-%s.ttc" % (family, w))
            if os.path.exists(p): return p
    raise SystemExit("Noto %s CJK font not found (install fonts-noto-cjk and fonts-noto-cjk-extra)" % family)


def font(family, weight, size):
    k = (family, weight, int(round(size)))
    if k not in _fonts: _fonts[k] = ImageFont.truetype(_font_file(family, weight), k[2], index=0)
    return _fonts[k]
def serif(w, s): return font("Serif", w, s)
def sans(w, s): return font("Sans", w, s)


def require_layout():
    if not features.check("raqm"): raise SystemExit("Pillow has no Raqm layout: vertical text cannot be set (install libfribidi0 and libharfbuzz0b)")


NO_START = "、。，．）」』！？"; NO_END = "（「『"


class Page:
    """a drawing surface with the page's conventions. (ox, oy) = where this surface sits on the page, so page coordinates can be used directly"""
    def __init__(self, w, h, ox=0, oy=0, bg=PAPER): self.im = Image.new("RGB", (w, h), bg); self.d = ImageDraw.Draw(self.im); self.ox, self.oy, self.w, self.h = ox, oy, w, h
    def P(self, x, y): return (x - self.ox, y - self.oy)
    def text(self, xy, s, f, fill=INK, anchor="lm"): self.d.text(self.P(*xy), s, font=f, fill=fill, anchor=anchor)
    def vtext(self, xy, s, f, fill=INK): self.d.text(self.P(*xy), s, font=f, fill=fill, direction="ttb", anchor="mt")
    def rule(self, x0, y0, x1, y1, w=2, fill=INK): self.d.line(self.P(x0, y0) + self.P(x1, y1), fill=fill, width=w)
    def box(self, x0, y0, x1, y1, w=3, fill=None, outline=INK): self.d.rectangle(self.P(x0, y0) + self.P(x1, y1), outline=outline, width=w, fill=fill)
    def bar(self, x0, y0, x1, y1, s, f): self.d.rectangle(self.P(x0, y0) + self.P(x1, y1), fill=INK); self.text(((x0 + x1) / 2, (y0 + y1) / 2), s, f, PAPER, "mm")
    def paste(self, im, x, y): self.im.paste(im, tuple(int(round(v)) for v in self.P(x, y)))
    def fit_text(self, xy, s, family, weight, size, max_w, fill=INK, anchor="lm"):
        """horizontal text, shrunk until it fits max_w"""
        f = font(family, weight, size)
        while f.getlength(s) > max_w and size > 8: size -= 1; f = font(family, weight, size)
        self.text(xy, s, f, fill, anchor); return size
    def vhead(self, x, y0, y1, s, family, weight, size, fill=INK):
        """one vertical line, shrunk so that it fits between y0 and y1"""
        size = min(size, int((y1 - y0) / max(1, len(s)))); self.vtext((x, y0), s, font(family, weight, size), fill); return size
    def vflow(self, x0, x1, y0, y1, text, f, pitch, draw=True):
        """vertical body text, columns from right to left. Returns the number of characters that fitted"""
        size = f.size; n = max(1, int((y1 - y0) // size)); x = x1 - pitch / 2; i = 0
        while i < len(text) and x - size / 2 >= x0 - 0.5:
            j = min(len(text), i + n)
            if j < len(text) and text[j] in NO_START: j += 1                    # hang a closing mark below the column instead of starting the next one with it
            elif j < len(text) and j - i > 1 and text[j - 1] in NO_END: j -= 1  # do not leave an opening bracket at the foot
            if draw: self.vtext((x, y0), text[i:j], f)
            i = j; x -= pitch
        return i


def capacity(x0, x1, y0, y1, size, pitch):
    cols = 0; x = x1 - pitch / 2
    while x - size / 2 >= x0 - 0.5: cols += 1; x -= pitch
    return cols * max(1, int((y1 - y0) // size))


# ───────── weather symbols
def icon(kind, S=128, bg=PAPER):
    im = Image.new("RGB", (S, S), bg); d = ImageDraw.Draw(im); k = S / 128.0; w = max(2, int(round(6 * k))); c = S / 2
    def sun(cx, cy, r):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=INK, width=w)
        for i in range(8): a = i * math.pi / 4; d.line((cx + (r + 9 * k) * math.cos(a), cy + (r + 9 * k) * math.sin(a), cx + (r + 22 * k) * math.cos(a), cy + (r + 22 * k) * math.sin(a)), fill=INK, width=w)
    def cloud(cx, cy, s):
        for (dx, dy, r) in ((-0.55, 0.15, 0.42), (0.0, -0.12, 0.55), (0.55, 0.15, 0.42), (0.0, 0.25, 0.5)): d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s * 0.8, cx + dx * s + r * s, cy + dy * s + r * s * 0.8), fill=bg, outline=INK, width=w)
        d.ellipse((cx - 0.72 * s, cy - 0.10 * s, cx + 0.72 * s, cy + 0.46 * s), fill=bg)
    if kind == "sun": sun(c, c, 26 * k)
    elif kind == "cloud": cloud(c, c, 44 * k)
    elif kind == "partly": sun(c + 20 * k, c - 18 * k, 20 * k); cloud(c - 8 * k, c + 14 * k, 38 * k)
    elif kind == "fog":
        cloud(c, c - 18 * k, 40 * k)
        for i in range(3): d.line(((22 + i * 6) * k, c + (28 + i * 14) * k, S - (22 + i * 6) * k, c + (28 + i * 14) * k), fill=INK, width=w)
    elif kind in ("rain", "sleet"):
        s = 40 * k; cy = c - 6 * k; d.pieslice((c - s, cy - s, c + s, cy + s), 180, 360, outline=INK, width=w); d.line((c, cy, c, cy + s * 0.95), fill=INK, width=w); d.arc((c - s * 0.32, cy + s * 0.62, c, cy + s * 1.15), 0, 180, fill=INK, width=w)
    elif kind == "snow":
        for i in range(6):
            a = i * math.pi / 3; d.line((c, c, c + 40 * k * math.cos(a), c + 40 * k * math.sin(a)), fill=INK, width=w)
            for sgn in (-1, 1):
                b = a + sgn * 0.75; mx, my = c + 26 * k * math.cos(a), c + 26 * k * math.sin(a); d.line((mx, my, mx + 13 * k * math.cos(b), my + 13 * k * math.sin(b)), fill=INK, width=max(2, int(4 * k)))
    elif kind == "thunder":
        cloud(c, c - 20 * k, 42 * k); d.polygon([(c + 6 * k, c + 6 * k), (c - 20 * k, c + 40 * k), (c - 2 * k, c + 40 * k), (c - 14 * k, c + 62 * k), (c + 22 * k, c + 26 * k), (c + 4 * k, c + 26 * k), (c + 16 * k, c + 6 * k)], fill=INK)
    return im


ICON_OF = {0: "sun", 1: "partly", 2: "cloud", 3: "fog", 4: "rain", 5: "sleet", 6: "snow", 7: "thunder", 8: "sun", 9: "partly"}


def moon_disc(S, frac, sky=None):
    """the Moon at phase frac (0 = new, 0.5 = full), seen from the northern hemisphere. sky = background colour (None = paper)"""
    SS = S * 3; bg = PAPER if sky is None else sky; dark = INK if sky is None else (58, 55, 52); lit = PAPER
    im = Image.new("RGB", (SS, SS), bg); px = im.load(); c = SS / 2; R = SS * 0.45; ph = 2 * math.pi * (frac % 1.0)
    for y in range(SS):
        ny = (y - c) / R
        if abs(ny) >= 1: continue
        hw = math.sqrt(1 - ny * ny)
        for x in range(int(c - R * hw), int(c + R * hw) + 1):
            nx = (x - c) / R; on = (nx > math.cos(ph) * hw) if ph <= math.pi else (nx < -math.cos(ph) * hw)
            px[x, y] = lit if on else dark
    d = ImageDraw.Draw(im); d.ellipse((c - R, c - R, c + R, c + R), outline=INK if sky is None else LIGHT, width=max(3, SS // 60))
    return im.resize((S, S), Image.LANCZOS)


# ───────── Japanese patterns for the event pictures (light lines on paper)
def pattern(kind, w, h, seed=0):
    im = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(im); col = LIGHT; rng = random.Random(seed)
    if kind == "seigaiha":
        r = 34; row = 0; y = h + r
        while y > -r:
            x = -r + (r if row % 2 else 0)
            while x < w + r:
                for k in range(4): rr = r - k * 8; d.arc((x - rr, y - rr, x + rr, y + rr), 180, 360, fill=col, width=3)
                x += 2 * r
            y -= r // 2 + 2; row += 1
    elif kind == "shippo":
        r = 30; y = 0
        while y < h + r:
            x = 0
            while x < w + r: d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=3); d.ellipse((x, y, x + 2 * r, y + 2 * r), outline=col, width=3); x += 2 * r
            y += 2 * r
    elif kind == "ichimatsu":
        s = 40
        for iy in range(h // s + 1):
            for ix in range(w // s + 1):
                if (ix + iy) % 2 == 0: d.rectangle((ix * s, iy * s, ix * s + s - 1, iy * s + s - 1), fill=(214, 208, 194))
    elif kind == "asanoha":
        s = 48; hh = s * math.sqrt(3) / 2; iy = -1
        while iy * hh < h + hh:
            for ix in range(-1, int(w / s) + 2):
                x0 = ix * s + (s / 2 if iy % 2 else 0); y0 = iy * hh
                for (ax, ay, bx, by) in ((0, 0, s, 0), (0, 0, s / 2, hh), (s, 0, s / 2, hh)): d.line((x0 + ax, y0 + ay, x0 + bx, y0 + by), fill=col, width=2)
                cx, cy = x0 + s / 2, y0 + hh / 3
                for (ax, ay) in ((0, 0), (s, 0), (s / 2, hh)): d.line((cx, cy, x0 + ax, y0 + ay), fill=col, width=2)
                cx2, cy2 = x0 + s, y0 + hh * 2 / 3
                for (ax, ay) in ((s, 0), (s / 2, hh), (s * 1.5, hh)): d.line((cx2, cy2, x0 + ax, y0 + ay), fill=col, width=2)
            iy += 1
    elif kind == "hoshi":
        for _ in range(520):                                    # the Milky Way: a dense band running across
            t = rng.random(); x = t * w + rng.gauss(0, 12); y = h * (0.92 - 0.84 * t) + rng.gauss(0, 34); r = rng.choice((1, 1, 1, 2, 2, 3)); d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        for _ in range(36):
            x, y, r = rng.random() * w, rng.random() * h, rng.choice((5, 6, 8))
            d.polygon([(x + r * math.cos(a * math.pi / 4) * (1 if a % 2 == 0 else 0.35), y + r * math.sin(a * math.pi / 4) * (1 if a % 2 == 0 else 0.35)) for a in range(8)], fill=(180, 174, 160))
    elif kind == "yuki":
        for _ in range(70):
            x, y, r = rng.random() * w, rng.random() * h, rng.choice((7, 9, 12, 16))
            for i in range(6): a = i * math.pi / 3; d.line((x, y, x + r * math.cos(a), y + r * math.sin(a)), fill=col, width=2)
        for _ in range(160): x, y = rng.random() * w, rng.random() * h; d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=col)
    return im


# ───────── world map
_land = None
def land():
    global _land
    if _land is None:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "land.json")))
        _land = [[(p[i], p[i + 1]) for i in range(0, len(p), 2)] for p in d["polygons"]]
    return _land


class WorldMap:
    """Mercator, cut in the mid-Atlantic so that East Asia sits near the middle. lon0 = longitude of the left edge"""
    def __init__(self, w, lon0=-30.0, lat_s=-52.0, lat_n=66.0):
        self.w, self.lon0, self.k = w, lon0, w / 360.0
        self.yn, self.ys = self._merc(lat_n), self._merc(lat_s); self.h = int(round((self.yn - self.ys) * self.k))
    @staticmethod
    def _merc(lat): return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
    def xy(self, lon, lat):
        while lon < self.lon0: lon += 360.0
        while lon >= self.lon0 + 360.0: lon -= 360.0
        return (lon - self.lon0) * self.k, (self.yn - self._merc(max(-80.0, min(80.0, lat)))) * self.k
    def draw(self, sea=PAPER, fill=(206, 200, 186), line=GREY):
        SS = 3; im = Image.new("RGB", (self.w * SS, self.h * SS), sea); d = ImageDraw.Draw(im)
        for poly in land():
            for shift in (0.0, 360.0):                          # each outline twice: as it is and one turn to the east — the picture's edge does the cutting
                pts = [((lon + shift - self.lon0) * self.k * SS, (self.yn - self._merc(max(-80.0, min(80.0, lat)))) * self.k * SS) for lon, lat in poly]
                if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > self.w * SS: continue
                d.polygon(pts, fill=fill, outline=line)
        for lat in (0.0,): y = (self.yn - self._merc(lat)) * self.k * SS; d.line((0, y, self.w * SS, y), fill=LIGHT, width=2)      # the equator
        return im.resize((self.w, self.h), Image.LANCZOS)
