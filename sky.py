# -*- coding: utf-8 -*-
"""Mirai Times daily edition — tonight's sky over Tokyo at 20:00 JST (PyEphem): the Moon, the bright planets, close pairs, meteor showers.
Everything is computed; nothing is looked up. Japan civil dates (UTC+9)."""
import math, datetime
import ephem
from astro import JST, jst, moon_phases, day_length

LAT, LON, ELEV = "35.6895", "139.6917", 40                        # 東京
PLANETS = [("水星", ephem.Mercury), ("金星", ephem.Venus), ("火星", ephem.Mars), ("木星", ephem.Jupiter), ("土星", ephem.Saturn)]
STARS = [("Sirius", "シリウス"), ("Betelgeuse", "ベテルギウス"), ("Rigel", "リゲル"), ("Procyon", "プロキオン"), ("Aldebaran", "アルデバラン"), ("Capella", "カペラ"),
         ("Pollux", "ポルックス"), ("Vega", "ベガ"), ("Altair", "アルタイル"), ("Deneb", "デネブ"), ("Arcturus", "アークトゥルス"), ("Spica", "スピカ"),
         ("Antares", "アンタレス"), ("Regulus", "レグルス"), ("Fomalhaut", "フォーマルハウト")]
DIRS = ["北", "北東", "東", "南東", "南", "南西", "西", "北西"]
# 惑星のいる星座 (黄道の近く) — ephem.constellation() の略号 → 日本語
CONST_JA = {"Ari": "おひつじ座", "Tau": "おうし座", "Gem": "ふたご座", "Cnc": "かに座", "Leo": "しし座", "Vir": "おとめ座", "Lib": "てんびん座", "Sco": "さそり座",
            "Oph": "へびつかい座", "Sgr": "いて座", "Cap": "やぎ座", "Aqr": "みずがめ座", "Psc": "うお座", "Cet": "くじら座", "Ori": "オリオン座", "Sex": "ろくぶんぎ座",
            "Crt": "コップ座", "Crv": "からす座", "Hya": "うみへび座", "Sct": "たて座", "Ser": "へび座", "Peg": "ペガスス座", "Aur": "ぎょしゃ座", "LMi": "こじし座",
            "Mon": "いっかくじゅう座", "Eri": "エリダヌス座", "And": "アンドロメダ座", "Aql": "わし座", "Lup": "おおかみ座", "CMi": "こいぬ座"}
# 星図に引く線: (名前, [(星, 星)], 点線か, 名前を書くか) — 星は ephem の明るい星の表にあるものだけ
ASTERISMS = [("オリオン座", [("Betelgeuse", "Bellatrix"), ("Bellatrix", "Mintaka"), ("Betelgeuse", "Alnitak"), ("Mintaka", "Alnilam"), ("Alnilam", "Alnitak"),
                             ("Mintaka", "Rigel"), ("Alnitak", "Saiph"), ("Rigel", "Saiph")], False, True),
             ("冬の大三角", [("Betelgeuse", "Procyon"), ("Procyon", "Sirius"), ("Sirius", "Betelgeuse")], True, True),
             ("春の大三角", [("Arcturus", "Spica"), ("Spica", "Denebola"), ("Denebola", "Arcturus")], True, True),
             ("夏の大三角", [("Vega", "Altair"), ("Altair", "Deneb"), ("Deneb", "Vega")], True, True),
             ("秋の四辺形", [("Markab", "Scheat"), ("Scheat", "Alpheratz"), ("Alpheratz", "Algenib"), ("Algenib", "Markab")], False, True),
             ("アンドロメダ座", [("Alpheratz", "Mirach"), ("Mirach", "Almach")], False, False),
             ("わし座", [("Tarazed", "Altair"), ("Altair", "Alshain")], False, False),
             ("ふたご座", [("Castor", "Pollux")], False, False)]
CLUSTER = ("Alcyone", "すばる")                                     # プレアデス星団 (いちばん明るい星の位置に描く)
SHOWERS = [(1, 4, "しぶんぎ座"), (4, 22, "こと座"), (5, 6, "みずがめ座η"), (8, 13, "ペルセウス座"), (10, 21, "オリオン座"), (11, 17, "しし座"), (12, 14, "ふたご座")]
PHASE_NAMES = [(1.5, "新月"), (4.5, "三日月"), (6.0, "夕月"), (9.0, "上弦の月"), (12.0, "宵月"), (13.5, "十三夜の月"), (14.5, "小望月"), (16.0, "満月"),
               (17.0, "十六夜の月"), (18.0, "立待月"), (19.0, "居待月"), (20.0, "寝待月"), (21.0, "更待月"), (24.0, "下弦の月"), (28.0, "有明月"), (31.0, "新月")]


