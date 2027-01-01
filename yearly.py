# -*- coding: utf-8 -*-
"""Mirai Times - 「今年の運勢」, a supplement of two pages for every year: y<year % 2>a.png (front) and y<year % 2>b.png (back), 1520 x 2040.
Nothing here is invented for one year. The nine stars, the twelve branches, the places of Jupiter and Saturn, lucky days and unlucky ages
come from the year number and the calendar, and the texts hang on those, so the next year makes itself.
  python yearly.py 2027          -> /tmp/year_2027a.png, /tmp/year_2027b.png
  python yearly.py check         -> the 2027 dates against lists published elsewhere"""
import datetime, hashlib, json, math, os, sys
import ephem
from PIL import Image
import astro, content
from draw import Page, serif, sans, PAPER, INK, GREY, LIGHT, RED
from back import wrap, kan

HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1624, 2180; OUT = (1520, 2040); DAY = datetime.timedelta(days=1); WEEK = "月火水木金土日"
STEM, BRANCH = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
STEM_KANA = ["きのえ", "きのと", "ひのえ", "ひのと", "つちのえ", "つちのと", "かのえ", "かのと", "みずのえ", "みずのと"]; BRANCH_KANA = ["ね", "うし", "とら", "う", "たつ", "み", "うま", "ひつじ", "さる", "とり", "いぬ", "い"]
STAR = [None, ("一白水星", "いっぱくすいせい"), ("二黒土星", "じこくどせい"), ("三碧木星", "さんぺきもくせい"), ("四緑木星", "しろくもくせい"), ("五黄土星", "ごおうどせい"), ("六白金星", "ろっぱくきんせい"), ("七赤金星", "しちせききんせい"), ("八白土星", "はっぱくどせい"), ("九紫火星", "きゅうしかせい")]
ELEMENT = [None, "水", "土", "木", "木", "土", "金", "金", "土", "火"]; FEEDS = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
# the stars walk through the nine places in this order, the one in the middle first
PLACES = ["中央", "北西", "西", "北東", "南", "北", "南西", "東", "南東"]; OPPOSITE = {"北": "南", "南": "北", "東": "西", "西": "東", "北西": "南東", "南東": "北西", "北東": "南西", "南西": "北東", "中央": "中央"}
BRANCH_AT = ["北", "北東", "北東", "東", "南東", "南東", "南", "南西", "南西", "西", "北西", "北西"]; BRANCH_DIR = ["北", "北北東", "東北東", "東", "東南東", "南南東", "南", "南南西", "西南西", "西", "西北西", "北北西"]
EHO = {0: "東北東", 5: "東北東", 1: "西南西", 6: "西南西", 2: "南南東", 7: "南南東", 4: "南南東", 9: "南南東", 3: "北北西", 8: "北北西"}

