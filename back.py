# -*- coding: utf-8 -*-
"""Mirai Times daily edition — the back-page block (b<slot>.png, 1520 x 1978): the whole content of the newspaper's last page.
  upper 708 px = 「きょうの星占い」: the twelve signs ranked by the front page's stars (the kit's MiraiTimesPress._Stars), a line and lucky items each.
                 The kit lays its 「このワールドの催し」 table over this part when the world owner wrote events.
  16 px of paper, then lower 1254 px = 「今夜の空」 over Tokyo at 8 pm (PyEphem, sky.py): the Moon, a star chart with the planets,
                 the week's Moon, where each planet is, notes, the season's sky.
Everything depends on the date only, so every world shows the same block."""
import json, math, os, hashlib, random
from PIL import Image, ImageDraw
from draw import Page, serif, sans, moon_disc, PAPER, INK, GREY, LIGHT, RED, BLUE
import content, sky, astro

BK_W = 1520
UP_H, GAP, LOW_H = 708, 16, 1254                  # 上の段・あいだ・下の段 (紙面の 52,112 から 1520 x 1978 — kit の backRectA は上の段だけ)
BK_H = UP_H + GAP + LOW_H
HERE = os.path.dirname(os.path.abspath(__file__))
NO_START = "、。，．・：；？！ー）］｝」』】〕〉》ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ…"
WEEK = "月火水木金土日"
VERSION = "horoscope+sky 6 (whole page)"                       # 描き方を変えたら上げる (一覧にある日の裏面がすべて描き直される)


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


def chip(p, x, y, text, f, inverse=False, pad=12):
    w = f.getlength(text) + pad * 2; h = f.size + 14
    if inverse: p.box(x, y, x + w, y + h, 0, fill=INK, outline=INK); p.text((x + pad, y + h / 2), text, f, PAPER, "lm")
    else: p.d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, outline=INK, width=2); p.text((x + pad, y + h / 2), text, f, INK, "lm")
    return x + w


def star_text(n): return "★" * n + "☆" * (5 - n)


def hm(t): return "%d:%02d" % (t.hour, t.minute) if t else "―"


def mag_text(m): return ("−%.1f等" % -m) if m < 0 else "%.1f等" % m


PHASE = ["新月", "上弦", "満月", "下弦"]


# ═════════════════════════════════════════ 上の段: きょうの星占い (708)
def horoscope(p, X, j):
    date = "%s月%s日（%s）" % (kan(X.month), kan(X.day), WEEK[X.weekday()])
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
    cw = (BK_W - 30) / 2; rows = rk[1:]; kinds = ["アバター", "ワールド", "アクション", "カラー"]     # 2〜12 位
    for i, (rank, s, st, msg, lucky) in enumerate(rows):
        col, row = (0, i) if i < 6 else (1, i - 6); x0 = col * (cw + 30); y0 = 302 + row * 62
        if row: p.rule(x0, y0, x0 + cw, y0, 1, LIGHT)
        p.text((x0 + 26, y0 + 32), str(rank), sans("Black", 34), INK, "mm"); p.text((x0 + 50, y0 + 42), "位", sans("Bold", 16), INK, "mm")
        name, dates = content.SIGNS[s]; f1 = sans("Bold", 25)
        p.text((x0 + 68, y0 + 18), name, f1, INK, "lm"); sx = x0 + 68 + f1.getlength(name) + 10
        p.text((sx, y0 + 19), star_text(st), sans("Bold", 18), RED, "lm")
        k = kinds[(j + s) % 4]; p.text((x0 + cw - 4, y0 + 19), "ラッキー%s：%s" % (k, lucky[k]), sans("Medium", 16), GREY, "rm")
        p.fit_text((x0 + 68, y0 + 46), msg, "Serif", "Medium", 21, cw - 76)
    p.rule(0, UP_H - 30, BK_W, UP_H - 30, 1, GREY)                               # 「このワールドの催し」の表と同じ下の線
    p.text((BK_W, UP_H - 14), "星占いは楽しみのためのものです", sans("Regular", 17), GREY, "rm")
    return rk


# ═════════════════════════════════════════ 下の段: 今夜の空 (1254)
AZ_HALF = 105.0                                     # 星図: 南から東・西へ 105 度 (東の少し北〜西の少し北)


def dashed(p, a, b, fill, width=2, on=9, off=7):
    (x0, y0), (x1, y1) = a, b; L = math.hypot(x1 - x0, y1 - y0); t = 0.0
    while t < L:
        t1 = min(L, t + on); p.d.line((x0 + (x1 - x0) * t / L, y0 + (y1 - y0) * t / L, x0 + (x1 - x0) * t1 / L, y0 + (y1 - y0) * t1 / L), fill=fill, width=width); t += on + off