def observer(utc):
    o = ephem.Observer(); o.lat, o.lon, o.elevation = LAT, LON, ELEV; o.date = ephem.Date(utc); return o


def direction(az):
    return DIRS[int(((math.degrees(az) + 22.5) % 360.0) // 45)]


def phase_name(age, today=None):
    """the Moon's name for the night. 新月・上弦・満月・下弦 only on their own day (today = that day's phase kind, or None)"""
    if today is not None: return ("新月", "上弦の月", "満月", "下弦の月")[today]
    name = "新月"
    for top, nm in PHASE_NAMES:
        if age < top: name = nm; break
    if name == "新月": return "二日月" if age < 15 else "有明月"
    if name == "上弦の月": return "夕月" if age < 7.9 else "宵月"
    if name == "満月": return "小望月" if age < 14.8 else "十六夜の月"
    if name == "下弦の月": return "更待月" if age < 22.1 else "有明月"
    return name


def _event(fn, body, day_end):
    try:
        t = fn(body)
        return jst(t) if t < day_end else None
    except (ephem.AlwaysUpError, ephem.NeverUpError):
        return None


def tonight(d):
    """{moon: {...}, evening: [(name, dir, alt, mag)], dawn: [...], notes: [str], month: str, sunset: datetime}"""
    t20 = datetime.datetime(d.year, d.month, d.day, 20) - JST
    o = observer(t20)
    moon = ephem.Moon(o)
    age = float(ephem.Date(t20) - ephem.previous_new_moon(t20))
    start = datetime.datetime(d.year, d.month, d.day) - JST; day_end = ephem.Date(start + datetime.timedelta(days=1))
    o0 = observer(start)
    rise = _event(o0.next_rising, ephem.Moon(), day_end); sets = _event(o0.next_setting, ephem.Moon(), day_end)
    today = [kind for _, kind, _ in moon_phases(d, d)]
    mrec = {"age": age, "phase": moon.phase / 100.0, "name": phase_name(age, today[0] if today else None), "rise": rise, "set": sets,
            "alt": math.degrees(moon.alt), "az": float(moon.az), "dir": direction(moon.az), "frac": age / 29.530588}
    evening, bodies = [], {}
    for name, cls in PLANETS:
        p = cls(o); bodies[name] = p
        if math.degrees(p.alt) > 5: evening.append((name, direction(p.az), math.degrees(p.alt), float(p.mag), float(p.az)))
    # 明け方: あすの日の出の 50 分前
    o1 = observer(start + datetime.timedelta(days=1)); sr = o1.next_rising(ephem.Sun()); od = observer(ephem.Date(sr - 50 * ephem.minute))
    names_eve = {e[0] for e in evening}; dawn = []
    for name, cls in PLANETS:
        p = cls(od)
        if math.degrees(p.alt) > 5 and name not in names_eve: dawn.append((name, direction(p.az), math.degrees(p.alt), float(p.mag)))
    notes = []
    # 月の満ち欠けの節目 (きょう)
    for day, kind, when in moon_phases(d, d):
        notes.append(("きょうは新月です。月が見えず、星を眺めるのにうってつけの夜です。", "きょうは上弦の月。夕方の南の空に、右半分が光る月が見えます。",
                      "きょうは満月です。一晩じゅう、明るい月が夜空を照らします。", "きょうは下弦の月。夜半すぎに昇り、明け方の南の空に見えます。")[kind])
    # 流れ星
    for m, day, name in SHOWERS:
        peak = datetime.date(d.year, m, day); k = (d - peak).days
        if -2 <= k <= 1:
            moonlit = mrec["phase"] > 0.6
            notes.append("%s流星群が見ごろです（極大は%d日ごろ）。%s" % (name, day, "月明かりが明るいので、月を背にして眺めましょう。" if moonlit else "空の暗い場所で、広く空を見渡してみましょう。"))
    # 月と惑星・惑星どうしの接近 (午後 8 時、どちらも地平線の上)
    if mrec["alt"] > 3:
        for name, p in bodies.items():
            if math.degrees(p.alt) > 3:
                sep = math.degrees(ephem.separation(moon, p))
                if sep < 6: notes.append("月と%sが並んで見えます（%s の空、月から%d度ほど）。" % (name, direction(p.az), round(sep)))
    keys = list(bodies)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = bodies[keys[i]], bodies[keys[j]]
            if math.degrees(a.alt) > 3 and math.degrees(b.alt) > 3 and math.degrees(ephem.separation(a, b)) < 3:
                notes.append("%sと%sが接近しています（%s の空）。" % (keys[i], keys[j], direction(a.az)))
    if any(e[0] == "金星" for e in evening): notes.append("西の空に「宵の明星」金星が明るく輝いています。")
    elif any(e[0] == "金星" for e in dawn): notes.append("明け方の東の空に「明けの明星」金星が見えます。")
    notes += figure_notes(o, 4 - len(notes) - 1)
    if not any(n.startswith("きょうは新月") or n.startswith("きょうは満月") for n in notes):
        if mrec["phase"] > 0.85: notes.append("月明かりが明るく、暗い星は見えにくい夜です。")
        elif mrec["phase"] < 0.15: notes.append("月明かりが少なく、星を眺めるのにうってつけの夜です。")
    stars = []
    for key, ja in STARS:
        st = ephem.star(key); st.compute(o)
        if math.degrees(st.alt) > 10: stars.append((ja, math.degrees(st.alt), float(st.az)))
    _, sunrise, sunset = day_length(d)
    chart = {}
    keys = [k for k, _ in STARS] + [s for _, segs, _, _ in ASTERISMS for seg in segs for s in seg] + [CLUSTER[0]]
    ja = dict(STARS); ja[CLUSTER[0]] = CLUSTER[1]
    for key in dict.fromkeys(keys):
        st = ephem.star(key); st.compute(o); chart[key] = (ja.get(key), math.degrees(st.alt), float(st.az), float(st.mag))
    return {"moon": mrec, "evening": sorted(evening, key=lambda e: e[4]), "dawn": dawn, "notes": notes, "sunset": sunset, "stars": stars,
            "sunrise": jst(sr), "planets": planet_rows(t20, sr), "week": moon_week(d), "phases": next_phases(d), "chart": chart}


# 今夜の見どころに書く星の並び: (名前, 星, 見つけ方)
FIGURES = [("オリオン座", ["Betelgeuse", "Rigel", "Alnilam"], "三つ並んだ星と、赤いベテルギウス・青白いリゲルが目じるしです。"),
           ("冬の大三角", ["Betelgeuse", "Procyon", "Sirius"], "ベテルギウス、プロキオン、シリウスを結ぶ大きな三角形です。"),
           ("春の大三角", ["Arcturus", "Spica", "Denebola"], "アークトゥルス、スピカ、デネボラを結ぶ三角形です。"),
           ("夏の大三角", ["Vega", "Altair", "Deneb"], "ベガ、アルタイル、デネブを結ぶ大きな三角形です。"),
           ("秋の四辺形", ["Markab", "Scheat", "Alpheratz", "Algenib"], "ペガスス座の胴体にあたる、大きな四角形です。"),
           ("すばる", ["Alcyone"], "小さな星の集まり。双眼鏡で見ると、たくさんの星が見えます。"),
           ("北斗七星", ["Dubhe", "Merak", "Phecda", "Megrez", "Alioth", "Mizar", "Alkaid"], "ひしゃくの形に並ぶ七つの星です。"),
           ("アンタレス", ["Antares"], "さそり座の赤い一等星です。"),
           ("フォーマルハウト", ["Fomalhaut"], "ほかに明るい星の少ない秋の南の空で、ひとつだけ目立つ一等星です。")]
NORTH = ("北斗七星",)                                               # 北の空 (星図の外) でも書く


def figure_notes(o, room):
    """星の並びのうち、午後 8 時に高く見えるものから (どれも地平線から 15 度より上・東〜南〜西)"""
    if room <= 0: return []
    found = []
    for name, keys, how in FIGURES:
        pts = []
        for key in keys:
            st = ephem.star(key); st.compute(o); pts.append((math.degrees(st.alt), float(st.az)))
        if min(a for a, _ in pts) < 15: continue
        x = sum(math.cos(z) for _, z in pts); y = sum(math.sin(z) for _, z in pts); az = math.atan2(y, x) % (2 * math.pi); alt = sum(a for a, _ in pts) / len(pts)
        north = name in NORTH
        if not north and not (math.radians(70) <= az <= math.radians(290)): continue
        where = "頭の上近く" if alt > 70 else ("%sの高い空" if alt > 50 else "%sの空" if alt > 25 else "%sの低い空") % direction(az)
        verb = "見えます"
        if not north and az < math.radians(160) and alt < 40: verb = "昇ってきました"
        elif not north and az > math.radians(220) and alt < 35: verb = "西へ傾いています"
        found.append((alt, "%sが%sに%s。%s" % (name, where, verb, how)))
    return [t for _, t in sorted(found, reverse=True)[:room]]


def _hm(t): return "%d:%02d" % (t.hour, t.minute)


def planet_rows(t20, sunrise):
    """five rows (name, seen, head, detail, constellation, mag) — seen = all / evening / dawn / none: at 8 pm and 50 minutes before tomorrow's sunrise"""
    rows = []; o20 = observer(t20); od = observer(ephem.Date(sunrise - 50 * ephem.minute))
    for name, cls in PLANETS:
        p = cls(o20); a20 = math.degrees(p.alt); q = cls(od); ad = math.degrees(q.alt)
        con = CONST_JA.get(ephem.constellation(p)[0], ""); mag = float(p.mag); el = abs(math.degrees(p.elong))
        if a20 > 5 and ad > 5:
            seen, head, detail = "all", "宵から明け方まで", "午後8時は%s・高さ%d度、明け方は%s・高さ%d度" % (direction(p.az), round(a20), direction(q.az), round(ad))
        elif a20 > 5:
            st = observer(t20).next_setting(cls())
            seen, head, detail = "evening", "宵の空", "午後8時は%s・高さ%d度、%sに沈む" % (direction(p.az), round(a20), _hm(jst(st)))
        elif ad > 5:
            ro = observer(t20); rs = ro.next_rising(cls()); rd = direction(cls(observer(rs)).az); r_ = jst(rs)
            late = r_.hour >= 12                                            # 真夜中より前に昇る
            seen, head = "dawn", ("夜更けから明け方" if late else "明け方の空")
            detail = "%sに%sから昇り、明け方は%s・高さ%d度" % (_hm(r_), rd, direction(q.az), round(ad))
        elif el >= 20 and math.degrees(cls(observer(t20 + datetime.timedelta(hours=4))).alt) > 5:    # 真夜中には見える
            rs = jst(observer(t20).next_rising(cls()))
            seen, head, detail = "none", "夜中に見えます", "%sに昇り、真夜中ごろ見えます" % _hm(rs)
        else:
            seen, head, detail = "none", "見えません", "太陽に近い方向にあります"
        rows.append((name, seen, head, detail, con, mag))
    return rows


def moon_week(d):
    """seven days from d: (date, age at 8 pm, phase kind of that day or None) — kind 0 new, 1 first quarter, 2 full, 3 last quarter"""
    kinds = {day: kind for day, kind, _ in moon_phases(d, d + datetime.timedelta(days=6))}
    out = []
    for k in range(7):
        x = d + datetime.timedelta(days=k); t = datetime.datetime(x.year, x.month, x.day, 20) - JST
        out.append((x, float(ephem.Date(t) - ephem.previous_new_moon(t)), kinds.get(x)))
    return out


def next_phases(d):
    """the next four phases after today: [(date, kind)]"""
    return [(day, kind) for day, kind, _ in moon_phases(d + datetime.timedelta(days=1), d + datetime.timedelta(days=40))][:4]


if __name__ == "__main__":
    import sys
    d = datetime.date(2026, 12, 6) if len(sys.argv) < 2 else datetime.datetime.strptime(sys.argv[1], "%Y%m%d").date()
    r = tonight(d)
    print(d, "moon age %.1f %s phase %.2f rise %s set %s alt %.0f %s" % (r["moon"]["age"], r["moon"]["name"], r["moon"]["phase"], r["moon"]["rise"], r["moon"]["set"], r["moon"]["alt"], r["moon"]["dir"]))
    print(" evening:", [(n, dr, round(a), round(m, 1)) for n, dr, a, m, _ in r["evening"]]); print(" dawn:", [(n, dr, round(a), round(m, 1)) for n, dr, a, m in r["dawn"]])
    print(" sunset:", r["sunset"].strftime("%H:%M")); print(" notes:", r["notes"])