STEM_TEXT = ["甲は木の兄、かたい殻を破って伸びる芽", "乙は木の弟、しなやかに伸びていく草", "丙は火の兄、あかあかと照る太陽の火", "丁は火の弟、静かに長く燃えるともしび", "戊は土の兄、どっしりと動かない山の土", "己は土の弟、作物を育てる畑の土", "庚は金の兄、鍛えて形を変えていく鋼", "辛は金の弟、磨かれて光る宝石", "壬は水の兄、ゆたかに流れる大きな川", "癸は水の弟、大地をうるおす雨と露"]
BRANCH_TEXT = ["子は「ふえる」に通じ、種の中で新しい命が育ちはじめる姿", "丑は「ひも」に通じ、芽が種の中で力をためている姿", "寅は「うごく」に通じ、春が来て草木が芽を出す姿", "卯は「しげる」に通じ、草木が地をおおうように広がる姿", "辰は「ふるう」に通じ、草木の形が整って勢いづく姿", "巳は「やむ」に通じ、草木が育ちきって実をつけはじめる姿", "午は「さからう」に通じ、勢いが頂きをむかえて次へ移る姿", "未は「味」に通じ、実がなって味が深まっていく姿", "申は「のびる」に通じ、実が熟して固まっていく姿", "酉は「なる」に通じ、実が熟しきった姿", "戌は「きる」に通じ、実りを刈り取って一つにまとめる姿", "亥は「とじる」に通じ、命が種の中にしまわれる姿"]
HEAD = ["新しい芽が動く年", "力をたくわえる年", "芽が顔を出す年", "大きく広がる年", "かたちが整う年", "実をむすぶ年", "頂きに立つ年", "味が深まる年", "実が固まる年", "みのり熟す年", "実りを納める年", "次の種をまく年"]
CENTRE = [None, "水のように、人と人とのつながりが広がる年", "大地のように、地道な仕事が実を結ぶ年", "雷のように、新しい話題や音楽がにぎわう年", "風のように、便りと行き来がさかんになる年", "大きな力が働き、古いものが作りかえられる年", "天のように、筋を通す人が力を持つ年", "沢のように、楽しみごとや食の話題が多い年", "山のように、節目と受けつぎが大切になる年", "火のように、学問や芸術、隠れていたものに光があたる年"]
# what a year in that place is like: title, text, stars for work, money, people, health
PLACE_TEXT = {
    "北": ("力をためる年", "急がず、足もとを固める年です。新しく広げるより、体を休め、学び直しや貯えに時間を使うと、来年からの動きが楽になります。悩みは一人で抱えず、古い友だちに話してみて。", (2, 2, 3, 2)),
    "南西": ("種をまく年", "地道な努力が根をはる年です。目立つ結果はまだでも、毎日の積み重ねが後で効いてきます。頼まれごとを丁寧にこなすと、思わぬ人が味方に。家のことにも手をかけましょう。", (3, 3, 3, 3)),
    "東": ("動きだす年", "朝日がのぼるように、運が動きだす年です。温めてきたことは春のうちに始めましょう。勢いがある分、言葉が先に走りがち。約束と期日を守れば、良い評判が広がります。", (5, 3, 4, 4)),
    "南東": ("整って実る年", "これまでの努力が形になる年です。人の紹介や、遠くからの便りに幸運があります。引っ越し、縁談、契約など、大事な話をまとめるのに向く時。信用を何より大切に。", (5, 5, 5, 4)),
    "中央": ("要となる年", "運気のまん中に立つ年です。注目が集まり、相談ごとも増えます。手を広げすぎず、いまあるものを守り育てる姿勢が吉。大きな決断は急がず、信頼できる人の意見を聞いて。", (3, 3, 4, 2)),
    "北西": ("まかされる年", "責任ある役目が回ってくる年です。忙しさの中に、はっきりした手ごたえがあります。目上の人の助言が追い風に。働きすぎに気をつけて、休む日を先に決めておきましょう。", (5, 4, 4, 2)),
    "西": ("よろこびの年", "楽しい誘いと実りに恵まれる年です。食卓や趣味の席から、良い縁が広がります。収入も出費も増えやすいので、使い道を先に決めておくと安心。お礼は早めに言葉にして。", (3, 4, 5, 3)),
    "北東": ("曲がり角の年", "流れが切りかわる、節目の年です。続けること、やめることを見直すのに良い時。変化は一つずつ、準備をしてから。家族や身内との話し合いが、次の道をひらいてくれます。", (3, 3, 3, 3)),
    "南": ("光があたる年", "隠れていた努力に、光があたる年です。作ったものや得意なことが人の目にふれ、評価されます。あいまいなことも表に出やすいので、身のまわりを整え、正直に進みましょう。", (4, 3, 4, 3))}
GRADE = {"南東": 3, "北西": 3, "東": 2, "西": 2, "南": 2, "南西": 1, "北東": 1, "北": 0, "中央": 0}
RELATION = {"self": ("年男・年女", "自分のえとの年。主役になる機会が増えます。体の手入れを忘れずに。", 3), "six": ("いちばんの味方", "今年のえとと最も仲の良い間がら。紹介や助け舟に恵まれます。", 5), "three": ("力が集まる", "三つのえとが助け合う組み合わせ。仲間と組むと、大きく進みます。", 5), "other": ("仲間に恵まれる年", "気の合う人が集まる年。声をかけた分だけ、先の道がひらけます。", 5),
            "clash": ("動きの多い年", "予定が変わりやすい年。その分、新しい出会いの入り口が増えます。", 2), "harm": ("言葉を丁寧に", "行きちがいに気をつけたい年。ひと言多めの確認が身を守ります。", 2), "punish": ("整理整とん", "古い約束や持ち物を見直す年。身軽になると運も軽くなります。", 3)}