def sky_chart(p, x0, y0, w, h, r):
    """午後 8 時の空 (東 → 南 → 西)。南の地平線を中心にした平射図法: 地平線は横一直線、頭の真上は上の一点、星座の形はゆがまない
    (東・西の端の星座は少し大きく描かれる)。惑星・月を先に書き、明るい星・星座の名前はあいた所にだけ書く"""
    p.box(x0, y0, x0 + w, y0 + h, 2)
    def S(azd, alt):
        a, e = math.radians(azd), math.radians(alt); f = -math.cos(e) * math.cos(a); q = 1.0 + f
        return 2.0 * -math.cos(e) * math.sin(a) / q, 2.0 * math.sin(e) / q
    k = (w - 40) / (2 * S(180 + AZ_HALF, 0)[0]); cx = x0 + w / 2; base = y0 + h - 42
    def P(azd, alt):
        sx, sy = S(azd, alt); return cx + sx * k, base - sy * k
    def seen(azd, alt): return 0 < alt and abs(azd - 180.0) <= AZ_HALF
    taken = []
    # 枠 (見えている範囲)・高さの線・方角の線
    edge = [P(180 - AZ_HALF, a) for a in range(0, 91)] + [P(180 + AZ_HALF, a) for a in range(90, -1, -1)]
    p.d.line(edge, fill=GREY, width=2)
    def dotted(pts):
        for i in range(0, len(pts) - 1, 2): p.d.line(pts[i] + pts[i + 1], fill=LIGHT, width=1)
    for a in (20, 40, 60):
        dotted([P(180 - AZ_HALF + t * 0.5, a) for t in range(int(4 * AZ_HALF) + 1)])
        xa, ya = P(180 - AZ_HALF, a); p.text((xa - 8, ya), "%d°" % a, sans("Regular", 15), GREY, "rm"); taken.append((xa - 44, ya - 10, xa - 4, ya + 10))
    for azd in (90, 135, 225, 270): dotted([P(azd, a * 0.5) for a in range(0, 180)])
    p.d.line((cx, base, cx, P(180, 90)[1]), fill=LIGHT, width=1)
    zx, zy = P(180, 90); p.d.line((zx - 7, zy, zx + 7, zy), fill=GREY, width=2); p.d.line((zx, zy - 7, zx, zy + 7), fill=GREY, width=2)
    p.text((zx, zy - 12), "頭の真上", sans("Medium", 15), GREY, "mb"); taken.append((zx - 36, zy - 30, zx + 36, zy - 10))
    (hx0, _), (hx1, _) = P(180 - AZ_HALF, 0), P(180 + AZ_HALF, 0); p.rule(hx0, base, hx1, base, 3)
    for azd, lab in ((90, "東"), (135, "南東"), (180, "南"), (225, "南西"), (270, "西")):
        xx, _ = P(azd, 0); p.rule(xx, base, xx, base + 8, 2); p.text((xx, base + 24), lab, sans("Bold", 20), INK, "mm")
    # 凡例 (左上のあいた所)
    p.d.ellipse((x0 + 18, y0 + 18, x0 + 32, y0 + 32), fill=RED); p.text((x0 + 40, y0 + 25), "惑星", sans("Medium", 16), INK, "lm")
    p.d.ellipse((x0 + 100, y0 + 20, x0 + 110, y0 + 30), fill=INK); p.text((x0 + 116, y0 + 25), "星（大きいほど明るい）", sans("Medium", 16), INK, "lm")
    p.d.line((x0 + 18, y0 + 52, x0 + 50, y0 + 52), fill=GREY, width=2); p.text((x0 + 58, y0 + 52), "星座の線", sans("Medium", 16), INK, "lm")
    taken.append((x0, y0, x0 + 300, y0 + 64))
    lines = []                                                                     # 引いた星座の線 (名前はなるべく線にかけない)
    inside = lambda b: b[0] >= x0 + 4 and b[2] <= x0 + w - 4 and b[1] >= y0 + 4 and b[3] <= base - 3
    def crosses(b):
        for (ax, ay), (bx_, by_) in lines:
            n = max(2, int(math.hypot(bx_ - ax, by_ - ay) / 4))
            for i in range(n + 1):
                qx = ax + (bx_ - ax) * i / n; qy = ay + (by_ - ay) * i / n
                if b[0] - 2 <= qx <= b[2] + 2 and b[1] - 2 <= qy <= b[3] + 2: return True
        return False
    free = lambda b, strict=False: inside(b) and all(b[2] < t[0] or b[0] > t[2] or b[3] < t[1] or b[1] > t[3] for t in taken) and not (strict and crosses(b))
    def label(xx, yy, rad, text, f, fill, far=3):
        tw = f.getlength(text); th = f.size
        for strict in (True, False):
            for g in range(0, far * 14, 14):                                      # 印のすぐそば → 少し離れた所
                for bx, anchor, pos in (((xx + rad + 5 + g, yy - th / 2, xx + rad + 5 + g + tw, yy + th / 2), "lm", (xx + rad + 5 + g, yy)),
                                        ((xx - tw / 2, yy - rad - 4 - g - th, xx + tw / 2, yy - rad - 4 - g), "mb", (xx, yy - rad - 4 - g)),
                                        ((xx - rad - 5 - g - tw, yy - th / 2, xx - rad - 5 - g, yy + th / 2), "rm", (xx - rad - 5 - g, yy)),
                                        ((xx - tw / 2, yy + rad + 4 + g, xx + tw / 2, yy + rad + 4 + g + th), "mt", (xx, yy + rad + 4 + g))):
                    if free(bx, strict): p.text(pos, text, f, fill, anchor); taken.append(bx); return True
        return False
    ch = r["chart"]; pos = {}
    for key, (ja, alt, az, mag) in ch.items():
        if seen(math.degrees(az), alt): pos[key] = P(math.degrees(az), alt)
    # 星座の線
    for name, segs, dash, _ in sky.ASTERISMS:
        for a, b in segs:
            if a in pos and b in pos:
                if dash: dashed(p, pos[a], pos[b], GREY)
                else: p.d.line(pos[a] + pos[b], fill=GREY, width=2)
                lines.append((pos[a], pos[b]))
    # 星
    for key, (xx, yy) in pos.items():
        if key == sky.CLUSTER[0]:
            for dx, dy in ((0, 0), (-6, -3), (-3, -8), (5, -5), (-9, 3), (4, 4)): p.d.ellipse((xx + dx - 2, yy + dy - 2, xx + dx + 2, yy + dy + 2), fill=INK)
            taken.append((xx - 12, yy - 11, xx + 8, yy + 7)); continue
        rad = max(2.0, min(8.0, 6.5 - 1.4 * ch[key][3]))
        p.d.ellipse((xx - rad, yy - rad, xx + rad, yy + rad), fill=INK); taken.append((xx - rad, yy - rad, xx + rad, yy + rad))
    marks = []
    m = r["moon"]
    if seen(math.degrees(m["az"]), m["alt"]):
        xx, yy = P(math.degrees(m["az"]), m["alt"]); p.paste(moon_disc(38, m["frac"]), xx - 19, yy - 19)
        taken.append((xx - 20, yy - 20, xx + 20, yy + 20)); marks.append((xx, yy, 20, "月", sans("Bold", 20), INK))
    for name, dr, alt, mag, az in r["evening"]:
        if not seen(math.degrees(az), alt): continue
        xx, yy = P(math.degrees(az), alt); rad = 6 + (mag < -1) + (mag < -3)
        p.d.ellipse((xx - rad, yy - rad, xx + rad, yy + rad), fill=RED); taken.append((xx - rad, yy - rad, xx + rad, yy + rad))
        marks.append((xx, yy, rad, name, sans("Bold", 21), RED))
    for xx, yy, rad, text, f, fill in marks: label(xx, yy, rad, text, f, fill, far=5)
    for key in sorted(pos, key=lambda k: ch[k][3]):                                # 明るい星から
        if ch[key][0]: label(pos[key][0], pos[key][1], max(2.0, min(8.0, 6.5 - 1.4 * ch[key][3])) if key != sky.CLUSTER[0] else 9, ch[key][0], sans("Medium", 17), INK)
    for name, segs, dash, show in sky.ASTERISMS:
        pts = [pos[s] for s in dict.fromkeys(s for seg in segs for s in seg) if s in pos]
        if not show or len(pts) < 3: continue
        f = sans("Bold", 18); tw = f.getlength(name); gx = sum(q[0] for q in pts) / len(pts); gy = sum(q[1] for q in pts) / len(pts)
        xa, xb = min(q[0] for q in pts), max(q[0] for q in pts); ya, yb = min(q[1] for q in pts), max(q[1] for q in pts)
        for bx, anchor, at in (((gx - tw / 2, yb + 10, gx + tw / 2, yb + 30), "mt", (gx, yb + 10)), ((gx - tw / 2, ya - 30, gx + tw / 2, ya - 10), "mb", (gx, ya - 10)),
                               ((xb + 12, gy - 10, xb + 12 + tw, gy + 10), "lm", (xb + 12, gy)), ((xa - 12 - tw, gy - 10, xa - 12, gy + 10), "rm", (xa - 12, gy)),
                               ((gx - tw / 2, gy - 10, gx + tw / 2, gy + 10), "mm", (gx, gy))):
            if free(bx, True): p.text(at, name, f, GREY, anchor); taken.append(bx); break


