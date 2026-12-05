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
SHOWERS = [(1, 4, "しぶんぎ座"), (4, 22, "こと座"), (5, 6, "みずがめ座η"), (8, 13, "ペルセウス座"), (10, 21, "オリオン座"), (11, 17, "しし座"), (12, 14, "ふたご座")]
PHASE_NAMES = [(1.5, "新月"), (4.5, "三日月"), (6.0, "夕月"), (9.0, "上弦の月"), (12.0, "宵月"), (13.5, "十三夜の月"), (14.5, "小望月"), (16.0, "満月"),
               (17.0, "十六夜の月"), (18.0, "立待月"), (19.0, "居待月"), (20.0, "寝待月"), (21.0, "更待月"), (24.0, "下弦の月"), (28.0, "有明月"), (31.0, "新月")]


def observer(utc):
    o = ephem.Observer(); o.lat, o.lon, o.elevation = LAT, LON, ELEV; o.date = ephem.Date(utc); return o


def direction(az):
    return DIRS[int(((math.degrees(az) + 22.5) % 360.0) // 45)]


def phase_name(age):
    for top, name in PHASE_NAMES:
        if age < top: return name
    return "新月"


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
    mrec = {"age": age, "phase": moon.phase / 100.0, "name": phase_name(age), "rise": rise, "set": sets,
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
    if not any(n.startswith("きょうは新月") or n.startswith("きょうは満月") for n in notes):
        if mrec["phase"] > 0.85: notes.append("月明かりが明るく、暗い星は見えにくい夜です。")
        elif mrec["phase"] < 0.15: notes.append("月明かりが少なく、星を眺めるのにうってつけの夜です。")
    stars = []
    for key, ja in STARS:
        st = ephem.star(key); st.compute(o)
        if math.degrees(st.alt) > 10: stars.append((ja, math.degrees(st.alt), float(st.az)))
    _, sunrise, sunset = day_length(d)
    return {"moon": mrec, "evening": sorted(evening, key=lambda e: e[4]), "dawn": dawn, "notes": notes, "sunset": sunset, "stars": stars}


if __name__ == "__main__":
    import sys
    d = datetime.date(2026, 12, 6) if len(sys.argv) < 2 else datetime.datetime.strptime(sys.argv[1], "%Y%m%d").date()
    r = tonight(d)
    print(d, "moon age %.1f %s phase %.2f rise %s set %s alt %.0f %s" % (r["moon"]["age"], r["moon"]["name"], r["moon"]["phase"], r["moon"]["rise"], r["moon"]["set"], r["moon"]["alt"], r["moon"]["dir"]))
    print(" evening:", [(n, dr, round(a), round(m, 1)) for n, dr, a, m, _ in r["evening"]]); print(" dawn:", [(n, dr, round(a), round(m, 1)) for n, dr, a, m in r["dawn"]])
    print(" sunset:", r["sunset"].strftime("%H:%M")); print(" notes:", r["notes"])
