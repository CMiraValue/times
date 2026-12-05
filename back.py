# -*- coding: utf-8 -*-
"""Mirai Times daily edition — the back-page block (b<slot>.png, 1520 x 1254): today's recommended world + a VRChat tip.
The world list is worlds.json (edit it freely); the tips are content.TIPS. Everything depends on the date only, so every world shows the same block."""
import json, math, os, hashlib
from PIL import Image, ImageDraw
from draw import Page, serif, sans, PAPER, INK, GREY, LIGHT, RED
import content

BK_W, BK_H = 1520, 1254
HERE = os.path.dirname(os.path.abspath(__file__))
NO_START = "、。，．・：；？！ー）］｝」』】〕〉》ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ…"
WEEK = "月火水木金土日"


def load_worlds(path=None):
    d = json.load(open(path or os.path.join(HERE, "worlds.json"), encoding="utf-8"))
    ws = [w for w in d["worlds"] if w.get("name") and w.get("text")]
    if not ws: raise SystemExit("worlds.json has no worlds")
    return ws


def data_hash(worlds):
    """changes when the list or the tips change: the generator then redraws the back blocks it has not handed out yet"""
    h = hashlib.sha1(json.dumps([worlds, content.TIPS], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return h[:12]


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


KIND_TIP = {   # 種類ごとの「楽しみ方のコツ」
    "はじめの一歩": "わからないことは、その場の人に聞いてみよう。初心者向けのワールドには、親切な人が集まっている。",
    "おしゃべり": "はじめは聞き役でも大丈夫。相づちを打つだけでも、会話の輪に入れる。",
    "アバター": "着替えたら、鏡の前で全身を確かめよう。気に入った姿は、お気に入りに入れておくと便利。",
    "景色": "カメラを持って出かけよう。お気に入りの一枚が撮れたら、フレンドに見せてみて。",
    "体験": "時間に余裕のあるときに、ゆっくり味わおう。酔いやすい人は、座って楽しむのがおすすめ。",
    "まなび": "展示の説明は、近づくと読みやすい。気になったものは写真に残しておこう。",
    "あそび": "ルールがわからなくても大丈夫。最初は見学して、慣れたら参加しよう。",
    "のんびり": "フレンドを誘って、何もしない時間を楽しもう。眠くなったら、無理せずホームへ。"}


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


def back_block(X, j, worlds=None):
    """X = the edition's date, j = its Julian day number"""
    worlds = worlds or load_worlds(); n = len(worlds)
    p = Page(BK_W, BK_H); fd = serif("Medium", 33)
    # ── title band
    p.box(0, 0, BK_W, 64, 0, fill=INK, outline=INK)
    p.text((24, 33), "きょうのおすすめワールド", sans("Black", 36), PAPER, "lm")
    p.text((BK_W - 24, 33), "%s月%s日（%s）　VRChat の歩き方" % (kan(X.month), kan(X.day), WEEK[X.weekday()]), sans("Bold", 22), PAPER, "rm")
    # ── featured world
    w = worlds[j % n]; kind = w.get("kind", "")
    p.paste(kind_icon(kind, 250), 20, 96)
    p.text((145, 372), kind, sans("Black", 30), INK, "mm")
    x0 = 320; tw = BK_W - x0 - 24
    xx = chip(p, x0, 88, kind or "ワールド", sans("Bold", 20), True)
    if w.get("platforms"): p.text((xx + 18, 106), "対応：" + w["platforms"], sans("Medium", 20), GREY, "lm")
    p.fit_text((x0, 168), w["name"], "Sans", "Black", 64, tw)
    y = 212
    if w.get("by"): p.text((x0, y + 12), "作者・運営　" + w["by"], sans("Medium", 21), GREY, "lm"); y += 34
    for ln in wrap(w["text"], fd, tw)[:5]: p.text((x0, y + 8), ln, fd, INK, "lt"); y += 50
    xx = x0; yp = max(y + 18, 466)
    for pt in w.get("points", [])[:3]: xx = chip(p, xx, yp, "◎ " + pt, sans("Bold", 23)) + 14
    ys = yp + 58
    p.box(x0, ys, BK_W - 24, ys + 62, 2)
    p.text((x0 + 20, ys + 31), "さがし方", sans("Black", 24), INK, "lm")
    p.fit_text((x0 + 140, ys + 31), "メニューの「ワールド」で「%s」と検索" % w.get("search", w["name"]), "Sans", "Bold", 26, BK_W - 24 - x0 - 160)
    yk = ys + 78
    p.box(20, yk, BK_W - 24, 700, 0, fill=LIGHT, outline=LIGHT)
    p.text((40, (yk + 700) / 2), "楽しみ方のコツ", sans("Black", 24), INK, "lm")
    kl = wrap(KIND_TIP.get(kind, KIND_TIP["のんびり"]), serif("Medium", 25), BK_W - 24 - 250 - 20)[:2]; ym = (yk + 700) / 2 - (len(kl) - 1) * 17
    for i, ln in enumerate(kl): p.text((250, ym + i * 34), ln, serif("Medium", 25), INK, "lm")
    p.rule(0, 716, BK_W, 716, 3); p.rule(0, 722, BK_W, 722, 1)
    # ── more worlds (the next ones in the list: each of them is the big one on a coming day)
    p.text((0, 752), "ほかにもこんなワールド", sans("Black", 28), INK, "lm")
    p.text((BK_W, 752), "右から順に、あす・あさって・しあさっての紹介ワールド", sans("Medium", 18), GREY, "rm")
    cw = (BK_W - 2 * 30) / 3; fs = serif("Medium", 22)
    for i in range(3):
        o = worlds[(j + 1 + i) % n] if n > 1 else w
        cx0 = BK_W - (i + 1) * cw - i * 30; cx1 = cx0 + cw                    # right to left, like the paper reads
        p.box(cx0, 784, cx1, 1002, 2)
        p.fit_text((cx0 + 16, 816), o["name"], "Sans", "Black", 28, cw - 32)
        p.text((cx0 + 16, 848), "%s　%s" % (o.get("kind", ""), o.get("platforms", "")), sans("Medium", 18), GREY, "lm")
        sents = [s + "。" for s in o["text"].split("。") if s.strip()]; lines = []
        for s in sents:
            more = wrap(s, fs, cw - 32)
            if len(lines) + len(more) > 4: break
            lines += more
        yy = 868
        for ln in lines: p.text((cx0 + 16, yy), ln, fs, INK, "lt"); yy += 32
    # ── tip of the day
    t = (j * 7 + 3) % len(content.TIPS); tip = content.TIPS[t]
    y0 = 1026
    p.box(0, y0, BK_W, 1212, 3); p.box(0, y0, 210, 1212, 0, fill=INK, outline=INK)
    p.text((105, y0 + 64), "VRChat", sans("Black", 30), PAPER, "mm"); p.text((105, y0 + 106), "豆知識", sans("Black", 40), PAPER, "mm")
    p.text((105, y0 + 150), "その" + kan(t + 1), sans("Bold", 22), PAPER, "mm")
    yy = y0 + 30
    for ln in wrap(tip, serif("SemiBold", 34), BK_W - 210 - 60)[:3]: p.text((240, yy), ln, serif("SemiBold", 34), INK, "lt"); yy += 50
    p.text((BK_W, 1234), "ワールドの紹介は掲載したときの内容です。対応機種や中身は変わることがあります。", sans("Regular", 16), GREY, "rm")
    return p.im, "%s | tip %d" % (w["name"], t + 1)


if __name__ == "__main__":
    import datetime, sys
    from build_times import jdn
    d = datetime.date(2026, 12, 6) if len(sys.argv) < 2 else datetime.datetime.strptime(sys.argv[1], "%Y%m%d").date()
    im, what = back_block(d, jdn(d)); im.save("/tmp/back_%s.png" % d.strftime("%Y%m%d")); print(what)
