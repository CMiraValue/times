# -*- coding: utf-8 -*-
"""Mirai Times daily edition — makes the day's article picture for the Mirai Times newspaper gimmick (VRChat).

  python build_times.py --feed weather.txt --cities cities.json --out feed

Each edition is one PNG (1108 x 1318): the top article block (928 x 890) and, below it, the lower block (1108 x 420).
The world reads feed/index.txt, finds the line for its own date and loads p<slot>.png (slot = Julian day number mod 7,
so seven fixed addresses are enough). Editions are made a few days ahead from the forecast and refreshed once on the day before.

What changes from day to day (nothing here repeats weekly):
  top article  = a calendar day (events, the 24 solar terms, new / full moon)  — otherwise it alternates between
                 the world weather story (map + ranking, six headline angles) and a city of the day (30 cities, weekly chart)
  lower block  = word of the day (116 sayings), a puzzle (make 10 / number sequence / maze, with yesterday's answer),
                 calendar notes (day of the year, old calendar and rokuyo, next solar term, moon, length of day in Tokyo)
Weather: MET Norway (CC BY 4.0) through the C.MiraiItem weather feed (weather.txt). Map outline: Natural Earth."""
import sys, os, json, math, datetime, random, argparse
from fractions import Fraction
from itertools import permutations, product
from PIL import Image
import astro, content, back, yearly
from draw import (Page, WorldMap, icon, moon_disc, pattern, capacity, serif, sans, font, require_layout, ICON_OF, PAPER, INK, GREY, LIGHT, RED, BLUE)

A_W, A_H, B_W, B_H, GAP = 928, 890, 1108, 420, 8
IMG_W, IMG_H = B_W, A_H + GAP + B_H
DAY = datetime.timedelta(days=1)


# ───────── small helpers
def jdn(d):
    a = (14 - d.month) // 12; y = d.year + 4800 - a; m = d.month + 12 * a - 3
    return d.day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


KD = "〇一二三四五六七八九"
def kan(n):
    """kanji numerals for vertical text: 34 -> 三十四"""
    n = int(n)
    if n < 0: return "マイナス" + kan(-n)
    if n == 0: return "零"
    s = ""
    for unit, ch in ((1000, "千"), (100, "百"), (10, "十")):
        q, n = divmod(n, unit)
        if q: s += ("" if q == 1 else KD[q]) + ch
    return s + (KD[n] if n else "")
def deg(t): return ("氷点下" + kan(-t) if t < 0 else kan(t)) + "度"
def mdate(d): return kan(d.month) + "月" + kan(d.day) + "日"
def clock(t):
    """午前十時二十八分"""
    h, m = t.hour, t.minute
    if h == 12 and m == 0: return "正午"
    return ("午前" if h < 12 else "午後") + kan(h % 12) + "時" + ("" if m == 0 else "半" if m == 30 else kan(m) + "分")
def names(rows, n, sep="、"): return sep.join(r["ja"] for r in rows[:n]) + ("など" if len(rows) > n else "")
WEEK = "月火水木金土日"

GROUP = {0: "sun", 1: "sun", 8: "sun", 9: "sun", 2: "cloud", 3: "fog", 4: "rain", 5: "sleet", 6: "snow", 7: "thunder"}
WORD = {"sun": "晴れ", "cloud": "曇り", "fog": "霧", "rain": "雨", "sleet": "みぞれ", "snow": "雪", "thunder": "雷雨"}
HOME = ("tokyo", "osaka", "sapporo", "fukuoka", "naha")          # cities in Japan: no "time difference from Japan" talk
SKY = {"sun": "青空", "cloud": "曇り空", "fog": "霧の朝", "rain": "雨", "sleet": "みぞれ", "snow": "雪", "thunder": "雷雨"}


# ───────── the feed
def read_feed(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    if not lines or not lines[0].startswith("CMI-WEATHER|"): raise SystemExit("not a weather feed: " + path)
    cities = []
    for ln in lines[1:]:
        p = ln.split("|")
        if len(p) < 13: continue
        try: tz = int(p[5])
        except ValueError: continue
        days = {}
        for e in p[12].split(";"):
            q = e.split(",")
            if len(q) >= 5:
                try: days[q[0]] = (int(q[2]), int(q[3]), int(q[4]))
                except ValueError: pass
        cities.append({"id": p[0], "ja": p[1], "tz": tz, "days": days})
    return cities


def facts(cities, X):
    key, prev = X.strftime("%Y%m%d"), (X - DAY).strftime("%Y%m%d"); rows = []
    for c in cities:
        if key not in c["days"]: continue
        ic, lo, hi = c["days"][key]; p = c["days"].get(prev)
        rows.append({"id": c["id"], "ja": c["ja"], "tz": c["tz"], "icon": ic, "g": GROUP.get(ic, "cloud"), "lo": lo, "hi": hi, "dhi": (hi - p[2]) if p else None, "days": c["days"]})
    return rows


def body_text(must, extra, cap):
    """the article: every 'must' sentence, then as many of the 'extra' ones (in order) as still fit"""
    s = "　" + "".join(must)
    for e in extra:
        if e and len(s) + len(e) <= cap: s += e
    return s[:cap]


def fillers(X, rows):
    """sentences any article may add to fill its column: today's weather at home and abroad, the next solar term"""
    out = {}; by = {r["id"]: r for r in rows}
    jp = [by[k] for k in ("tokyo", "osaka", "sapporo") if k in by]
    if len(jp) == 3: out["japan"] = "国内は、東京が%sで最高%s、大阪は%sの%s、札幌は%sの%sの予報です。" % (WORD[jp[0]["g"]], deg(jp[0]["hi"]), WORD[jp[1]["g"]], deg(jp[1]["hi"]), WORD[jp[2]["g"]], deg(jp[2]["hi"]))
    if rows:
        hot = max(rows, key=lambda r: (r["hi"], r["id"])); cold = min(rows, key=lambda r: (r["lo"], r["id"]))
        out["world"] = "世界ではきょう、%sが最高%s、%sが最低%sの予報です。" % (hot["ja"], deg(hot["hi"]), cold["ja"], deg(cold["lo"]))
    nd, ni = astro.next_sekki(X); out["sekki"] = "次の節気は%sで、%sです。" % (astro.SEKKI_NAMES[ni], mdate(nd))
    fm = [q for q in astro.moon_phases(X + DAY, X + DAY * 32) if q[1] == 2][0][0]; out["moon"] = "次の満月は%sです。" % mdate(fm)
    out["close"] = "それでは、きょうも良い一日をお過ごしください。"
    return out


# ═════════ block A — the top article (928 × 890): picture + caption + body on the left, vertical headline on the right
def block_a(main, second, kicker, picture, caption, body):
    p = Page(A_W, A_H)
    n = len(main); size = min(124, int(874 / n)); p.vtext((856, 6 + max(0, (7 - n)) * 30), main, sans("Black", size))
    p.vhead(720, 14, 880, second, "Serif", "Black", 62 if len(second) <= 14 else int(62 * 14 / len(second)))
    p.vhead(634, 16, 880, kicker, "Serif", "SemiBold", 42, GREY)
    p.paste(picture, 0, 6); p.box(0, 6, 579, 439, 2)
    p.fit_text((0, 462), caption, "Serif", "Regular", 21, 580)
    used = p.vflow(0, 580, 486, 880, body, serif("Regular", 23), 36)
    if used < len(body): print("    note: body cut at %d of %d characters" % (used, len(body)))
    LAST.update(main=main, second=second, body=body, used=used)
    return p.im
BODY_CAP = capacity(0, 580, 486, 880, 23, 36); LAST = {}        # LAST = the article just set (for the self-test)


# ───────── A1: the world weather
LABELS = ["tokyo", "london", "newyork", "sydney", "dubai", "saopaulo", "honolulu", "moscow", "singapore", "losangeles", "delhi", "auckland", "beijing", "chicago"]
def marker(d, x, y, g, r=5):
    if g == "sun": d.ellipse((x - r, y - r, x + r, y + r), fill=PAPER, outline=INK, width=2)
    elif g in ("cloud", "fog"): d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 145, 136), outline=INK, width=1)
    elif g in ("rain", "thunder"): d.ellipse((x - r, y - r, x + r, y + r), fill=INK)
    else: d.polygon([(x, y - r - 2), (x + r + 2, y), (x, y + r + 2), (x - r - 2, y)], fill=PAPER, outline=INK); d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=INK)


