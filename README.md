# Mirai Times daily edition

The article picture that the C.MiraiItem **Mirai Times** newspaper gimmick (VRChat) shows on its front page. A new edition every day, drawn by GitHub Actions and served by GitHub Pages.

- `build_times.py` (+ `draw.py`, `astro.py`, `content.py`, `land.json`, `cities.json`) - draws the editions into `feed/`.
- `.github/workflows/times.yml` - scheduled hourly; `need.py` decides whether this run has anything to make, so most runs finish in seconds.
- Weather comes from the C.MiraiItem weather feed (`https://cmiravalue.github.io/cmiraitem/feed/weather.txt`).

## What a world reads

- `feed/index.txt` - which editions exist. **Format 1 must not change** (worlds that are already uploaded read it):

```
CMI-TIMES|1|<updated UTC>|<credit>
YYYYMMDD|slot|width|height
```

- `feed/p0.png` ... `feed/p6.png` - one edition each. `slot` = Julian day number of the edition date mod 7, so the seven addresses never change. A world looks up its own date in `index.txt` and loads that slot. When its date is not listed, it keeps the page it composes by itself.
- Each picture is 1108 x 1318: the top article block (928 x 890, at the top left) and the lower block (1108 x 420, from y = 898).
- **Do not rename this repository or move `feed/`** - the addresses are built into uploaded worlds.

## How editions are made

- For today ... today+3 (UTC) from the forecast, each refreshed once more from 12:00 UTC on the day before - so every time zone finds its date, and a skipped run or two does no harm. `feed/state.json` is the generator's own bookkeeping.
- Top article: a calendar day (yearly events, the 24 solar terms, new / full moon); otherwise it alternates between the world weather story (map and ranking) and a city of the day (30 cities, weekly chart).
- Lower block: word of the day (116 sayings), a puzzle with yesterday's answer (make 10 / number sequence / maze), calendar notes (day of the year, old calendar and rokuyo, next solar term, moon, length of day in Tokyo).
- Text is Japanese, set vertically: needs the Noto CJK fonts and Pillow with Raqm layout. Calendar and astronomy: PyEphem.

## Credits

Weather: MET Norway (CC BY 4.0), processed. Map outline: made with Natural Earth (public domain).
