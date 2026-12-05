# -*- coding: utf-8 -*-
"""Mirai Times daily edition — calendar and astronomy (all dates are Japan civil dates, UTC+9).
Uses PyEphem. Solar terms = instants when the Sun's apparent ecliptic longitude reaches multiples of 15 degrees."""
import math, datetime
import ephem

JST = datetime.timedelta(hours=9)
SEKKI_NAMES = ["小寒", "大寒", "立春", "雨水", "啓蟄", "春分", "清明", "穀雨", "立夏", "小満", "芒種", "夏至", "小暑", "大暑", "立秋", "処暑", "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至"]
ROKUYO = ["大安", "赤口", "先勝", "友引", "先負", "仏滅"]


def jst(ed):
    """ephem date -> datetime in Japan time"""
    return ephem.Date(ed).datetime() + JST


def sun_lon(ed):
    """apparent geocentric ecliptic longitude of the Sun (degrees, equinox of date)"""
    s = ephem.Sun(ed); return math.degrees(ephem.Ecliptic(ephem.Equatorial(s.g_ra, s.g_dec, epoch=ed)).lon) % 360.0


def _cross(target, guess):
    lo, hi = guess - 8.0, guess + 8.0
    for _ in range(48):
        mid = (lo + hi) / 2
        if ((sun_lon(mid) - target + 180.0) % 360.0) - 180.0 < 0: lo = mid
        else: hi = mid
    return (lo + hi) / 2


_sekki_cache = {}
def sekki_year(year):
    """[(date, index 0..23, datetime JST)] — the 24 solar terms of a calendar year, 小寒 first"""
    if year not in _sekki_cache:
        out = []
        for i in range(24):
            t = _cross((285 + 15 * i) % 360, float(ephem.Date(datetime.datetime(year, 1, 5, 12))) + i * 15.2184)
            out.append((jst(t).date(), i, jst(t)))
        _sekki_cache[year] = out
    return _sekki_cache[year]


def sekki_on(d):
    for dt, i, _ in sekki_year(d.year):
        if dt == d: return i
    return None


def next_sekki(d):
    """(date, index) of the first solar term after d"""
    for y in (d.year, d.year + 1):
        for dt, i, _ in sekki_year(y):
            if dt > d: return dt, i


def moon_phases(start, end):
    """[(date JST, kind, datetime JST)] kind: 0 new, 1 first quarter, 2 full, 3 last quarter — between two dates (inclusive)"""
    out = []; t0 = ephem.Date(datetime.datetime(start.year, start.month, start.day) - datetime.timedelta(days=2))
    for kind, fn in ((0, ephem.next_new_moon), (1, ephem.next_first_quarter_moon), (2, ephem.next_full_moon), (3, ephem.next_last_quarter_moon)):
        t = t0
        while True:
            t = fn(t); j = jst(t)
            if j.date() > end: break
            if j.date() >= start: out.append((j.date(), kind, j))
            t = ephem.Date(t + 1)
    return sorted(out)


def moon_age(d):
    """days since the last new moon, at noon Japan time"""
    noon = ephem.Date(datetime.datetime(d.year, d.month, d.day, 12) - JST); return float(noon - ephem.previous_new_moon(noon))


def day_length(d, lat=35.6762, lon=139.6503):
    """minutes between sunrise and sunset on date d (local UTC+9 date) — Tokyo by default"""
    o = ephem.Observer(); o.lat, o.lon, o.elevation, o.pressure, o.horizon = str(lat), str(lon), 0, 0, "-0:51"
    o.date = ephem.Date(datetime.datetime(d.year, d.month, d.day, 0) - JST)
    sun = ephem.Sun(); r = o.next_rising(sun); o.date = r; s = o.next_setting(sun)
    return (float(s) - float(r)) * 1440.0, jst(r), jst(s)