def world_picture(rows, coords):
    p = Page(580, 434); wm = WorldMap(580); p.paste(wm.draw(), 0, 0); H = wm.h; d = p.d; pos = {}
    for r in rows:
        if r["id"] in coords: pos[r["id"]] = wm.xy(coords[r["id"]][1], coords[r["id"]][0])
    for r in sorted(rows, key=lambda r: {"sun": 0, "cloud": 1, "fog": 1}.get(r["g"], 2)):
        if r["id"] in pos: marker(d, pos[r["id"]][0], pos[r["id"]][1], r["g"])
    # names: the hottest and the coldest first, then well-known cities — each placed where it does not run into another name or marker
    by = {r["id"]: r for r in rows}; hot = max(rows, key=lambda r: (r["hi"], r["id"])); cold = min(rows, key=lambda r: (r["lo"], r["id"]))
    order = [hot["id"], cold["id"]] + [k for k in LABELS if k in by and k not in (hot["id"], cold["id"])]; f = sans("Bold", 16); boxes = [(0, H - 24, 250, H)]
    def clash(b): return b[0] < 2 or b[2] > 578 or b[1] < 2 or b[3] > H - 2 or any(b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3] for o in boxes) or \
        any(b[0] - 3 < q[0] < b[2] + 3 and b[1] - 3 < q[1] < b[3] + 3 for k, q in pos.items() if k != cur)
    for cur in order:
        if cur not in pos: continue
        x, y = pos[cur]; r = by[cur]; s = "%s %d" % (r["ja"], r["hi"] if cur != cold["id"] else r["lo"]); w = f.getlength(s); placed = False
        for bx, by_ in ((x + 9, y - 9), (x - 9 - w, y - 9), (x - w / 2, y - 27), (x - w / 2, y + 8), (x + 9, y - 22), (x - 9 - w, y + 4), (x + 9, y + 4), (x - 9 - w, y - 22)):
            b = (bx - 2, by_ - 1, bx + w + 2, by_ + 19)
            if not clash(b):
                d.text((bx, by_), s, font=f, fill=RED if cur == hot["id"] else BLUE if cur == cold["id"] else INK, stroke_width=3, stroke_fill=PAPER); boxes.append(b); placed = True; break
    lx = 8; fl = sans("Regular", 14)
    for g, lab in (("sun", "晴れ"), ("cloud", "曇り"), ("rain", "雨"), ("snow", "雪")):
        marker(d, lx + 6, H - 12, g, 4); d.text((lx + 16, H - 12), lab, font=fl, fill=INK, anchor="lm", stroke_width=2, stroke_fill=PAPER); lx += 16 + fl.getlength(lab) + 14
    p.rule(0, H, 580, H, 2)
    # ranking: the four warmest and the four coldest
    y0 = H + 10; bw = 286
    for k, (title, lst, key, col) in enumerate((("気温の高い都市（最高）", sorted(rows, key=lambda r: (-r["hi"], r["id"]))[:4], "hi", RED), ("気温の低い都市（最低）", sorted(rows, key=lambda r: (r["lo"], r["id"]))[:4], "lo", BLUE))):
        x0 = k * (bw + 8); p.bar(x0, y0, x0 + bw, y0 + 32, title, sans("Bold", 20)); rh = (434 - y0 - 32) / 4.0
        for i, r in enumerate(lst):
            yy = y0 + 32 + rh * (i + 0.5); p.text((x0 + 10, yy), str(i + 1), sans("Bold", 20), GREY)
            p.fit_text((x0 + 34, yy), r["ja"], "Serif", "Bold", 23, 136); p.paste(icon(ICON_OF.get(r["icon"], "cloud"), 30), x0 + 174, yy - 15)
            p.text((x0 + bw - 8, yy), "%d℃" % r[key], sans("Bold", 25), col, "rm")
            if i: p.rule(x0 + 6, y0 + 32 + rh * i, x0 + bw - 6, y0 + 32 + rh * i, 1, LIGHT)
        p.box(x0, y0, x0 + bw, 433, 2)
    return p.im