def moon_meter(p, x, y, phase):
    """月明かり: ●の数 (0〜5) とことば"""
    n = 0 if phase < 0.05 else 1 if phase < 0.25 else 2 if phase < 0.5 else 3 if phase < 0.75 else 4 if phase < 0.95 else 5
    word = ["ほとんどなし", "少ない", "ほどほど", "明るい", "とても明るい", "いちばん明るい"][n]
    p.text((x, y), "月明かり", sans("Bold", 20), INK, "lm"); xx = x + 92
    for i in range(5):
        p.d.ellipse((xx + i * 22, y - 8, xx + i * 22 + 16, y + 8), fill=INK if i < n else None, outline=INK, width=2)
    p.text((xx + 5 * 22 + 6, y), word, sans("Medium", 19), INK, "lm")


def tonight(p, X, y0):
    W = BK_W; r = sky.tonight(X); m = r["moon"]; warn = []
    p.box(0, y0, W, y0 + 56, 0, fill=INK, outline=INK)
    p.text((24, y0 + 29), "今夜の空", sans("Black", 36), PAPER, "lm")
    p.text((W - 24, y0 + 29), "東京・午後8時ごろ　日の入り %s　あすの日の出 %s" % (hm(r["sunset"]), hm(r["sunrise"])), sans("Bold", 22), PAPER, "rm")
    top = y0 + 72; cx = 160
    # ── 今夜の月
    p.paste(moon_disc(210, m["frac"]), cx - 105, top + 6)
    p.text((cx, top + 250), m["name"], sans("Black", 38), INK, "mm")
    p.text((cx, top + 294), "月齢 %.1f" % m["age"], sans("Bold", 28), INK, "mm")
    p.text((cx, top + 334), "月の出 %s　月の入 %s" % (hm(m["rise"]), hm(m["set"])), sans("Medium", 21), INK, "mm")
    p.text((cx, top + 362), "（月の出入りはきょうの時刻）", sans("Regular", 15), GREY, "mm")
    at8 = ("午後8時は%sの空・高さ%d度" % (m["dir"], round(m["alt"]))) if m["alt"] > 0 else "午後8時は地平線の下"
    p.rule(cx - 150, top + 392, cx + 150, top + 392, 1, LIGHT)
    p.text((cx, top + 420), at8, sans("Bold", 21), INK, "mm")
    moon_meter(p, cx - 150, top + 466, m["phase"])
    p.rule(cx - 150, top + 500, cx + 150, top + 500, 1, LIGHT)
    sky_chart(p, 340, top, W - 340, 540, r)
    # ── この一週間の月
    t2 = top + 556; c0, c1 = 146, 1330; cw = (c1 - c0) / 7
    p.box(0, t2, 130, t2 + 172, 0, fill=INK, outline=INK)
    p.text((65, t2 + 64), "月の", sans("Black", 30), PAPER, "mm"); p.text((65, t2 + 108), "満ち欠け", sans("Black", 26), PAPER, "mm")
    for i, (x, age, kind) in enumerate(r["week"]):
        ccx = c0 + cw * i + cw / 2
        if i: p.rule(c0 + cw * i, t2 + 6, c0 + cw * i, t2 + 166, 1, LIGHT)
        p.text((ccx, t2 + 16), "きょう" if i == 0 else "%d日（%s）" % (x.day, WEEK[x.weekday()]), sans("Bold", 20), RED if i == 0 else INK, "mm")
        p.paste(moon_disc(90, age / 29.530588), ccx - 45, t2 + 32)
        p.text((ccx, t2 + 138), "月齢 %.1f" % age, sans("Medium", 18), INK, "mm")
        if kind is not None: p.text((ccx, t2 + 162), PHASE[kind], sans("Bold", 18), RED, "mm")
    bx = c1 + 16; p.box(bx, t2, W, t2 + 172, 2)
    p.text((bx + 14, t2 + 22), "これからの月", sans("Black", 20), INK, "lm")
    for i, (day, kind) in enumerate(r["phases"]):
        yy = t2 + 58 + i * 30
        p.text((bx + 14, yy), PHASE[kind], sans("Bold", 20), RED if kind in (0, 2) else INK, "lm")
        p.text((W - 12, yy), "%d月%d日" % (day.month, day.day), sans("Medium", 20), INK, "rm")
    # ── 惑星の見え方 (左)
    t3 = t2 + 188; lw = 744
    p.text((0, t3 + 16), "惑星の見え方", sans("Black", 26), INK, "lm")
    p.text((lw, t3 + 18), "午後8時と、あすの明け方（日の出の50分前）", sans("Regular", 16), GREY, "rm")
    yy = t3 + 40; rh = 72
    for name, seen, head, detail, con, mag in r["planets"]:
        p.rule(0, yy, lw, yy, 1, LIGHT)
        dark = seen != "none"
        p.box(0, yy + 10, 88, yy + rh - 10, 0 if dark else 2, fill=INK if dark else None, outline=INK)
        p.text((44, yy + rh / 2), name, sans("Black", 28), PAPER if dark else INK, "mm")
        p.text((106, yy + 23), head, sans("Bold", 23), INK if dark else GREY, "lm")
        p.fit_text((106, yy + 52), detail, "Sans", "Medium", 19, lw - 106 - 150, INK if dark else GREY)
        p.text((lw, yy + 23), con, sans("Medium", 19), GREY, "rm"); p.text((lw, yy + 52), mag_text(mag), sans("Medium", 19), GREY, "rm")
        yy += rh
    p.rule(0, yy, lw, yy, 1, LIGHT)
    # ── 今夜の見どころ・この季節の星空 (右)
    rx = lw + 28; ry = t3; sb = t3 + 270; fn = serif("Medium", 23)
    p.text((rx, ry + 16), "今夜の見どころ", sans("Black", 26), INK, "lm"); ry += 44
    notes = r["notes"] or ["いつもの夜空を、ゆっくり見上げてみましょう。"]
    for n in notes:
        lines = wrap(n, fn, W - rx - 26)
        if ry + len(lines) * 32 > sb - 8: warn.append("note dropped: " + n); continue
        p.text((rx, ry + 5), "●", sans("Bold", 14), RED, "lt")
        for ln in lines: p.text((rx + 24, ry), ln, fn, INK, "lt"); ry += 32
        ry += 8
    p.box(rx, sb, W, t3 + 400, 0, fill=LIGHT, outline=LIGHT)
    p.text((rx + 16, sb + 22), "この季節の星空", sans("Black", 22), INK, "lm"); yy = sb + 44; fs = serif("Medium", 21)
    sl = wrap(content.SKY_MONTH[X.month], fs, W - rx - 34)
    if len(sl) > 2: warn.append("season text: %d lines" % len(sl))
    for ln in sl[:2]: p.text((rx + 16, yy), ln, fs, INK, "lt"); yy += 30
    i = astro.sekki_on(X); nd, ni = astro.next_sekki(X)
    s = ("きょうは二十四節気の「%s」" % astro.SEKKI_NAMES[i]) if i is not None else "次の節気は %d月%d日の「%s」" % (nd.month, nd.day, astro.SEKKI_NAMES[ni])
    p.text((W - 16, t3 + 400 - 20), s, sans("Bold", 19), INK, "rm")
    p.text((W, y0 + LOW_H - 12), "天体の位置と時刻は東京で計算しています。", sans("Regular", 16), GREY, "rm")
    return r, warn


def back_block(X, j, warn=None):
    """X = the edition's date, j = its Julian day number"""
    p = Page(BK_W, BK_H)
    rk = horoscope(p, X, j)
    r, w = tonight(p, X, UP_H + GAP)
    if warn is not None: warn.extend(w)
    m = r["moon"]
    return p.im, "%s 1位 | %s 月齢%.1f | %s" % (content.SIGNS[rk[0][1]][0], m["name"], m["age"], ",".join(e[0] for e in r["evening"]) or "-")


if __name__ == "__main__":
    import datetime, sys
    from build_times import jdn
    d = datetime.date(2026, 12, 6) if len(sys.argv) < 2 else datetime.datetime.strptime(sys.argv[1], "%Y%m%d").date()
    w = []; im, what = back_block(d, jdn(d), w); im.save("/tmp/back_%s.png" % d.strftime("%Y%m%d")); print(what, w)
