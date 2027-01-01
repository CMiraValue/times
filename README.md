# Mirai Times daily edition

The article picture that the C.MiraiItem **Mirai Times** newspaper gimmick (VRChat) shows on its front page. A new edition every day, drawn by GitHub Actions and served by GitHub Pages.

- `build_times.py` (+ `draw.py`, `astro.py`, `content.py`, `land.json`, `cities.json`) - draws the editions into `feed/`.
- `back.py` + `sky.py` - the back-page block: today's horoscope ranking (the same stars as the front page's fortune box) and tonight's sky over Tokyo (Moon, star chart with constellation lines, planets, the week's Moon, meteor showers — computed with PyEphem). Texts are in `content.py`; when they or the drawing change (`back.VERSION`), the next run redraws the back blocks of every edition that is still listed.
- `yearly.py` - the yearly supplement: nine stars, twelve branches, twelve signs (Jupiter and Saturn), lucky days, unlucky ages, dates of the year. Everything is worked out from the year number and the calendar, so every new year makes itself. `python yearly.py check` compares 2027 with published lists.
- `.github/workflows/times.yml` - scheduled hourly; `need.py` decides whether this run has anything to make, so most runs finish in seconds.
- Weather comes from the C.MiraiItem weather feed (`https://cmiravalue.github.io/cmiraitem/feed/weather.txt`).

## What a world reads

- `feed/index.txt` - which editions exist. **Format 1 must not change** (worlds that are already uploaded read it):

```
CMI-TIMES|1|<updated UTC>|<credit>
YYYYMMDD|slot|width|height[|b]
```

  The 5th field was added on 2026-12-06; older readers ignore it. `b` = `feed/b<slot>.png` is the back-page block for this same date.

- `feed/p0.png` ... `feed/p6.png` - one edition each. `slot` = Julian day number of the edition date mod 7, so the seven addresses never change. A world looks up its own date in `index.txt` and loads that slot. When its date is not listed, it keeps the page it composes by itself.
- Each picture is 1108 x 1318: the top article block (928 x 890, at the top left) and the lower block (1108 x 420, from y = 898).
- `feed/b0.png` ... `feed/b6.png` - the back-page block (1520 x 1978, since 2026-12-06 test7; it was 1520 x 1254 before) of the same editions — the whole content of the newspaper's last page. It depends on the date only.
  - upper 708 px: 「きょうの星占い」 (twelve signs ranked by the front page's stars, a line and lucky items each). The world lays its own 「このワールドの催し」 table over this part when its owner wrote events.
  - 16 px of paper, then lower 1254 px: 「今夜の空」 (Tokyo, 8 pm: the Moon, a star chart with planets and constellation lines, the Moon for seven days and the next phases, where each planet is, notes, the season's sky, the next solar term).
- `feed/year.txt` and `feed/y0a.png`, `y0b.png`, `y1a.png`, `y1b.png` - 「今年の運勢」, the yearly supplement (front and back, 1520 x 2040), read by the DX edition. Even years use slot 0, odd years slot 1. **Format 1 must not change**:

```
CMI-YEAR|1|<updated UTC>|<credit>
year|slot|width|height|mark
```

  `mark` changes when the pages of that year are drawn again. The next year appears on 20 December (UTC).
- `feed/sample/news.txt` and `feed/sample/ad.png` - an example of the text and the advertisement (1520 x 248) a world owner keeps for the DX edition. Nothing reads them by default; the guide points to them.
- **Do not rename this repository or move `feed/`** - the addresses are built into uploaded worlds.

## How editions are made

- For today ... today+3 (UTC) from the forecast, each refreshed once more from 12:00 UTC on the day before - so every time zone finds its date, and a skipped run or two does no harm. `feed/state.json` is the generator's own bookkeeping.
- Top article: a calendar day (yearly events, the 24 solar terms, new / full moon); otherwise it alternates between the world weather story (map and ranking) and a city of the day (30 cities, weekly chart).
- Lower block: word of the day (116 sayings), a puzzle with yesterday's answer (make 10 / number sequence / maze), calendar notes (day of the year, old calendar and rokuyo, next solar term, moon, length of day in Tokyo).
- Text is Japanese, set vertically: needs the Noto CJK fonts and Pillow with Raqm layout. Calendar and astronomy: PyEphem.

## Credits

Weather: MET Norway (CC BY 4.0), processed. Map outline: made with Natural Earth (public domain).