def world_story(X, rows, coords):
    seed = jdn(X); hot = max(rows, key=lambda r: (r["hi"], r["id"])); cold = min(rows, key=lambda r: (r["lo"], r["id"])); spread = hot["hi"] - cold["lo"]
    rainy = [r for r in rows if r["g"] in ("rain", "thunder")]; snowy = [r for r in rows if r["g"] in ("snow", "sleet")]; sunny = [r for r in rows if r["g"] == "sun"]; thunder = [r for r in rows if r["g"] == "thunder"]
    ch = [r for r in rows if r["dhi"] is not None]; big = max(ch, key=lambda r: (abs(r["dhi"]), r["id"])) if ch else None
    cold_s = cold["ja"] + "は" + ("氷点下" + kan(-cold["lo"]) + "度" if cold["lo"] < 0 else "最低" + kan(cold["lo"]) + "度")
    angles = ["hotcold"]
    if spread >= 40: angles.append("spread")
    if len(rainy) >= 6: angles.append("rain")
    if len(snowy) >= 2: angles.append("snow")
    if big and abs(big["dhi"]) >= 6: angles.append("change")
    if len(sunny) >= 15: angles.append("sunny")
    angle = angles[(seed // 2) % len(angles)]
    if angle == "hotcold": main, second = hot["ja"] + kan(hot["hi"]) + "度", cold_s + "　世界三十都市の空"
    elif angle == "spread": main, second = "気温差" + kan(spread) + "度", hot["ja"] + kan(hot["hi"]) + "度　" + cold_s
    elif angle == "rain": main, second = kan(len(rainy)) + "都市で雨", names(rainy[seed % 3:] + rainy[:seed % 3], 2, "・").replace("など", "") + "などで傘の出番"
    elif angle == "snow":
        s = snowy[seed % len(snowy)]; o = [r for r in snowy if r is not s][0]; main = s["ja"] + "で雪"
        second = o["ja"] + "でも雪の予報　" + (cold_s if cold["id"] not in (s["id"], o["id"]) else "暖かくしてお出かけを")
    elif angle == "change":
        d = big["dhi"]; main = big["ja"] + ("冷えこむ" if d < 0 else "暖かく"); second = "前の日より" + kan(abs(d)) + "度" + ("低い予報　上着の用意を" if d < 0 else "高い予報　過ごしやすく")
    else: main, second = "世界は晴れ模様", kan(len(sunny)) + "都市で青空が広がる"
    must = [("%sの世界の空模様をお伝えします。" % mdate(X), "世界三十都市の、きょうの天気です。", "%s、世界の空をひとめぐりします。" % mdate(X))[seed % 3],
            ("もっとも暑くなるのは%sで、最高気温は%sの見込み。" % (hot["ja"], deg(hot["hi"])), "最高気温がいちばん高いのは%sの%s。" % (hot["ja"], deg(hot["hi"])))[(seed // 3) % 2],
            ("反対に%sは冷えこみが厳しく、最低気温は%sの予報です。" % (cold["ja"], deg(cold["lo"])), "いちばん寒いのは%sで、朝は%sまで下がります。" % (cold["ja"], deg(cold["lo"])))[(seed // 5) % 2]]
    if spread >= 25: must.append("二つの都市の気温差は%s度にもなります。" % kan(spread))
    if rainy: must.append("雨の予報は%s%s都市。" % (names(rainy, 3), kan(len(rainy))) if len(rainy) > 3 else "雨の予報が出ているのは%sです。" % names(rainy, 3))
    if snowy: must.append("%sでは雪の降る所がありそうです。" % names(snowy, 3))
    if not rainy and not snowy: must.append("雨や雪の予報が出ている都市はなく、おだやかな一日になりそうです。")
    fl = fillers(X, rows)
    extra = ["%sでは雷雨のおそれがあります。" % names(thunder, 2) if thunder else "",
             ("晴れ間がのぞくのは%s%s都市です。" % (names(sunny, 3), kan(len(sunny))) if len(sunny) > 3 else "%sでは晴れ間がのぞく見込みです。" % names(sunny, 3)) if sunny else "",
             "%sは前の日より%s度%sなる見込みです。" % (big["ja"], kan(abs(big["dhi"])), "低く" if big["dhi"] < 0 else "高く") if big and abs(big["dhi"]) >= 4 else "",
             fl.get("japan", ""), ("お住まいの地域の天気は、左の天気欄でお確かめください。", "くわしい気温は上の図をご覧ください。")[(seed // 7) % 2], fl.get("sekki", ""), fl.get("moon", "")]
    return block_a(main, second, "世界三十都市のきょうの天気", world_picture(rows, coords), "きょうの世界の天気（%d月%d日の予報、気温は摂氏。資料：MET Norway）" % (X.month, X.day), body_text(must, extra, BODY_CAP)), "world/" + angle


# ───────── A2: a city of the day
def time_gap(tz):
    """(「十四時間」, 現地は日本より遅いか, 日本が正午のときの現地時刻)"""
    diff = tz - 540; h, m = divmod(abs(diff), 60); gap = kan(h) + "時間" + ("半" if m == 30 else "" if m == 0 else kan(m) + "分") if h else kan(m) + "分"
    t = 720 + diff; pre = ""
    if t < 0: t += 1440; pre = "前の日の"
    elif t >= 1440: t -= 1440; pre = "翌日の"
    return gap, diff < 0, pre + clock(datetime.time(t // 60, t % 60))


def city_picture(c, X):
    p = Page(580, 434); p.bar(0, 0, 580, 46, "%s　週間予報" % c["ja"], sans("Bold", 28)); days = []
    for k in range(7):
        key = (X + DAY * k).strftime("%Y%m%d")
        if key not in c["days"]: break
        days.append((X + DAY * k,) + c["days"][key])
    n = len(days); cw = min(580.0 / n, 112.0); ox = (580.0 - cw * n) / 2; tmin = min(d[2] for d in days) - 1; tmax = max(d[3] for d in days) + 1; y_top, y_bot = 212, 356
    def ty(t): return y_bot - (t - tmin) * (y_bot - y_top) / max(1, tmax - tmin)
    for k, (dt, ic, lo, hi) in enumerate(days):
        cx = ox + cw * (k + 0.5); wd = dt.weekday(); col = RED if wd == 6 else BLUE if wd == 5 else INK
        p.text((cx, 70), "%d日" % dt.day, sans("Bold", 22), INK, "mm"); p.text((cx, 96), "（%s）" % WEEK[wd], sans("Bold", 19), col, "mm")
        p.paste(icon(ICON_OF.get(ic, "cloud"), 60), cx - 30, 112)
        p.d.rounded_rectangle((cx - 11, ty(hi), cx + 11, ty(lo) + 1), radius=8, fill=(150, 145, 136), outline=INK, width=2)
        p.text((cx, ty(hi) - 17), "%d" % hi, sans("Bold", 25), RED, "mm"); p.text((cx, ty(lo) + 19), "%d" % lo, sans("Bold", 23), BLUE, "mm")
        if k: p.rule(ox + cw * k, 56, ox + cw * k, 392, 1, LIGHT)
        if k == 0: p.d.rectangle((ox + 2, 50, ox + cw - 2, 394), outline=INK, width=2)
    p.rule(0, 398, 580, 398, 2); gap, behind, noon = time_gap(c["tz"])
    p.fit_text((290, 417), "気温は摂氏　／　予報は毎日あたらしくなります" if c["id"] in HOME else "時差なし（日本と同じ時刻）" if c["tz"] == 540 else "日本との時差　%s（日本が正午のとき　現地は%s）" % (gap, noon), "Serif", "SemiBold", 21, 564, INK, "mm")
    return p.im


def city_story(X, rows, cities):
    j = jdn(X); r = rows[((j // 2) * 7 + 3) % len(rows)]; c = [q for q in cities if q["id"] == r["id"]][0]
    later = [c["days"][(X + DAY * k).strftime("%Y%m%d")] for k in range(1, 7) if (X + DAY * k).strftime("%Y%m%d") in c["days"]]
    main = r["ja"] + "は" + SKY[r["g"]]; second = "最高" + deg(r["hi"]) + "　最低" + deg(r["lo"])
    must = ["きょうの一都市は%s。" % r["ja"], content.CITY.get(r["id"], ""), "%sの%sは%sで、最高気温は%s、最低気温は%sの見込みです。" % (mdate(X), r["ja"], WORD[r["g"]], deg(r["hi"]), deg(r["lo"]))]
    if len(later) >= 3:
        d = sum(q[2] for q in later[:3]) / 3.0 - r["hi"]; wet = sum(1 for q in later if GROUP.get(q[0]) in ("rain", "thunder", "snow", "sleet"))
        must.append(("この先は気温が上がっていく見込みで、" if d >= 3 else "この先は気温が下がっていく見込みで、" if d <= -3 else "この先も気温の変化は小さく、") +
                    ("雨や雪の心配はほとんどありません。" if wet == 0 else "向こう%s日間のうち%s日は雨や雪の予報です。" % (kan(len(later)), kan(wet))))
    gap, behind, noon = time_gap(r["tz"])
    if r["id"] not in HOME: must.append("日本との時差はありません。" if r["tz"] == 540 else "日本との時差は%sで、日本が正午のとき現地は%sです。" % (gap, noon))
    fl = fillers(X, rows)
    return block_a(main, second, "きょうの一都市　世界の街から", city_picture(c, X), "%sの週間予報（赤は最高気温、青は最低気温。資料：MET Norway）" % r["ja"],
                   body_text(must, [fl.get("world", ""), fl.get("japan", "") if r["id"] not in ("tokyo", "osaka", "sapporo") else "", fl.get("sekki", ""), fl.get("moon", ""), fl["close"] if r["id"] in HOME else "遠い街の空を思い浮かべながら、きょうも良い一日をお過ごしください。"], BODY_CAP)), "city/" + r["id"]


# ───────── A3: calendar days
POSTER = {"0101": "元　日", "0107": "七　草", "setsubun": "節　分", "0214": "バレンタイン", "0303": "ひな祭り", "hachijuhachiya": "八十八夜", "0505": "こどもの日", "hahanohi": "母の日", "chichinohi": "父の日",
          "0707": "七　夕", "jugoya": "十五夜", "1031": "ハロウィーン", "1115": "七五三", "1224": "クリスマスイブ", "1225": "クリスマス", "1231": "大みそか"}
def poster(title, sub, kind, seed):
    p = Page(580, 434); p.paste(pattern(kind, 580, 434, seed), 0, 0)
    p.d.rectangle((60, 96, 520, 338), fill=PAPER, outline=INK, width=5); p.d.rectangle((72, 108, 508, 326), outline=INK, width=2)
    size = 118
    while font("Serif", "Black", size).getlength(title) > 400: size -= 4
    p.text((290, 188), title, serif("Black", size), INK, "mm"); p.rule(150, 274, 430, 274, 2); p.text((290, 299), sub, serif("SemiBold", 26), INK, "mm")
    return p.im


def sekki_picture(i, X):
    p = Page(580, 434); cx, cy, R1, R0 = 205, 217, 196, 118; d = p.d; f = serif("Bold", 21)
    for k in range(24):
        a0 = -90 + (k - 2) * 15 - 7.5; a1 = a0 + 15                                 # 立春 (index 2) at the top, clockwise through the year
        if k == i: d.pieslice((cx - R1, cy - R1, cx + R1, cy + R1), a0, a1, fill=INK)
        a = math.radians(a0); d.line((cx + R0 * math.cos(a), cy + R0 * math.sin(a), cx + R1 * math.cos(a), cy + R1 * math.sin(a)), fill=INK, width=1)
    d.ellipse((cx - R1, cy - R1, cx + R1, cy + R1), outline=INK, width=3); d.ellipse((cx - R0, cy - R0, cx + R0, cy + R0), fill=PAPER, outline=INK, width=2)
    for k in range(24):
        am = math.radians(-90 + (k - 2) * 15); rm = (R0 + R1) / 2; nm = astro.SEKKI_NAMES[k]
        for q, ch in enumerate(nm): rr = rm + 17 - 34 * q; d.text((cx + rr * math.cos(am), cy + rr * math.sin(am)), ch, font=f, fill=PAPER if k == i else INK, anchor="mm")
    for q, (ch, ang) in enumerate((("春", -45), ("夏", 45), ("秋", 135), ("冬", 225))):
        a = math.radians(ang); d.text((cx + 76 * math.cos(a), cy + 76 * math.sin(a)), ch, font=serif("Black", 40), fill=GREY, anchor="mm")
    d.line((cx - R0, cy, cx + R0, cy), fill=LIGHT, width=1); d.line((cx, cy - R0, cx, cy + R0), fill=LIGHT, width=1)
    nm, yomi = content.SEKKI[i][0], content.SEKKI[i][1]
    p.vtext((496, 54), nm, serif("Black", 132)); p.text((496, 340), yomi, sans("Bold", 22), GREY, "mm"); p.text((496, 384), "%d月%d日" % (X.month, X.day), sans("Bold", 28), INK, "mm")
    return p.im


def moon_picture(X, full):
    sky = (46, 44, 42); p = Page(580, 434, bg=sky); rng = random.Random(jdn(X))
    for _ in range(150): x, y, r = rng.random() * 580, rng.random() * 300, rng.choice((1, 1, 1, 2)); p.d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 146, 136) if not full else (96, 92, 86))
    p.paste(moon_disc(250, 0.5 if full else 0.0, sky), 165, 28)
    if full:                                                                         # a few soft "seas" on the disc
        for (dx, dy, rx, ry) in ((-34, -40, 34, 26), (22, -18, 26, 30), (-10, 30, 40, 22), (48, 36, 18, 14), (-58, 6, 16, 20)): p.d.ellipse((290 + dx - rx, 153 + dy - ry, 290 + dx + rx, 153 + dy + ry), fill=(206, 200, 186))
    p.d.rectangle((0, 304, 580, 434), fill=PAPER); p.rule(0, 304, 580, 304, 3); p.text((12, 324), "これからの月", sans("Bold", 20))
    for k in range(7):
        dt = X + DAY * (k + 1); cx = 44 + k * 82; p.paste(moon_disc(56, astro.moon_age(dt) / 29.530588861), cx - 28, 342); p.text((cx, 414), "%d日" % dt.day, sans("Bold", 19), INK, "mm")
    return p.im


def calendar_story(X, rows, kind, key):
    fl = fillers(X, rows); by = {r["id"]: r for r in rows}; close = "季節の移ろいを感じながら、どうぞ良い一日をお過ごしください。"
    if kind == "event":
        main, second, text, pat = content.EVENTS[key]
        return block_a(main, second, "きょうは何の日", poster(POSTER[key], "%d月%d日" % (X.month, X.day), pat, jdn(X)), "%d月%d日　%s" % (X.month, X.day, POSTER[key].replace("　", "")),
                       body_text([text], [fl.get("japan", ""), fl.get("world", ""), fl.get("sekki", ""), fl.get("moon", ""), close], BODY_CAP)), "event/" + key
    if kind == "sekki":
        nm, yomi, tag, text = content.SEKKI[key]; mins = astro.day_length(X)[0]; h, m = divmod(int(round(mins)), 60)
        extra = ["東京の昼の長さは%s時間%sです。" % (kan(h), kan(m) + "分" if m else "ちょうど"), fl.get("sekki", ""),
                 "季節が逆の南半球では、シドニーがきょう最高%sの予報です。" % deg(by["sydney"]["hi"]) if "sydney" in by else "", fl.get("japan", ""), fl.get("world", ""), fl.get("moon", ""), close]
        return block_a("きょうは" + nm, tag, "暦のはなし　二十四節気", sekki_picture(key, X), "二十四節気（一年を二十四に分けた季節の目じるし）　きょうは%s（%s）" % (nm, yomi), body_text([text], extra, BODY_CAP)), "sekki/" + nm
    full = key == 2; t = [q for q in astro.moon_phases(X, X) if q[1] == key][0][2]; ph = astro.moon_phases(X + DAY, X + DAY * 40)
    nxt_full = [q for q in ph if q[1] == 2][0][0]; nxt_new = [q for q in ph if q[1] == 0][0][0]
    fine = [by[k] for k in ("sapporo", "tokyo", "osaka", "fukuoka", "naha") if k in by and by[k]["g"] == "sun"]
    if full:
        must = [content.MOON_FULL, "満月の瞬間は日本時間の%sごろ。" % clock(t), "今夜の月も、ほぼまんまるに見えます。" if t.hour < 12 else "今夜はまんまるの月が楽しめます。"]
        extra = ["国内では%sが晴れの予報で、お月見にうってつけです。" % names(fine, 3).replace("など", "") if fine else "", "次の新月は%s、次の満月は%sです。" % (mdate(nxt_new), mdate(nxt_full)), fl.get("sekki", ""), fl.get("world", ""), fl.get("japan", ""), close]
        return block_a("きょうは満月", "夜空を照らす　まんまるの月", "月のはなし", moon_picture(X, True), "%d月%d日の満月と、これから一週間の月の形" % (X.month, X.day), body_text(must, extra, BODY_CAP)), "moon/full"
    must = [content.MOON_NEW, "新月の瞬間は日本時間の%sごろです。" % clock(t)]
    extra = ["国内では%sが晴れの予報で、星空を楽しめそうです。" % names(fine, 3).replace("など", "") if fine else "", "次の満月は%s、次の新月は%sです。" % (mdate(nxt_full), mdate(nxt_new)), fl.get("sekki", ""), fl.get("world", ""), fl.get("japan", ""), close]
    return block_a("きょうは新月", "星空を楽しむなら今夜", "月のはなし", moon_picture(X, False), "%d月%d日は新月。下は、これから一週間の月の形" % (X.month, X.day), body_text(must, extra, BODY_CAP)), "moon/new"


def top_article(X, rows, cities, coords):
    md = "%02d%02d" % (X.month, X.day)
    for key, dt in astro.special_dates(X.year).items():
        if dt == X: return calendar_story(X, rows, "event", key)
    if md in content.EVENTS: return calendar_story(X, rows, "event", md)
    i = astro.sekki_on(X)
    if i is not None: return calendar_story(X, rows, "sekki", i)
    ph = [q[1] for q in astro.moon_phases(X, X) if q[1] in (0, 2)]
    if ph: return calendar_story(X, rows, "moon", ph[0])
    return world_story(X, rows, coords) if jdn(X) % 2 == 0 else city_story(X, rows, cities)


# ═════════ block B — the lower block (1108 × 420): three boxes
BX = (0, 376, 752); BW = 356; BH = 396
def panel(p, k, title):
    x0 = BX[k]; p.box(x0, 0, x0 + BW, BH, 3); p.bar(x0, 0, x0 + BW, 50, title, sans("Bold", 30)); return x0


def kotoba_panel(p, X):
    x0 = panel(p, 0, "きょうのことば"); n = len(content.KOTOBA); word, yomi, mean = content.KOTOBA[(jdn(X) * 37 + 11) % n]
    lines = word.split("／"); longest = max(len(s) for s in lines); size = min(58, int(296 / longest)); pitch = size + 14
    p.fit_text((x0 + BW / 2, 72), yomi, "Sans", "Regular", 18, BW - 24, GREY, "mm")
    xr = x0 + BW - 22 - size / 2
    for q, s in enumerate(lines): p.vtext((xr - q * pitch, 94 + (0 if q == 0 else size * 0.9)), s, serif("Black", size))
    left = xr - (len(lines) - 1) * pitch - size / 2 - 22; p.rule(left, 96, left, BH - 14, 1, LIGHT)
    used = p.vflow(x0 + 14, left - 8, 98, BH - 16, mean, serif("Regular", 23), 34)
    if used < len(mean): print("    note: meaning cut (%s)" % word)
    return word.replace("／", "")


# ── puzzles
SYM = {"+": "＋", "-": "−", "*": "×", "/": "÷"}
def solve10(nums):
    """an expression that makes 10 from the four numbers (every step a whole number, no negatives), the plainest one found"""
    best = None
    def show(e, parent=None, right=False):
        if not isinstance(e, tuple): return str(e)
        op, a, b = e; s = show(a, op, False) + SYM[op] + show(b, op, True); lo = op in "+-"
        need = parent is not None and ((lo and parent in "*/") or (lo and parent == "-" and right) or (not lo and parent == "/" and right))
        return "（" + s + "）" if need else s
    def val(e):
        if not isinstance(e, tuple): return Fraction(e)
        op, a, b = e; x, y = val(a), val(b)
        if x is None or y is None: return None
        if op == "+": v = x + y
        elif op == "-": v = x - y
        elif op == "*": v = x * y
        else:
            if y == 0: return None
            v = x / y
        return v if v.denominator == 1 and v >= 0 else None
    for a, b, c, d in set(permutations(nums)):
        for o1, o2, o3 in product("+-*/", repeat=3):
            for e in ((o3, (o2, (o1, a, b), c), d), (o3, (o1, a, (o2, b, c)), d), (o2, (o1, a, b), (o3, c, d)), (o1, a, (o3, (o2, b, c), d)), (o1, a, (o2, b, (o3, c, d)))):
                if val(e) == 10:
                    s = show(e); score = s.count("（") * 3 + s.count("÷") * 2 + s.count("−") + len(s) * 0.01
                    if best is None or (score, s) < best: best = (score, s)
    return best[1] if best else None


def puzzle(X):
    """('make10' | 'seq' | 'maze', data, answer text shown the next day)"""
    j = jdn(X); rng = random.Random(j * 7919 + 13); kind = ("make10", "seq", "maze")[j % 3]
    if kind == "make10":
        while True:
            nums = sorted(rng.randint(1, 9) for _ in range(4))
            if sum(nums) == 10 or len(set(nums)) == 1: continue
            s = solve10(nums)
            if s and ("×" in s or "÷" in s): return kind, nums, "%s＝10" % s
    if kind == "seq":
        fam = rng.randint(0, 4)
        if fam == 0: a, d = rng.randint(1, 20), rng.randint(3, 12); seq = [a + d * k for k in range(6)]; rule = "%dずつ増える" % d
        elif fam == 1: a, r = rng.randint(1, 5), rng.choice((2, 2, 3)); seq = [a * r ** k for k in range(6)]; rule = "%d倍になっていく" % r
        elif fam == 2:
            a, d, k2 = rng.randint(1, 9), rng.randint(1, 4), rng.randint(1, 3); seq = [a]
            for k in range(5): seq.append(seq[-1] + d + k2 * k)
            rule = "増える数が%dずつ大きくなる" % k2
        elif fam == 3: c = rng.randint(0, 5); seq = [(k + 1) ** 2 + c for k in range(6)]; rule = "同じ数どうしをかけた数" + ("に%dを足す" % c if c else "")
        else:
            a, b = rng.randint(1, 4), rng.randint(2, 6); seq = [a, b]
            for k in range(4): seq.append(seq[-1] + seq[-2])
            rule = "前の二つの数を足す"
        return kind, seq[:5], "%d（%s）" % (seq[5], rule)
    W_, H_ = 12, 7; walls_r = [[True] * W_ for _ in range(H_)]; walls_d = [[True] * W_ for _ in range(H_)]; seen = [[False] * W_ for _ in range(H_)]; stack = [(0, 0)]; seen[0][0] = True
    while stack:
        x, y = stack[-1]; nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < W_ and 0 <= y + dy < H_ and not seen[y + dy][x + dx]]
        if not nb: stack.pop(); continue
        nx, ny = rng.choice(nb); seen[ny][nx] = True; stack.append((nx, ny))
        if nx > x: walls_r[y][x] = False
        elif nx < x: walls_r[y][nx] = False
        elif ny > y: walls_d[y][x] = False
        else: walls_d[ny][x] = False
    dist = {(0, 0): 0}; q = [(0, 0)]
    while q:
        x, y = q.pop(0)
        for nx, ny, ok in ((x + 1, y, x + 1 < W_ and not walls_r[y][x]), (x - 1, y, x > 0 and not walls_r[y][x - 1]), (x, y + 1, y + 1 < H_ and not walls_d[y][x]), (x, y - 1, y > 0 and not walls_d[y - 1][x])):
            if ok and (nx, ny) not in dist: dist[(nx, ny)] = dist[(x, y)] + 1; q.append((nx, ny))
    return kind, (W_, H_, walls_r, walls_d), "迷路はゴールまで%dマス" % dist[(W_ - 1, H_ - 1)]


def puzzle_panel(p, X):
    x0 = panel(p, 1, "頭の体操"); kind, data, ans = puzzle(X); cx = x0 + BW / 2
    if kind == "make10":
        p.text((cx, 84), "四つの数で　10 をつくろう", serif("Bold", 25), INK, "mm")
        for k, v in enumerate(data):
            bx = x0 + 26 + k * 78; p.d.rounded_rectangle((bx, 116, bx + 68, 206), radius=10, outline=INK, width=3); p.text((bx + 34, 160), str(v), sans("Black", 62), INK, "mm")
        p.text((cx, 240), "＋　−　×　÷　と（　）が使えます", sans("Bold", 20), INK, "mm"); p.text((cx, 272), "数の順番は自由です", sans("Regular", 19), GREY, "mm")
    elif kind == "seq":
        p.text((cx, 84), "□ に入る数は？", serif("Bold", 25), INK, "mm"); s = "　".join(str(v) for v in data) + "　□"
        p.fit_text((cx, 168), s, "Sans", "Black", 50, BW - 28, INK, "mm"); p.text((cx, 250), "数のならび方のきまりを見つけよう", sans("Regular", 19), GREY, "mm")
    else:
        W_, H_, wr, wd = data; cs = 25; mx, my = cx - W_ * cs / 2, 100; p.text((cx, 78), "スタートからゴールまで進もう", serif("Bold", 22), INK, "mm")
        p.d.rectangle((mx, my, mx + W_ * cs, my + H_ * cs), outline=INK, width=3)
        for y in range(H_):
            for x in range(W_):
                if x + 1 < W_ and wr[y][x]: p.d.line((mx + (x + 1) * cs, my + y * cs, mx + (x + 1) * cs, my + (y + 1) * cs), fill=INK, width=2)
                if y + 1 < H_ and wd[y][x]: p.d.line((mx + x * cs, my + (y + 1) * cs, mx + (x + 1) * cs, my + (y + 1) * cs), fill=INK, width=2)
        p.d.ellipse((mx + 5, my + 5, mx + cs - 5, my + cs - 5), fill=RED); p.d.rectangle((mx + (W_ - 1) * cs + 6, my + (H_ - 1) * cs + 6, mx + W_ * cs - 6, my + H_ * cs - 6), fill=BLUE)
        p.d.ellipse((x0 + 40, 291, x0 + 54, 305), fill=RED); p.text((x0 + 60, 298), "スタート", sans("Bold", 18)); p.d.rectangle((x0 + 190, 291, x0 + 204, 305), fill=BLUE); p.text((x0 + 210, 298), "ゴール", sans("Bold", 18))
    p.rule(x0 + 12, 326, x0 + BW - 12, 326, 1, GREY); p.text((x0 + 16, 346), "きのうの答え", sans("Bold", 18), GREY)
    p.fit_text((cx, 373), puzzle(X - DAY)[2], "Sans", "Bold", 22, BW - 28, INK, "mm")
    return kind


def koyomi_panel(p, X):
    x0 = panel(p, 2, "暦のメモ"); rows = []
    n = (X - datetime.date(X.year, 1, 1)).days + 1; total = (datetime.date(X.year + 1, 1, 1) - datetime.date(X.year, 1, 1)).days
    rows.append(("ことし", "%d日目" % n, "残り %d日" % (total - n) if total - n else "きょうで一年が終わります"))
    k = astro.kyureki(X)
    if k: rows.append(("旧　暦", "%s%d月%d日" % ("閏" if k[2] else "", k[0], k[1]), "六曜　%s" % astro.rokuyo(X)))
    i = astro.sekki_on(X); nd, ni = astro.next_sekki(X)
    rows.append(("節　気", "きょう　%s" % astro.SEKKI_NAMES[i] if i is not None else "次は　%s" % astro.SEKKI_NAMES[ni], "次は%s　%d月%d日" % (astro.SEKKI_NAMES[ni], nd.month, nd.day) if i is not None else "%d月%d日（あと%d日）" % (nd.month, nd.day, (nd - X).days)))
    today = [q[1] for q in astro.moon_phases(X, X)]; ph = [q for q in astro.moon_phases(X + DAY, X + DAY * 32) if q[1] in (0, 2)][0]; label = "満月" if ph[1] == 2 else "新月"
    rows.append(("月", "きょう　%s" % ("新月", "上弦", "満月", "下弦")[today[0]] if today else "月齢　%.1f" % astro.moon_age(X), "%sまで　あと%d日" % (label, (ph[0] - X).days)))
    m0 = int(round(astro.day_length(X)[0])); m1 = int(round(astro.day_length(X - DAY)[0])); d = m0 - m1
    rows.append(("東京の昼", "%d時間%02d分" % (m0 // 60, m0 % 60), "きのうと同じ" if d == 0 else "きのうより %d分%s" % (abs(d), "長い" if d > 0 else "短い")))
    rh = (BH - 50 - 6) / float(len(rows))
    for q, (lab, v, sub) in enumerate(rows):
        y = 53 + rh * q; p.text((x0 + 16, y + rh * 0.33), lab, serif("Bold", 24)); p.fit_text((x0 + BW - 16, y + rh * 0.33), v, "Serif", "Bold", 26, BW - 150, INK, "rm")
        p.fit_text((x0 + BW - 16, y + rh * 0.74), sub, "Sans", "Regular", 18, BW - 40, GREY, "rm")
        if q: p.rule(x0 + 12, y, x0 + BW - 12, y, 1, GREY)


def block_b(X):
    p = Page(B_W, B_H); w = kotoba_panel(p, X); k = puzzle_panel(p, X); koyomi_panel(p, X)
    p.text((B_W - 2, 409), "天気の資料　MET Norway（CC BY 4.0）　／　地図　Natural Earth", sans("Regular", 14), GREY, "rm")
    return p.im, "%s, %s" % (w, k)


def edition(X, cities, coords):
    rows = facts(cities, X)
    if len(rows) < 20: return None, "only %d cities have a forecast for this day" % len(rows)
    a, what = top_article(X, rows, cities, coords); b, what_b = block_b(X)
    im = Image.new("RGB", (IMG_W, IMG_H), PAPER); im.paste(a, (0, 0)); im.paste(b, (0, A_H + GAP))
    return im, what + " | " + what_b


def final_now(X, now):
    """is this the last refresh for edition X? From 12:00 UTC on the day before (the first places need it at about 16:00 UTC that day), or any time on the day itself.
    need.py uses the same rule."""
    k = (X - now.date()).days
    return k <= 0 or (k == 1 and now.hour >= 12)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--feed", default="weather.txt"); ap.add_argument("--cities", default="cities.json"); ap.add_argument("--out", default="feed")
    ap.add_argument("--now", default=""); ap.add_argument("--dates", default=""); ap.add_argument("--force", action="store_true"); ap.add_argument("--full-color", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="draw tomorrow's edition in memory and write nothing: checks fonts, vertical layout and the calendar library"); args = ap.parse_args()
    require_layout()
    cities = read_feed(args.feed); coords = {c[0]: (c[5], c[6]) for c in json.load(open(args.cities, encoding="utf-8"))}
    now = datetime.datetime.strptime(args.now, "%Y-%m-%dT%H:%MZ") if args.now else datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None); D = now.date()
    bh = back.data_hash()
    if args.selftest:
        im, what = edition(D + DAY, cities, coords)
        if im is None or im.size != (IMG_W, IMG_H): raise SystemExit("selftest failed: " + str(what))
        bim, bwhat = back.back_block(D + DAY, jdn(D + DAY))
        if bim.size != (back.BK_W, back.BK_H): raise SystemExit("selftest failed (back): " + bwhat)
        what += " | back: " + bwhat
        if any(x.size != yearly.OUT for x in yearly.pages(D.year + 1)): raise SystemExit("selftest failed (year)")
        print("selftest ok:", (D + DAY).isoformat(), what, "| fonts:", sorted(set(os.path.basename(f.path) for f in __import__("draw")._fonts.values()))); return
    os.makedirs(args.out, exist_ok=True); sp = os.path.join(args.out, "state.json"); state = json.load(open(sp)) if os.path.exists(sp) else {}
    targets = [datetime.datetime.strptime(s, "%Y%m%d").date() for s in args.dates.split(",") if s] or [D + DAY * k for k in range(4)]
    back_only = [datetime.datetime.strptime(k, "%Y%m%d").date() for k, v in sorted(state.items()) if v.get("back") != bh and k >= (D - DAY * 2).strftime("%Y%m%d")]
    back_only = [X for X in back_only if X not in targets]; targets += back_only               # listed editions whose back block is out of date: only the back is redrawn
    made = []                                                                            # nothing is written until every edition is ready: a crash must not leave pictures and index out of step
    q = lambda im: im if args.full_color else im.quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    for X in targets:
        key = X.strftime("%Y%m%d"); st = state.get(key); last = final_now(X, now)             # the last refresh: from noon UTC on the day before
        redo_page = not (st and not args.force and (st.get("final") or not last)) and X not in back_only
        redo_back = redo_page or args.force or not st or st.get("back") != bh                 # the back block: date only — redrawn when its texts or drawing change
        if not redo_page and not redo_back: continue
        im, what = None, (st or {}).get("what", "")
        if redo_page:
            im, what = edition(X, cities, coords)
            if im is None: print(key, "skipped:", what); continue
        bim, bwhat = back.back_block(X, jdn(X))
        made.append((key, jdn(X) % 7, last if redo_page else st.get("final"), what, q(im) if im is not None else None, q(bim), bwhat))
    for key, slot, last, what, out, bout, bwhat in made:
        if out is not None:
            path = os.path.join(args.out, "p%d.png" % slot); out.save(path + ".tmp", format="PNG", optimize=True); os.replace(path + ".tmp", path)
            print(key, "-> p%d.png" % slot, "(%d KB)" % (os.path.getsize(path) // 1024), what)
        bpath = os.path.join(args.out, "b%d.png" % slot); bout.save(bpath + ".tmp", format="PNG", optimize=True); os.replace(bpath + ".tmp", bpath)
        print(key, "-> b%d.png" % slot, "(%d KB)" % (os.path.getsize(bpath) // 1024), bwhat)
        for k in [k for k, v in state.items() if v["slot"] == slot and k != key]: del state[k]
        old = state.get(key, {})
        state[key] = {"slot": slot, "made": D.isoformat() if out is not None else old.get("made", D.isoformat()), "final": last, "w": IMG_W, "h": IMG_H, "what": what,
                      "back": bh, "back_what": bwhat}
    for k in [k for k in state if k < (D - DAY * 2).strftime("%Y%m%d")]: del state[k]
    json.dump(state, open(sp, "w"), indent=1, sort_keys=True, ensure_ascii=False)
    # index.txt — format 1, never to change: header, then one line per edition: date|slot|width|height
    # (added 2026-12-06, readers ignore extra fields: a 5th field "b" = b<slot>.png is the back-page block for this same date)
    lines = ["CMI-TIMES|1|%s|Mirai Times daily edition. Weather: MET Norway (CC BY 4.0). Map: Natural Earth." % now.strftime("%Y-%m-%dT%H:%MZ")] + \
            ["%s|%d|%d|%d%s" % (k, v["slot"], v["w"], v["h"], "|b" if v.get("back") else "") for k, v in sorted(state.items())]
    open(os.path.join(args.out, "index.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("index:", len(lines) - 1, "editions")
    yearly.update(args.out, now)


if __name__ == "__main__":
    main()