CALM = [("なだらかな年", "波の少ない年。続けてきたことを、もう一歩深めるのに向いています。", 3), ("腕をみがく年", "習いごとや練習が身につく年。道具を一つ新しくすると弾みがつきます。", 4), ("縁が広がる年", "知り合いの知り合いから、良い話が届く年。誘いには顔を出して。", 4), ("暮らしを整える年", "家と体のリズムを整えると吉。早起きが幸運の入り口になります。", 3), ("一歩ふみ出す年", "迷っていたことを試すのに良い年。小さく始めれば、失敗も経験に。", 4), ("たくわえる年", "使うより残す工夫が実を結ぶ年。秋からの動きが楽になります。", 3)]
JUPITER = [("十二年に一度の追い風。始めたことが大きく育ちます。", 5), ("手にしたものを育てる時。収入の道が一つ増えそう。", 4), ("便りと学びに恵まれる時。近くの旅が気分を変えます。", 4), ("家と家族が力の源に。住まいを整えると運も整います。", 3), ("好きなことに夢中になれる時。恋と創作に光がさします。", 5), ("毎日の習慣を見直す時。小さな改善が大きく効きます。", 3), ("良い相手に出会う時。組む人が道をひらいてくれます。", 4), ("受けつぐもの、任されるものが増える時。約束は書面で。", 3), ("遠くに縁がある時。旅、外国語、新しい学びが吉。", 5), ("仕事で名が上がる時。遠慮せずに手を挙げましょう。", 4), ("仲間が増える時。昔の夢が手の届く所まで来ます。", 4), ("静かに整える時。休むこと、手放すことが次の力に。", 2)]
SATURN = ["背負いすぎに注意", "大きな出費は慎重に", "言葉は短く正確に", "家の手入れは早めに", "遊びにも予算を", "働きすぎに注意", "約束ごとは急がない", "貸し借りは控えめに", "学びは基礎から", "責任は分け合って", "付き合いは量より質", "一人で悩まない"]
# eclipses worth a line, as seen from Japan
ECLIPSE = {2027: "8月2日 皆既日食（スペイン〜エジプト。日本では見えません）", 2028: "7月22日 皆既日食（オーストラリアなど。日本では見えません）", 2029: "1月1日 皆既月食（元日の未明、日本の空で）", 2030: "6月1日 金環日食（北海道で）"}


def star_of(year): return (10 - year % 9) % 9 + 1                                   # 2027 -> 9, 2026 -> 1
def place_of(star, middle): return PLACES[(star - middle) % 9]
def day_no(d): return (d.toordinal() + 1721425 + 49) % 60                            # 0 = 甲子


def era(y):
    return "令和%s年" % ("元" if y == 2019 else y - 2018) if y >= 2019 else "平成%s年" % ("元" if y == 1989 else y - 1988) if y >= 1989 else "昭和%d年" % (y - 1925)


def kan_era(y): return era(y)[:2] + (kan(int(era(y)[2:-1])) if era(y)[2:-1].isdigit() else "元") + "年"


def longitude(body, when):
    b = body(when); return math.degrees(ephem.Ecliptic(ephem.Equatorial(b.g_ra, b.g_dec, epoch=when)).lon) % 360


