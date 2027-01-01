# -*- coding: utf-8 -*-
"""Mirai Times daily edition - does this run have an edition to make?  python need.py [feed]  -> prints "yes" or "no"
Standard library only, so the workflow can skip installing fonts and Pillow on the many runs that have nothing to do.
Same rule as build_times.py: make the editions for today ... today+3 (UTC) that do not exist yet, and refresh each one
once more from 12:00 UTC on the day before."""
import sys, os, json, datetime, hashlib
out = sys.argv[1] if len(sys.argv) > 1 else "feed"; sp = os.path.join(out, "state.json")
state = json.load(open(sp)) if os.path.exists(sp) else {}; now = datetime.datetime.now(datetime.timezone.utc); need = False
for k in range(4):
    X = now.date() + datetime.timedelta(days=k); st = state.get(X.strftime("%Y%m%d")); last = k <= 0 or (k == 1 and now.hour >= 12)
    if not st or (last and not st.get("final")): need = True
# the supplement of the year: the one that runs, and the next one from 20 December on
yp = os.path.join(out, "year.json"); years = json.load(open(yp)) if os.path.exists(yp) else {}; mark = hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "yearly.py"), "rb").read()).hexdigest()[:12]
for y in [now.year] + ([now.year + 1] if (now.month, now.day) >= (12, 20) else []):
    if years.get(str(y)) != mark: need = True
print("yes" if need else "no")
