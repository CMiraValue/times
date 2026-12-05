# -*- coding: utf-8 -*-
"""Mirai Times daily edition — the back-page block (b<slot>.png, 1520 x 1254): today's horoscope ranking + tonight's sky over Tokyo.
The horoscope uses the same stars as the front page's fortune box (the kit's MiraiTimesPress._Stars); the sky is computed with PyEphem (sky.py).
Everything depends on the date only, so every world shows the same block."""
import json, math, os, hashlib, random
from PIL import Image, ImageDraw
from draw import Page, serif, sans, moon_disc, PAPER, INK, GREY, LIGHT, RED, BLUE
import content, sky

BK_W, BK_H = 1520, 1254
HERE = os.path.dirname(os.path.abspath(__file__))
NO_START = "、。，．・：；？！ー）］｝」』】〕〉》ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ…"
WEEK = "月火水木金土日"
VERSION = "horoscope+sky 5"                       # 描き方を変えたら上げる (まだ配っていない日の裏面が描き直される)


def data_hash():
    """changes when the texts or the drawing change: the generator then redraws the back blocks it has not handed out yet"""
    blob = json.dumps([VERSION, content.SIGNS, content.FORTUNE, content.LUCKY, content.SKY_MONTH], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def stars(j, s):
    """the front page's fortune: the same formula as MiraiTimesPress._Stars (1..5) — changed on 2026-12-06 together with the kit (test6)"""
    x = (j * 7 + s * 13) % 32749
    x = (x * 1103 + 12345) % 32749
    x = (x * 1103 + 6789 + s * 97) % 32749
    x = (x * x) % 32749
    return 1 + (x // 7) % 5


def ranking(j):
    """[(rank, sign, stars, message, lucky {kind: item})] — most stars first, ties in a fixed order for the day; no message twice on one day"""
    rows = sorted(((s, stars(j, s), (j * 7919 + s * 104729) % 1009) for s in range(12)), key=lambda r: (-r[1], r[2]))
    rnd = random.Random(j * 31 + 7); pools = {k: rnd.sample(v, len(v)) for k, v in content.FORTUNE.items()}; used = {k: 0 for k in pools}
    out = []
    for rank, (s, st, _) in enumerate(rows, 1):
        msg = pools[st][used[st] % len(pools[st])]; used[st] += 1
        r2 = random.Random(j * 131 + s * 17); lucky = {k: r2.choice(v) for k, v in content.LUCKY.items()}
        out.append((rank, s, st, msg, lucky))
    return out


def wrap(text, f, width):
    out = []; cur = ""
    for ch in text:
        if f.getlength(cur + ch) > width and cur and ch not in NO_START: out.append(cur); cur = ch
        else: cur += ch
    if cur: out.append(cur)
    return out


def kan(n):
    d = "〇一二三四五六七八九"
    if n < 10: return d[n]
    if n < 20: return "十" + (d[n % 10] if n % 10 else "")
    return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")


# ───────── kind pictures (drawn, no screenshots of anyone's world)
def kind_icon(kind, S=240):
    k = 4; im = Image.new("L", (S * k, S * k), 0); d = ImageDraw.Draw(im); c = S * k / 2; u = S * k / 240.0
    def E(x0, y0, x1, y1, w=0, fill=255): d.ellipse((c + x0 * u, c + y0 * u, c + x1 * u, c + y1 * u), outline=255 if w else None, width=int(w * u) if w else 0, fill=fill if not w else None)
    def R(x0, y0, x1, y1, r=8, w=0): d.rounded_rectangle((c + x0 * u, c + y0 * u, c + x1 * u, c + y1 * u), radius=int(r * u), outline=255 if w else None, width=int(w * u) if w else 0, fill=None if w else 255)
    def P(pts): d.polygon([(c + x * u, c + y * u) for x, y in pts], fill=255)
    def L(x0, y0, x1, y1, w=6): d.line((c + x0 * u, c + y0 * u, c + x1 * u, c + y1 * u), fill=255, width=int(w * u))
    if kind == "はじめの一歩":                                           # two footprints
        for ox, oy, a in ((-34, 18, -8), (30, -30, 8)):
            E(ox - 20, oy - 28, ox + 20, oy + 30); E(ox - 14, oy + 34, ox + 14, oy + 56)
            for t in range(4): E(ox - 22 + t * 12, oy - 46 - (t % 3) * 2, ox - 12 + t * 12, oy - 34 - (t % 3) * 2)
    elif kind == "おしゃべり":                                            # two speech bubbles
        R(-78, -66, 22, 4, 26); P([(-50, 0), (-62, 30), (-26, 2)])
        R(-6, -14, 84, 50, 24); P([(56, 46), (70, 74), (36, 48)])
        d.rounded_rectangle((c - 2 * u, c - 10 * u, c + 80 * u, c + 46 * u), radius=int(22 * u), fill=0)
        for t in range(3): E(14 + t * 22, 10, 26 + t * 22, 22)
        for t in range(3): E(-60 + t * 26, -38, -46 + t * 26, -24, fill=0)
    elif kind == "アバター":                                              # hanger + person
        E(-22, -86, 22, -42); R(-46, -36, 46, 60, 30)
        L(-70, 70, 0, 40, 7); L(0, 40, 70, 70, 7); L(-70, 70, 70, 70, 7); d.arc((c - 12 * u, c + 14 * u, c + 12 * u, c + 40 * u), 180, 360, fill=255, width=int(6 * u))
        for sx, sy in ((62, -62), (-66, -40)): P([(sx, sy - 16), (sx + 5, sy - 5), (sx + 16, sy), (sx + 5, sy + 5), (sx, sy + 16), (sx - 5, sy + 5), (sx - 16, sy), (sx - 5, sy - 5)])
    elif kind == "景色":                                                 # mountains + sun
        E(26, -76, 74, -28); P([(-96, 60), (-30, -36), (20, 28), (46, 0), (96, 60)])
        P([(-30, -36), (-14, -12), (-24, -16), (-34, -6), (-44, -16)])
    elif kind == "体験":                                                 # planet with a ring + stars
        E(-44, -44, 44, 44); d.arc((c - 92 * u, c - 30 * u, c + 92 * u, c + 30 * u), 200, 340, fill=255, width=int(8 * u)); d.arc((c - 92 * u, c - 30 * u, c + 92 * u, c + 30 * u), 20, 160, fill=255, width=int(8 * u))
        for sx, sy, r in ((-70, -66, 10), (74, -58, 7), (62, 70, 9)): P([(sx, sy - r * 2), (sx + r * 0.5, sy - r * 0.5), (sx + r * 2, sy), (sx + r * 0.5, sy + r * 0.5), (sx, sy + r * 2), (sx - r * 0.5, sy + r * 0.5), (sx - r * 2, sy), (sx - r * 0.5, sy - r * 0.5)])
    elif kind == "まなび":                                               # open book
        P([(-90, -40), (-6, -24), (-6, 66), (-90, 50)]); P([(6, -24), (90, -40), (90, 50), (6, 66)])
        for t in range(4): L(-78, -18 + t * 18, -18, -6 + t * 18, 4); L(18, -6 + t * 18, 78, -18 + t * 18, 4)
        d.line((c - 78 * u, c - 18 * u, c - 18 * u, c - 6 * u), fill=0, width=int(4 * u))
    elif kind == "あそび":                                               # two dice
        for ox, oy, n in ((-40, 14, 5), (42, -20, 3)):
            R(ox - 38, oy - 38, ox + 38, oy + 38, 14)
            dots = {5: ((-18, -18), (18, -18), (0, 0), (-18, 18), (18, 18)), 3: ((-18, -18), (0, 0), (18, 18))}[n]
            for dx, dy in dots: d.ellipse((c + (ox + dx - 7) * u, c + (oy + dy - 7) * u, c + (ox + dx + 7) * u, c + (oy + dy + 7) * u), fill=0)
    else:                                                                 # のんびり: crescent moon + stars
        E(-70, -70, 50, 50); E(-36, -86, 84, 34, fill=0)
        for sx, sy, r in ((58, -40, 9), (70, 40, 7), (20, 70, 6)): P([(sx, sy - r * 2), (sx + r * 0.5, sy - r * 0.5), (sx + r * 2, sy), (sx + r * 0.5, sy + r * 0.5), (sx, sy + r * 2), (sx - r * 0.5, sy + r * 0.5), (sx - r * 2, sy), (sx - r * 0.5, sy - r * 0.5)])
    m = im.resize((S, S), Image.LANCZOS)
    out = Image.new("RGB", (S, S), PAPER); out.paste(INK, (0, 0, S, S), m)
    od = ImageDraw.Draw(out); od.ellipse((3, 3, S - 4, S - 4), outline=INK, width=4); od.ellipse((12, 12, S - 13, S - 13), outline=INK, width=1)
    return out


def chip(p, x, y, text, f, inverse=False, pad=12):
    w = f.getlength(text) + pad * 2; h = f.size + 14
    if inverse: p.box(x, y, x + w, y + h, 0, fill=INK, outline=INK); p.text((x + pad, y + h / 2), text, f, PAPER, "lm")
    else: p.d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, outline=INK, width=2); p.text((x + pad, y + h / 2), text, f, INK, "lm")
    return x + w


def star_text(n): return "★" * n + "☆" * (5 - n)


def items(parts, f, width, sep="　"):
    """項目 (惑星ひとつ) を切らずに、入るだけ一行に並べる"""
    out = []; cur = ""
    for s in parts:
        t = s if not cur else cur + sep + s
        if cur and f.getlength(t) > width: out.append(cur); cur = s
        else: cur = t
    if cur: out.append(cur)
    return out


def sky_chart(p, x0, y0, w, h, r):
    """宵の空の見取り図: 東 (左) → 南 → 西 (右)、高さ 0〜75 度。惑星・月を先に、明るい星はあいた所にだけ名前を書く"""
    p.box(x0, y0, x0 + w, y0 + h, 2)
    def X(az): return x0 + 20 + (math.degrees(az) - 90.0) / 180.0 * (w - 40)
    def Y(alt): return y0 + h - 34 - min(alt, 75.0) / 75.0 * (h - 60)
    taken = []                                                                     # 書いた名前・印の四角 (重ならないように)
    for a in (30, 60):
        yy = Y(a)
        for xx in range(int(x0 + 20), int(x0 + w - 20), 14): p.d.line((xx, yy, xx + 6, yy), fill=LIGHT, width=1)
        p.text((x0 + 8, yy), "%d°" % a, sans("Regular", 14), GREY, "lm"); taken.append((x0 + 6, yy - 9, x0 + 36, yy + 9))
    p.rule(x0 + 10, Y(0), x0 + w - 10, Y(0), 3)
    for az, lab in ((90, "東"), (135, "南東"), (180, "南"), (225, "南西"), (270, "西")):
        xx = X(math.radians(az)); p.rule(xx, Y(0), xx, Y(0) + 8, 2); p.text((xx, y0 + h - 14), lab, sans("Bold", 18), INK, "mm")
    inside = lambda b: b[0] >= x0 + 4 and b[2] <= x0 + w - 4 and b[1] >= y0 + 4 and b[3] <= Y(0) - 2
    free = lambda b: inside(b) and all(b[2] < t[0] or b[0] > t[2] or b[3] < t[1] or b[1] > t[3] for t in taken)
    def label(xx, yy, rad, text, f, fill):
        tw = f.getlength(text); th = f.size
        for k in (0, 1, 2):                                                        # 印のすぐそば → 少し離れた所
            g = k * 16
            for bx, anchor, pos in (((xx - tw / 2, yy - rad - 4 - g - th, xx + tw / 2, yy - rad - 4 - g), "mb", (xx, yy - rad - 4 - g)),
                                    ((xx + rad + 6 + g, yy - th / 2, xx + rad + 6 + g + tw, yy + th / 2), "lm", (xx + rad + 6 + g, yy)),
                                    ((xx - rad - 6 - g - tw, yy - th / 2, xx - rad - 6 - g, yy + th / 2), "rm", (xx - rad - 6 - g, yy)),
                                    ((xx - tw / 2, yy + rad + 4 + g, xx + tw / 2, yy + rad + 4 + g + th), "mt", (xx, yy + rad + 4 + g))):
                if free(bx):
                    p.text(pos, text, f, fill, anchor); taken.append(bx); return True
        return False
    marks = []
    m = r["moon"]
    if m["alt"] > 0 and math.radians(85) <= m["az"] <= math.radians(275):
        xx, yy = X(m["az"]), Y(m["alt"]); p.paste(moon_disc(34, m["frac"]), xx - 17, yy - 17); marks.append((xx, yy, 18, "月", sans("Bold", 18), INK))
    for name, dr, alt, mag, az in r["evening"]:
        if not (math.radians(85) <= az <= math.radians(275)): continue
        xx, yy = X(az), Y(alt); rad = max(4, min(12, 8 - mag * 1.4))
        p.d.ellipse((xx - rad, yy - rad, xx + rad, yy + rad), fill=INK); marks.append((xx, yy, rad, name, sans("Bold", 20), INK))
    for xx, yy, rad, *_ in marks: taken.append((xx - rad, yy - rad, xx + rad, yy + rad))
    for xx, yy, rad, text, f, fill in marks: label(xx, yy, rad, text, f, fill)
    for name, alt, az in sorted(r.get("stars", []), key=lambda s: -s[1]):
        if not (math.radians(85) <= az <= math.radians(275)) or alt > 75: continue
        xx, yy = X(az), Y(alt)
        if not free((xx - 6, yy - 6, xx + 6, yy + 6)): continue
        p.d.line((xx - 6, yy, xx + 6, yy), fill=GREY, width=2); p.d.line((xx, yy - 6, xx, yy + 6), fill=GREY, width=2); taken.append((xx - 6, yy - 6, xx + 6, yy + 6))
        label(xx, yy, 6, name, sans("Medium", 15), GREY)


def back_block(X, j):
    """X = the edition's date, j = its Julian day number"""
    p = Page(BK_W, BK_H); date = "%s月%s日（%s）" % (kan(X.month), kan(X.day), WEEK[X.weekday()])
    # ══ きょうの星占い
    p.box(0, 0, BK_W, 60, 0, fill=INK, outline=INK)
    p.text((24, 31), "きょうの星占い", sans("Black", 36), PAPER, "lm"); p.text((BK_W - 24, 31), date + "　十二星座ランキング", sans("Bold", 22), PAPER, "rm")
    rk = ranking(j); rank, s, st, msg, lucky = rk[0]
    p.box(0, 72, BK_W, 292, 3)
    cx, cy = 96, 182; p.d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=INK)
    p.text((cx - 6, cy + 4), "1", sans("Black", 76), PAPER, "mm"); p.text((cx + 36, cy + 26), "位", sans("Black", 26), PAPER, "mm")
    name, dates = content.SIGNS[s]
    p.text((196, 120), name, sans("Black", 62), INK, "lm"); p.text((196 + sans("Black", 62).getlength(name) + 18, 128), dates, sans("Medium", 24), GREY, "lm")
    p.text((196, 190), star_text(st), sans("Bold", 40), RED, "lm")
    fm = serif("SemiBold", 32); ml = wrap(msg, fm, BK_W - 640 - 30)[:2]; yy = 158 - len(ml) * 24
    for ln in ml: p.text((640, yy), ln, fm, INK, "lt"); yy += 48
    xx = 196
    for kind in ("アバター", "ワールド", "アクション", "カラー"):
        xx = chip(p, xx, 230, "ラッキー%s　%s" % (kind, lucky[kind]), sans("Bold", 20)) + 12
    # 2〜12 位
    cw = (BK_W - 30) / 2; rows = rk[1:]; kinds = ["アバター", "ワールド", "アクション", "カラー"]
    for i, (rank, s, st, msg, lucky) in enumerate(rows):
        col, row = (0, i) if i < 6 else (1, i - 6); x0 = col * (cw + 30); y0 = 302 + row * 62
        if row: p.rule(x0, y0, x0 + cw, y0, 1, LIGHT)
        p.text((x0 + 26, y0 + 32), str(rank), sans("Black", 34), INK, "mm"); p.text((x0 + 50, y0 + 42), "位", sans("Bold", 16), INK, "mm")
        name, dates = content.SIGNS[s]; f1 = sans("Bold", 25)
        p.text((x0 + 68, y0 + 18), name, f1, INK, "lm"); sx = x0 + 68 + f1.getlength(name) + 10
        p.text((sx, y0 + 19), star_text(st), sans("Bold", 18), RED, "lm")
        k = kinds[(j + s) % 4]; p.text((x0 + cw - 4, y0 + 19), "ラッキー%s：%s" % (k, lucky[k]), sans("Medium", 16), GREY, "rm")
        p.fit_text((x0 + 68, y0 + 46), msg, "Serif", "Medium", 21, cw - 76)
    p.rule(0, 688, BK_W, 688, 3); p.rule(0, 694, BK_W, 694, 1)
    # ══ 今夜の空
    r = sky.tonight(X); y0 = 706
    p.box(0, y0, BK_W, y0 + 56, 0, fill=INK, outline=INK)
    p.text((24, y0 + 29), "今夜の空", sans("Black", 36), PAPER, "lm")
    p.text((BK_W - 24, y0 + 29), "東京・午後8時ごろ　日の入り %d:%02d" % (r["sunset"].hour, r["sunset"].minute), sans("Bold", 22), PAPER, "rm")
    m = r["moon"]; top = y0 + 72
    p.paste(moon_disc(170, m["frac"]), 95, top + 4)
    p.text((180, top + 200), m["name"], sans("Black", 34), INK, "mm")
    p.text((180, top + 244), "月齢 %.1f" % m["age"], sans("Bold", 26), INK, "mm")
    def hm(t): return "%d:%02d" % (t.hour, t.minute) if t else "―"
    p.text((180, top + 286), "月の出 %s　月の入 %s" % (hm(m["rise"]), hm(m["set"])), sans("Medium", 20), INK, "mm")
    p.text((180, top + 318), "（月の出入りはきょうの時刻）", sans("Regular", 15), GREY, "mm")
    sky_chart(p, 376, top, 680, 270, r)
    yy = top + 288; fl = sans("Medium", 21)
    p.text((376, yy + 12), "宵の空", sans("Black", 22), INK, "lm")
    eve = ["%s（%s・%d度・%.1f等）" % (n, d_, round(a), mg) for n, d_, a, mg, _ in r["evening"]] or ["明るい惑星は見えません"]
    for ln in items(eve, fl, 680 - 90)[:2]: p.text((466, yy), ln, fl, INK, "lt"); yy += 30
    yy = max(yy, top + 288 + 34) + 6
    p.text((376, yy + 12), "明け方", sans("Black", 22), INK, "lm")
    dawn = ["%s（%s・%.1f等）" % (n, d_, mg) for n, d_, a, mg in r["dawn"]] or ["―"]
    for ln in items(dawn, fl, 680 - 90)[:2]: p.text((466, yy), ln, fl, INK, "lt"); yy += 30
    rx = 1080; ry = top
    p.text((rx, ry + 14), "今夜の見どころ", sans("Black", 26), INK, "lm"); ry += 40; fn = serif("Medium", 22)
    notes = r["notes"] or ["いつもの夜空を、ゆっくり見上げてみましょう。"]
    for n in notes[:4]:
        lines = wrap(n, fn, BK_W - rx - 30)
        p.text((rx, ry + 2), "●", sans("Bold", 14), RED, "lt")
        for ln in lines[:3]: p.text((rx + 22, ry), ln, fn, INK, "lt"); ry += 31
        ry += 8
    ry = max(ry + 4, top + 300)
    p.box(rx, ry, BK_W, BK_H - 30, 0, fill=LIGHT, outline=LIGHT)
    p.text((rx + 16, ry + 22), "この季節の星空", sans("Black", 22), INK, "lm"); yy = ry + 44
    for ln in wrap(content.SKY_MONTH[X.month], serif("Medium", 21), BK_W - rx - 34)[:5]:
        if yy > BK_H - 56: break
        p.text((rx + 16, yy), ln, serif("Medium", 21), INK, "lt"); yy += 30
    p.text((BK_W, BK_H - 12), "星占いは楽しみのためのものです。天体の位置と時刻は東京で計算しています。", sans("Regular", 16), GREY, "rm")
    return p.im, "%s 1位 | %s 月齢%.1f | %s" % (content.SIGNS[rk[0][1]][0], m["name"], m["age"], ",".join(e[0] for e in r["evening"]) or "-")


if __name__ == "__main__":
    import datetime, sys
    from build_times import jdn
    d = datetime.date(2026, 12, 6) if len(sys.argv) < 2 else datetime.datetime.strptime(sys.argv[1], "%Y%m%d").date()
    im, what = back_block(d, jdn(d)); im.save("/tmp/back_%s.png" % d.strftime("%Y%m%d")); print(what)