_ky_cache = {}
def _lunar_year(wy):
    """lunar months from the one holding the winter solstice of year wy-1 up to the one holding the solstice of wy.
    Returns [(first day (date), month number, is leap)]."""
    if wy in _ky_cache: return _ky_cache[wy]
    def solstice(y): return [dt for dt, i, _ in sekki_year(y) if i == 23][0]
    w1, w2 = solstice(wy - 1), solstice(wy)
    # 朔 (new moon dates) from before w1 to after w2
    t = ephem.Date(datetime.datetime(w1.year, w1.month, w1.day) - datetime.timedelta(days=45)); saku = []
    while True:
        t = ephem.next_new_moon(t); dd = jst(t).date(); saku.append(dd); t = ephem.Date(t + 1)
        if dd > w2 + datetime.timedelta(days=35): break
    # 中気 (longitudes that are multiples of 30 degrees): odd indices in sekki_year (大寒 300, 雨水 330, 春分 0 …, 冬至 270)
    chuki = sorted(dt for y in (wy - 1, wy, wy + 1) for dt, i, _ in sekki_year(y) if i % 2 == 1)
    def month_of(day): return max(k for k in range(len(saku)) if saku[k] <= day)
    a, b = month_of(w1), month_of(w2); months = list(range(a, b + 1)); leap_at = None
    if b - a == 13:
        for k in months[1:]:
            if not any(saku[k] <= c < saku[k + 1] for c in chuki): leap_at = k; break
    out = []; num = 11
    for k in months:
        if k == a: out.append((saku[k], 11, False)); continue
        if k == leap_at: out.append((saku[k], num, True)); continue
        num = num % 12 + 1; out.append((saku[k], num, False))
    out.append((saku[b + 1], None, False))            # sentinel: the day after the last listed month ends
    _ky_cache[wy] = out; return out


def kyureki(d):
    """(month, day, is leap month) in the old lunisolar calendar, or None after 2032 (the rule becomes ambiguous in 2033)"""
    if d.year >= 2033: return None
    for wy in (d.year, d.year + 1):
        ms = _lunar_year(wy)
        for (s0, num, leap), (s1, _, _) in zip(ms, ms[1:]):
            if s0 <= d < s1: return num, (d - s0).days + 1, leap
    return None


def rokuyo(d):
    k = kyureki(d)
    return None if k is None else ROKUYO[(k[0] + k[1]) % 6]


def jugoya(year):
    """date of 十五夜 (15th day of the 8th lunar month)"""
    for wy in (year, year + 1):
        for s0, num, leap in _lunar_year(wy)[:-1]:
            if num == 8 and not leap and (s0 + datetime.timedelta(days=14)).year == year: return s0 + datetime.timedelta(days=14)


def special_dates(year):
    """dates that are computed rather than fixed: 節分, 八十八夜, 母の日, 父の日, 十五夜"""
    risshun = [dt for dt, i, _ in sekki_year(year) if i == 2][0]
    def nth_sunday(month, n):
        d = datetime.date(year, month, 1); d += datetime.timedelta(days=(6 - d.weekday()) % 7); return d + datetime.timedelta(days=7 * (n - 1))
    out = {"setsubun": risshun - datetime.timedelta(days=1), "hachijuhachiya": risshun + datetime.timedelta(days=87), "hahanohi": nth_sunday(5, 2), "chichinohi": nth_sunday(6, 3)}
    j = jugoya(year) if year < 2033 else None
    if j: out["jugoya"] = j
    return out


if __name__ == "__main__":
    for y in (2026, 2027):
        print(y, " ".join("%s%d/%d" % (SEKKI_NAMES[i], dt.month, dt.day) for dt, i, _ in sekki_year(y)))
        print("   special:", {k: v.isoformat() for k, v in special_dates(y).items()})
    for d in (datetime.date(2026, 2, 17), datetime.date(2026, 9, 25), datetime.date(2026, 12, 5), datetime.date(2027, 2, 6), datetime.date(2027, 2, 7), datetime.date(2027, 9, 15), datetime.date(2028, 1, 26), datetime.date(2028, 1, 27)):
        print(d, "旧暦", kyureki(d), rokuyo(d))
    print("phases", [(a.isoformat(), k, c.strftime("%H:%M")) for a, k, c in moon_phases(datetime.date(2026, 12, 1), datetime.date(2027, 1, 31))])
    print("tokyo day length 2026-12-05/06/22:", [round(day_length(datetime.date(2026, 12, dd))[0], 1) for dd in (5, 6, 22)], day_length(datetime.date(2026, 12, 22))[1:])
    # 冬至の時刻が日付の変わり目に近い年を探す (日付を間違えやすい所)
    risky = [(dt.isoformat(), SEKKI_NAMES[i], t.strftime("%H:%M")) for y in range(2026, 2033) for dt, i, t in sekki_year(y) if t.hour * 60 + t.minute < 20 or t.hour * 60 + t.minute > 1420]
    print("solar terms within 20 min of midnight JST, 2026-2032:", risky)