def signs_of(body, year):
    """[(first day, sign)] of a planet in one year, Japan time. A planet that steps back for a while shows up more than once"""
    out = []; d = datetime.date(year, 1, 1)
    while d.year == year:
        s = int(longitude(body, ephem.Date(datetime.datetime(d.year, d.month, d.day, 15))) // 30)      # the end of the day in Japan
        if not out or out[-1][1] != s: out.append((d, s))
        d += DAY
    return out


def relation(b, y):
    if b == y: return "self"
    if (b + y) % 12 == 1: return "six"
    if (b - y) % 4 == 0: return "three" if (b - y) % 12 == 4 else "other"
    if (b - y) % 12 == 6: return "clash"
    if (b + y) % 12 == 7: return "harm"
    for g in ((2, 5, 8), (1, 10, 7), (0, 3)):
        if b in g and y in g: return "punish"
    return None


SEED = {0: (1, 6), 1: (9, 2), 2: (0, 3), 3: (3, 4), 4: (5, 6), 5: (9, 6), 6: (0, 7), 7: (3, 8), 8: (9, 6), 9: (9, 10), 10: (11, 0), 11: (3, 0)}      # 一粒万倍日: branches of the day in every solar month, 立春 first


def days_of(year):
    """{date: [names]} of the lucky days of a year, by the rules in old almanacs"""
    terms = [(dt, i) for y in (year - 1, year) for dt, i, _ in astro.sekki_year(y)]; out = {}; d = datetime.date(year, 1, 1)
    while d.year == year:
        last = [i for dt, i in terms if dt <= d][-1]; month = ((last - 2) % 24) // 2; n = day_no(d); k = astro.kyureki(d); L = []
        if n == {0: 14, 1: 30, 2: 44, 3: 0}[month // 3]: L.append("天赦日")
        if n % 12 in SEED[month]: L.append("一粒万倍日")
        if n == 0: L.append("甲子の日")
        if n % 12 == 2: L.append("寅の日")
        if n % 12 == 5: L.append("己巳の日" if n == 5 else "巳の日")
        if k and astro.rokuyo(d) == "大安": L.append("大安")
        if k and k[1] in range((3, 2, 1, 4, 5, 6)[(k[0] - 1) % 6], 31, 8): L.append("不成就日")
        out[d] = L; d += DAY
    return out


def best(days, month, n=3):
    """the days of a month on which the most good things fall together"""
    worth = {"天赦日": 6, "一粒万倍日": 3, "大安": 2, "己巳の日": 2, "甲子の日": 2, "寅の日": 1, "巳の日": 1}
    rows = [(sum(worth.get(x, 0) for x in L) - (astro.rokuyo(d) == "仏滅"), d, L) for d, L in days.items() if d.month == month and "不成就日" not in L]
    rows = sorted(sorted(rows, key=lambda r: (-r[0], r[1]))[:n], key=lambda r: r[1]); return [(d, L) for s, d, L in rows if s > 2]


def facts(year):
    """everything that is computed, in one place"""
    s, b, c = (year - 4) % 10, (year - 4) % 12, star_of(year); five = place_of(5, c); broken = (b + 6) % 12
    bad = {five, OPPOSITE[five], BRANCH_AT[broken]} - {"中央"}; stars = []
    for k in range(1, 10):
        at = place_of(k, c); own = {at, OPPOSITE[at]} - {"中央"}; mine = ELEMENT[k]
        good = [place_of(q, c) for q in range(1, 10) if q != k and (ELEMENT[q] == mine or FEEDS[ELEMENT[q]] == mine or FEEDS[mine] == ELEMENT[q])]
        good = [p for p in ("北", "北東", "東", "南東", "南", "南西", "西", "北西") if p in good and p not in bad and p not in own]
        first = {0: 8, 1: 5, 2: 2}[b % 3]                                            # the star in the middle in February: 子卯午酉 8, 丑辰未戌 5, 寅巳申亥 2
        months = [GRADE[place_of(k, (first - m - 1) % 9 + 1)] for m in range(12)]
        stars.append(dict(star=k, at=at, good=good, months=months, born=[y for y in range(year - 80, year) if star_of(y) == k]))
    calm = 0; branches = []
    for k in range(12):
        r = relation(k, b)
        if r is None: title, text, mark = CALM[(calm + year) % len(CALM)]; calm += 1
        else: title, text, mark = RELATION[r]
        branches.append(dict(branch=k, title=title, text=text, mark=mark, relation=r, born=[y for y in range(year - 83, year) if (y - 4) % 12 == k][-6:]))
    ju, sa = signs_of(ephem.Jupiter, year), signs_of(ephem.Saturn, year); terms = {i: dt for dt, i, _ in astro.sekki_year(year)}
    doyo = [terms[14] - DAY * n for n in range(1, 21)]; doyo = [d for d in sorted(doyo) if astro.sun_lon(ephem.Date(datetime.datetime(d.year, d.month, d.day, 15))) >= 117 and day_no(d) % 12 == 1]
    return dict(year=year, stem=s, branch=b, star=c, eho=EHO[s], five=five, dark=OPPOSITE[five], broken=BRANCH_DIR[broken], broken_at=BRANCH_AT[broken], stars=stars, branches=branches, jupiter=ju, saturn=sa, terms=terms, doyo=doyo, special=astro.special_dates(year), days=days_of(year))


def md(d): return "%d月%d日" % (d.month, d.day)
def mdk(d): return kan(d.month) + "月" + kan(d.day) + "日"


def head(p, left, tag=None):
    x = 52
    if tag: p.text((x, 60), left, sans("Medium", 28)); w = sans("Medium", 28).getlength(left); f = sans("Bold", 27); p.bar(x + w + 14, 40, x + w + 46 + f.getlength(tag), 80, tag, f)
    else: p.text((x, 60), left, serif("SemiBold", 31))
    p.text((1572, 60), "未　来　新　聞", serif("SemiBold", 29), INK, "rm"); p.rule(52, 92, 1572, 92, 4); p.rule(52, 99, 1572, 99, 1)


def bar(p, y, title, note, h=56): p.box(52, y, 1572, y + h, 0, INK, None); p.text((72, y + h / 2), title, sans("Black", 33), PAPER); p.text((1552, y + h / 2), note, sans("Medium", 23), PAPER, "rm")
def marks(p, x, y, n, size, anchor="lm"): p.text((x, y), "★" * n + "☆" * (5 - n), sans("Medium", size), RED, anchor)


def board(p, F, x, y, c):
    """the chart of the year: nine places with their stars, south at the top as in the almanacs"""
    grid = [["南東", "南", "南西"], ["東", "中央", "西"], ["北東", "北", "北西"]]; p.box(x, y, x + 3 * c, y + 3 * c, 4)
    for k in (1, 2): p.rule(x + k * c, y, x + k * c, y + 3 * c, 2); p.rule(x, y + k * c, x + 3 * c, y + k * c, 2)
    for r, row in enumerate(grid):
        for q, at in enumerate(row):
            cx, cy = x + (q + .5) * c, y + (r + .5) * c; k = next(s["star"] for s in F["stars"] if s["at"] == at); mid = at == "中央"
            if mid: p.box(x + q * c + 2, y + r * c + 2, x + q * c + c - 2, y + r * c + c - 2, 0, INK, None)
            p.text((cx, cy - c * .28), at, sans("Medium", 24), PAPER if mid else GREY, "mm"); p.text((cx, cy + c * .04), STAR[k][0][:2], serif("Black", 52), PAPER if mid else INK, "mm")
            tag = "・".join(t for t, d in (("五黄殺", F["five"]), ("暗剣殺", F["dark"]), ("歳破", F["broken_at"])) if d == at and not mid)
            if tag: p.fit_text((cx, cy + c * .36), tag, "Sans", "Bold", 23, c - 16, RED, "mm")
            else: p.text((cx, cy + c * .36), STAR[k][0][2:], serif("Medium", 23), PAPER if mid else INK, "mm")


def front(F):
    p = Page(W, H); Y = F["year"]; zen = str(Y).translate(str.maketrans("0123456789", "０１２３４５６７８９")); head(p, "%s年（%s）　新春別刷り" % (zen, era(Y).replace("令和", "令和 ").replace("年", " 年")))
    mast = Image.open(os.path.join(HERE, "masthead.png")).convert("RGBA").crop((0, 0, 200, 492)); p.im.paste(mast, (1372, 112), mast); p.text((1472, 632), "発行　C. MiraiItem", serif("Medium", 20), INK, "mm"); p.text((1472, 662), "一年に一度の別刷り", serif("Medium", 20), INK, "mm"); p.rule(1372, 686, 1572, 686, 2)
    year_k = "".join("〇一二三四五六七八九"[int(ch)] for ch in str(Y)); p.box(52, 112, 1352, 184, 0, INK, None); p.text((702, 148), "%s　あなたの運勢" % ("令和" + kan(Y - 2018) + "年"), sans("Black", 42), PAPER, "mm")
    p.vhead(1284, 208, 900, HEAD[F["branch"]], "Sans", "Black", 112); eto = STEM[F["stem"]] + BRANCH[F["branch"]]; p.vhead(1168, 212, 880, "%sの年　中央に%s" % (eto, STAR[F["star"]][0]), "Serif", "Black", 55); p.vhead(1092, 212, 820, "恵方は%s" % F["eho"], "Serif", "SemiBold", 44, GREY)
    board(p, F, 52, 246, 186); p.text((52, 222), "ことしの年盤", sans("Bold", 27)); p.text((610, 224), "上が南", sans("Regular", 21), GREY, "rm")
    y = 832
    for a, b in (("恵方", "%s。その年の福の神がいる方角" % F["eho"]), ("五黄殺・暗剣殺・歳破", "大きな引っ越しは避けたい方角")): w = sans("Bold", 21).getlength(a); p.text((52, y), a, sans("Bold", 21), RED if a == "恵方" else INK); p.text((52 + w + 12, y), b, serif("Medium", 21)); y += 34
    ju, sa = F["jupiter"], F["saturn"]; sign = lambda k: content.SIGNS[k][0]; move = "木星が%sから%sへ移るのは%s" % (sign(ju[0][1]), sign(ju[-1][1]), mdk(ju[-1][0])) if len(ju) > 1 else "木星は一年を通して" + sign(ju[0][1])
    body = "　%s年のえとは%s（%s・%s）。%s。%s。二つが重なるこの年は、あわてず育ててきたものの値打ちが、だんだんと分かってくる年といわれます。" % (year_k, eto, STEM_KANA[F["stem"]], BRANCH_KANA[F["branch"]], STEM_TEXT[F["stem"]], BRANCH_TEXT[F["branch"]]) + "　九つの星の中央に座るのは%s。%sとされます。" % (STAR[F["star"]][0], CENTRE[F["star"]]) + "　空では、%s。節分は%s、立春は%sです。" % (move, mdk(F["special"]["setsubun"]), mdk(F["terms"][2])) + "　同じ%sの年は六十年に一度。この前は%sでした。" % (eto, kan_era(Y - 60))
    x0, x1, pitch = 636, 1050, 41; n = p.vflow(x0, x1, 212, 890, body, serif("Medium", 26), pitch)
    if n < len(body): print("  front: the article does not fit", n, len(body))
    bar(p, 922, "九星別　ことしの運勢", "一年の始まりは立春（%s）" % md(F["terms"][2])); p.text((52, 1002), "生まれた年から星を探してください。1月1日から立春の前の日までに生まれた方は、ひとつ前の年の星です。", serif("Medium", 22)); p.text((1572, 1002), "棒は月ごとの勢い", sans("Medium", 20), GREY, "rm")
    bw, bh, gap = 500, 346, 10
    for k, s in enumerate(F["stars"]):
        x, y = 52 + (k % 3) * (bw + gap), 1024 + (k // 3) * (bh + gap); title, text, rate = PLACE_TEXT[s["at"]]; p.box(x, y, x + bw, y + bh, 2); name, kana = STAR[s["star"]]; p.text((x + 14, y + 31), name, sans("Black", 38)); f = sans("Black", 38); p.text((x + 24 + f.getlength(name), y + 37), kana, sans("Regular", 17), GREY)
        f = sans("Bold", 23); w = f.getlength(title); p.bar(x + bw - w - 34, y + 12, x + bw - 12, y + 50, title, f); p.fit_text((x + 14, y + 72), "  ".join(str(v) for v in s["born"]), "Sans", "Medium", 20, bw - 28); p.rule(x + 12, y + 92, x + bw - 12, y + 92, 1, GREY)
        lines = wrap(text, serif("Medium", 21), 302)
        for i, t in enumerate(lines[:6]): p.text((x + 14, y + 114 + i * 29), t, serif("Medium", 21))
        if len(lines) > 6: print("  front:", name, "text has", len(lines), "lines")
        for i, (a, v) in enumerate(zip(("仕事", "お金", "対人", "健康"), rate)): p.text((x + 360, y + 114 + i * 28), a, sans("Medium", 19)); marks(p, x + bw - 10, y + 114 + i * 28, v, 17, "rm")
        p.text((x + 360, y + 232), "よい方角", sans("Medium", 19), GREY); p.fit_text((x + 360, y + 260), "・".join(s["good"]) or "なし", "Sans", "Bold", 22, bw - 370)
        cw = (bw - 28) / 12
        for m in range(12): mx = x + 14 + m * cw; v = s["months"][m]; top = y + 322 - 9 * (v + 1); p.box(mx + 5, top, mx + cw - 5, y + 322, 0, RED if v == 3 else INK if v else LIGHT, None); p.text((mx + cw / 2, y + 334), "%d" % ((m + 1) % 12 + 1), sans("Medium", 15), GREY, "mm")
    p.rule(52, 2106, 1572, 2106, 2); p.text((52, 2134), "この運勢は、昔から伝わる暦の決まりで組んだものです。楽しみのためにお読みください。", serif("Medium", 21)); p.text((1572, 2134), "未来新聞　©　C. MiraiItem", serif("Medium", 21), INK, "rm"); return p.im


def rear(F):
    p = Page(W, H); Y = F["year"]; eto = STEM[F["stem"]] + BRANCH[F["branch"]]; head(p, "（2）", "運勢とこよみ"); bar(p, 112, "十二支の運勢", "%d年は%s、%s年" % (Y, eto, BRANCH_KANA[F["branch"]]))
    bw, bh, gap = 245, 226, 10
    for k, b in enumerate(F["branches"]):
        x, y = 52 + (k % 6) * (bw + gap), 178 + (k // 6) * (bh + gap); own = b["relation"] == "self"; p.box(x, y, x + bw, y + bh, 4 if own else 2); p.text((x + 12, y + 30), BRANCH[k], serif("Black", 42)); p.text((x + 60, y + 36), BRANCH_KANA[k], sans("Medium", 19), GREY); marks(p, x + bw - 10, y + 32, b["mark"], 17, "rm")
        p.fit_text((x + 12, y + 70), "  ".join(str(v) for v in b["born"]), "Sans", "Medium", 18, bw - 24); f = sans("Bold", 20); p.bar(x + 12, y + 86, x + 32 + f.getlength(b["title"]), y + 116, b["title"], f); L = wrap(b["text"], serif("Medium", 20), bw - 24)
        for i, t in enumerate(L[:4]): p.text((x + 12, y + 134 + i * 25), t, serif("Medium", 20))
        if len(L) > 4: print("  back:", BRANCH[k], len(L), "lines")
    ju, sa = F["jupiter"], F["saturn"]; sign = lambda k: content.SIGNS[k][0]; turn = ju[-1][0] if len(ju) > 1 else None
    bar(p, 652, "十二星座の一年", ("木星 %s → %s（%s）" % (sign(ju[0][1]), sign(ju[-1][1]), md(turn)) if turn else "木星 " + sign(ju[0][1])) + "　土星 " + " → ".join(dict.fromkeys(sign(s) for _, s in sa))); cw = 755
    for k in range(12):
        x, y = 52 + (k // 6) * (cw + gap), 718 + (k % 6) * 88; name, dates = content.SIGNS[k]; p.text((x + 4, y + 22), name, sans("Black", 27)); p.text((x + 4, y + 49), dates, sans("Regular", 17), GREY); p.rule(x, y + 84, x + cw, y + 84, 1, LIGHT)
        rows = [("%s まで" % md(turn - DAY) if turn else "一年", ju[0][1]), ("%s から" % md(turn), ju[-1][1])] if turn else [("一年を通して", ju[0][1])]
        for i, (label, at) in enumerate(rows): text, v = JUPITER[(at - k) % 12]; p.text((x + 168, y + 24 + i * 34), "前半" if i == 0 and turn else "後半" if turn else "一年", sans("Bold", 18), GREY); marks(p, x + 212, y + 24 + i * 34, v, 17); p.fit_text((x + 306, y + 24 + i * 34), text, "Serif", "Medium", 20, cw - 306)
        p.text((x + 4, y + 70), SATURN[(sa[0][1] - k) % 12], sans("Medium", 16), RED)
    days = F["days"]; free = sorted(d for d, L in days.items() if "天赦日" in L); bar(p, 1258, "ことしの開運日", "天赦日は%d回　%s" % (len(free), "　".join("%d/%d" % (d.month, d.day) for d in free))); bh = 172
    for m in range(1, 13):
        x, y = 52 + ((m - 1) % 6) * (bw + gap), 1324 + ((m - 1) // 6) * (bh + gap); p.box(x, y, x + bw, y + bh, 2); p.text((x + 12, y + 28), "%d月" % m, sans("Black", 29)); seed = [d.day for d in days if d.month == m and "一粒万倍日" in days[d]]; p.text((x + bw - 10, y + 20), "一粒万倍日", sans("Medium", 14), GREY, "rm"); p.fit_text((x + bw - 10, y + 40), "・".join(map(str, seed)) + "日", "Sans", "Bold", 18, 158, INK, "rm"); p.rule(x + 10, y + 56, x + bw - 10, y + 56, 1, GREY)
        for i, (d, L) in enumerate(best(days, m)): short = [q.replace("の日", "").replace("万倍日", "万倍") for q in L]; p.text((x + 52, y + 78 + i * 33), "%d日" % d.day, sans("Bold", 20), INK, "rm"); p.text((x + 66, y + 79 + i * 33), WEEK[d.weekday()], sans("Medium", 17), RED if d.weekday() == 6 else GREY, "mm"); p.fit_text((x + 82, y + 79 + i * 33), "・".join(short), "Serif", "Medium", 19, bw - 90, RED if "天赦日" in L else INK)
    y = 1702; p.box(52, y, 800, y + 46, 0, INK, None); p.text((72, y + 23), "厄年の早見表", sans("Black", 28), PAPER); p.text((784, y + 23), "かぞえ年", sans("Medium", 20), PAPER, "rm"); cols = (196, 404, 612)
    for c_, t in zip(cols, ("前厄", "本厄", "後厄")): p.text((c_ + 84, y + 68), t, sans("Bold", 21), RED if t == "本厄" else INK, "mm")
    for i, (who, age) in enumerate((("男", 25), ("男", 42), ("男", 61), ("女", 19), ("女", 33), ("女", 37), ("女", 61))):
        yy = y + 104 + i * 40; p.rule(52, yy - 20, 800, yy - 20, 1, INK if i in (0, 3) else LIGHT); p.text((72, yy), "%s　%d歳" % (who, age), sans("Bold" if age in (42, 33) else "Medium", 22)); born = Y - age + 1
        for c_, v in zip(cols, (born + 1, born, born - 1)): p.text((c_ + 84, yy), "%s（%d）" % (era(v), v), sans("Bold" if v == born else "Regular", 20), INK, "mm")
    p.rule(52, y + 364, 800, y + 364, 1); S = F["special"]; T = F["terms"]; x = 824; p.box(x, y, 1572, y + 46, 0, INK, None); p.text((x + 20, y + 23), "ことしの暦", sans("Black", 28), PAPER)
    L = [("節分", md(S["setsubun"])), ("立春", md(T[2])), ("春分の日", md(T[5])), ("八十八夜", md(S["hachijuhachiya"])), ("夏至", md(T[11])), ("土用の丑", "・".join(md(d) for d in F["doyo"]))] + ([("十五夜", md(S["jugoya"]))] if "jugoya" in S else []) + [("秋分の日", md(T[17])), ("冬至", md(T[23]))]
    L.insert(6, ("立秋", md(T[14]))); half = (len(L) + 1) // 2
    for i, (a, b) in enumerate(L): xx, yy = x + 16 + (i // half) * 374, y + 76 + (i % half) * 44; p.text((xx, yy), a, sans("Bold", 22)); p.fit_text((xx + 118, yy), b, "Serif", "Medium", 22, 240)
    yy = y + 82 + half * 44; p.rule(x, yy - 24, 1572, yy - 24, 1, LIGHT); e = ECLIPSE.get(Y)
    notes = (["空の話題　" + e] if e else []) + ["天赦日…すべてを天がゆるすとされる、暦でいちばんの吉日", "一粒万倍日…小さな始まりが大きく実るとされる日"]
    for i, t in enumerate(notes): p.fit_text((x + 16, yy + i * 31), t, "Serif", "Medium", 20, 724)
    p.rule(52, 2106, 1572, 2106, 2); p.text((52, 2134), "日付は日本の暦で計算しています。厄年の数え方は、寺や神社によってちがいます。", serif("Medium", 21)); p.text((1572, 2134), "未来新聞　©　C. MiraiItem", serif("Medium", 21), INK, "rm"); return p.im


def pages(year): F = facts(year); return [im.resize(OUT, Image.LANCZOS) for im in (front(F), rear(F))]


def data_hash():
    """changes when a text or the drawing changes (need.py does the same)"""
    return hashlib.sha1(open(os.path.abspath(__file__), "rb").read()).hexdigest()[:12]


def wanted(now):
    """the year that runs, and the next one from 20 December on"""
    return [now.year] + ([now.year + 1] if (now.month, now.day) >= (12, 20) else [])


def update(out, now):
    """makes what is missing or out of date. Even and odd years have pictures of their own, so the old year stays until the last time zone has left it.
    year.txt - format 1, never to change: header, then one line for every year: year|slot|width|height|mark"""
    sp = os.path.join(out, "year.json"); state = json.load(open(sp)) if os.path.exists(sp) else {}; h = data_hash(); made = []
    for y in wanted(now):
        if state.get(str(y)) != h: made.append((y, [im.quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for im in pages(y)]))
    for y, ims in made:
        for im, k in zip(ims, "ab"): path = os.path.join(out, "y%d%s.png" % (y % 2, k)); im.save(path + ".tmp", format="PNG", optimize=True); os.replace(path + ".tmp", path); print("year", y, "-> y%d%s.png (%d KB)" % (y % 2, k, os.path.getsize(path) // 1024))
        for k in [k for k in state if int(k) % 2 == y % 2]: del state[k]
        state[str(y)] = h
    if not made: return
    json.dump(state, open(sp, "w"), indent=1, sort_keys=True); lines = ["CMI-YEAR|1|%s|Mirai Times yearly supplement" % now.strftime("%Y-%m-%dT%H:%MZ")] + ["%s|%d|%d|%d|%s" % (k, int(k) % 2, *OUT, v) for k, v in sorted(state.items())]
    open(os.path.join(out, "year.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def check():
    """2027 against lists that others have published (2026-11)"""
    F = facts(2027); D = F["days"]; md_ = lambda n: ["%d/%d" % (d.month, d.day) for d, L in D.items() if n in L]; ok = True
    want = {"天赦日": "2/28 4/29 5/15 7/14 9/26 12/11", "一粒万倍日": "1/9 1/12 1/21 1/24 2/2 2/8 2/15 2/20 2/27 3/4 3/7 3/12 3/19 3/24 3/31 4/6 4/15 4/18 4/27 4/30 5/12 5/13 5/24 5/25 6/5 6/7 6/8 6/19 6/20 7/1 7/2 7/14 7/17 7/26 7/29 8/7 8/8 8/13 8/20 8/25 9/1 9/6 9/9 9/14 9/21 9/26 10/3 10/9 10/18 10/21 10/30 11/2 11/14 11/15 11/26 11/27 12/10 12/11 12/22 12/23"}
    for k, v in want.items(): got = md_(k); good = got == v.split(); ok &= good; print("ok " if good else "NG ", k, len(got), "" if good else got)
    some = [("大安", "2/6 2/11 2/17 2/23 3/1 3/7 3/11 3/17 3/23 3/29"), ("寅の日", "2/4 2/16 2/28 3/12 3/24"), ("己巳の日", "2/19"), ("甲子の日", "2/14")]
    for k, v in some: got = [x for x in md_(k) if x[:2] in ("2/", "3/")]; good = got == v.split(); ok &= good; print("ok " if good else "NG ", k, "" if good else got)
    bad = [x for x in md_("不成就日") if x in ("1/21", "4/15", "5/25", "7/17", "8/20", "9/26", "12/10")]; print("ok " if len(bad) == 7 else "NG ", "不成就日", bad); ok &= len(bad) == 7
    at = {s["star"]: s["at"] for s in F["stars"]}; good = [at[k] for k in range(1, 10)] == ["北西", "西", "北東", "南", "北", "南西", "東", "南東", "中央"]; print("ok " if good else "NG ", "年盤", at); ok &= good
    print("恵方", F["eho"], "| 五黄殺", F["five"], "| 暗剣殺", F["dark"], "| 歳破", F["broken"], F["broken_at"], "| 九紫", F["stars"][8]["good"], "| 五黄", F["stars"][4]["good"]); print("木星", F["jupiter"], "土星", F["saturn"]); print("土用の丑", F["doyo"], F["special"]); return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]: sys.exit(0 if check() else 1)
    for y in map(int, sys.argv[1:]):
        for im, k in zip(pages(y), "ab"): im.save("/tmp/year_%d%s.png" % (y, k))
