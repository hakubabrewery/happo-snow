"""Builds resort-maps.json: a small outline map of each Hakuba Valley resort (CEO, 2026-12-28).

The morning page (fetch_resort_reports.py) draws these maps and colours each lift by its status.
The lines come from OpenStreetMap (open data, (c) OpenStreetMap contributors, ODbL): lift lines and
downhill ski runs inside each resort's outline. The Hakuba Valley site's own lift maps are not used:
that site refuses to serve its map pictures to another site.

Run once, and again only when a resort builds or removes a lift:

    python build_resort_maps.py <folder to write resort-maps.json into>            downloads the map data
    python build_resort_maps.py <folder> --from <saved download .json>            uses a saved download

Each map is turned so that uphill is up the screen, as on a piste map, and carries a north arrow.

LIFTS below ties each lift name in the resorts' reports (Japanese, as the Hakuba Valley site writes
it) to its line or lines on the map, by OpenStreetMap way number. A lift left out has no line on the
map (a beginners' carpet, for example) and is listed under the map as not drawn. The table was made
by reading the two name lists side by side on 2026-12-28.

RUNS ties each ski run name in a resort's own run list (Japanese, as the resort's website writes it)
to the run lines that carry a name on the map, so the page can shade the runs the resort says are
open. Only names that plainly match are tied. A run left out of RUNS, or a line with no name on the
map, is never shaded: the page lists such runs in words instead. Made by reading the name lists side
by side on 2026-12-28.

RUN_LINES does the same job for Goryu and Hakuba 47, where OpenStreetMap names no runs at all. There
the lines were matched by eye (CEO, 2026-12-29: "Yes match Goryu and 47 by eye") against the piste map
Goryu publishes for both resorts (hakubagoryu.jp/ski/gelande/course-map/), using where each line starts
and ends among the lifts, its height, its length and its grade. An entry is a whole line, by its
OpenStreetMap way number, or a stretch of one: (way, from, to), counted in the way's points from its
top, where a half means half way to the next point. A stretch goes on the map of the resort whose
list names it, whichever resort's outline it lies in. Where the piste map does not show where one
listed stretch ends and the next begins (Hakuba 47's upper, middle and lower stretches), the line
between the two likely places is tied to both names, so it is shaded open only when both are open.
Hakuba 47's own website refuses to be read by a program, so its own course guide was not seen.

Link runs at Tsugaike and Happo (CEO, 2026-12-31: "map shows runs being open with no way to reach
them"; asked whether to "match the missing link runs by eye at Tsugaike and Happo, as we did for Goryu
and Hakuba 47", the CEO answered "yes"). The map data leaves some stretches without a name, or under a
name the resort does not use, so an open run could sit on the map with nothing open leading to it.
  Tsugaike: the map data cuts Han-no-ki Slope in two and calls the upper half "Han-no-ki Green Slope".
    It starts at the gondola's top station, runs down beside the Han-no-ki high-speed pair and ends
    31 m from the top of the lower half. The resort's own page gives Han-no-ki Slope as one 3,000 m
    run and its piste map draws it from the top. Both halves are now tied to it (RUNS).
  Happo: four lines are tied in RUN_LINES by where they lie inside the run outlines of the resort's own
    open-and-closed map (gelandemap.com/api/public/maps/happo-one/library, the same data the page reads
    the run list from; each run there is an outline in map coordinates). A stretch goes to the run whose
    outline it lies in. Read on 2026-12-31.
TIE_NOTES is the sentence the page prints under such a map.
"""
import json
import math
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

QUERY = ('[out:json][timeout:90];(way["aerialway"](36.55,137.75,36.90,137.95);'
         'way["piste:type"="downhill"](36.55,137.75,36.90,137.95);'
         'way["landuse"="winter_sports"](36.55,137.75,36.90,137.95););out tags geom;')

AREA = {  # the resort outline's name on the map -> the resort's key on the Hakuba Valley site
    "爺ガ岳スキー場": "jiigatake", "白馬乗鞍スキー場": "norikura", "白馬五竜": "goryu", "白馬47": "hakuba47",
    "白馬八方尾根": "happo", "白馬コルチナ": "cortina", "栂池高原": "tsugaike", "白馬白馬岩岳": "iwatake",
    "白馬さのさか": "sanosaka", "鹿島槍スキー場": "kashimayari",
}

LIFTS = {
    "happo": {
        "八方尾根ゴンドラリフト「アダム」": [31895856], "パノラマペア": [309906544],
        "国際第3ペア": [309906543, 1443133797], "アルペンクワッド": [31895857], "黒菱第2クワッド": [237507766],
        "黒菱第3ペア": [237507767], "スカイライン第2ペア": [309906553], "八方リーゼンクワッド": [309906542],
        "グラートクワッド": [697290292], "兎平ペア": [237507764], "国際第1ペア": [309906548],
        "名木山第3トリプル": [31895855, 1443131198], "名木山第2ペア": [309906541], "白樺第1ペア": [309906545],
        "白樺第2ペア": [309906546], "咲花北尾根クワッド": [309906551], "北尾根第3ペア": [309906552],
        "咲花第3トリプル": [309906550], "咲花第2ペア": [309906549],
    },
    "hakuba47": {
        "ゴンドラLine-8": [309911066], "ペアリフトLine-A.B": [309911067], "クワットリフトLine-C": [309911068],
        "ペアリフトLine-D": [383933117], "高速ペアリフトLine-E": [309911069],
    },
    "goryu": {
        # The early-morning and night rows of the Toomi lifts are the same lines as the daytime rows, so all of
        # a lift's rows are tied to its line and the page draws the line in the state of whichever is running.
        # (Until 1 January 2027 only the daytime row was tied; that evening the card said "1 running", the night
        # row, with no running lift on the map. CEO: "Why does it say that one lift is running and the map
        # shows none?")
        "とおみスカイフォーリフト（早朝営業時）": [309911074], "とおみスカイフォーリフト（ナイター営業時）": [309911074],
        "とおみ第2ペアリフト（ナイター営業時）": [309911073],
        "五竜テレキャビン": [309911071], "アルプス第1ペアリフト": [309911070], "アルプス第3ペアリフト": [309911081],
        "アルプス第2・第4ペアリフト": [309911080, 309911079], "とおみスカイフォーリフト": [309911074],
        "とおみ第1ペアリフト": [309911072], "とおみ第2ペアリフト": [309911073], "ミルキーフォーリフト": [309911076],
        "いいもり第1高速ペアリフト": [309911078], "いいもり第6ペアリフト": [309911077],
        "LAND ROVER コスモフォーリフト": [309911075],
    },
    "iwatake": {
        "ゴンドラリフト": [309728747], "５線サウス": [309728748], "３線ノース": [309728752], "４線イースト": [309728756],
        "ビュー2": [309728754], "沢": [309728751], "かも １": [309728746], "らいペア": [309728745],
        "中央高速": [309728757],
    },
    "sanosaka": {
        "第2クワッドリフト": [454565261], "第3クワッドリフト": [454565260], "第5ペアリフト": [454565259],
        "第6ペアリフト": [454565262],
    },
    "tsugaike": {
        # The gondola is one line on the map for both of its sections; it takes the busier section's status.
        # "T3" is matched to the map's Han-no-ki No.3 Quad by elimination: the only lift left on each list.
        "栂池ロープウェイ": [375409888], "ゴンドラリフト２区": [309732711], "ゴンドラリフト１区": [309732711],
        "つが第2ペアリフト": [309732712], "つが第1ペアリフト": [546862557], "ハンの木高速ペアリフト": [309732713],
        "T3": [206496285], "ハンの木第1クワッドリフト": [309732714], "白樺クワッドリフト": [309732715],
        "丸山第1クワッドリフト": [206506544], "からまつ高速ペアリフト": [309732719],
        "チャンピオンクワッドリフト": [309732716], "栂池第1ペアリフト": [309732717],
        "栂池中央トリプルチェアリフト": [309732718], "鐘の鳴る丘スカイライナーⅡ": [206628176],
        "鐘の鳴る丘スカイライナーⅢ": [206628177], "鐘の鳴る丘ロマンスリフト": [206628848],
    },
    "norikura": {
        "アルプス第1ペアリフト": [454962195], "アルプス第3高速ペアリフト": [454962197], "アルプス第4ペアリフト": [454962198],
        "アルプス第5高速ペアリフト": [454962199], "アルプス第6高速ペアリフト": [454962207],
        "アルプス第8ペアリフト": [454962210], "アルプス第9ペアリフト": [454962212], "アルプス第10ペアリフト": [454962208],
        "アルプス第11ペアリフト（山岳観光リフト）": [1162746902],
    },
    "cortina": {
        "コルチナ第1ペアリフト": [331661403], "コルチナ第2クワッドリフト": [454962231],
        "コルチナ第3クワッドリフト": [454962229], "コルチナ第4ペアリフト": [454962230],
        "コルチナ第5ペアリフト": [454962228], "コルチナ第6ペアリフト": [454962227],
    },
    "kashimayari": {
        "第1クワッドリフト": [454518767], "第2ペアリフト": [454518770], "第5ペアリフト": [454518769],
        "第6クワッドリフト": [454518771], "第7ペアリフト": [454518765],
    },
    "jiigatake": {
        "第1ペアリフト": [324162816], "第2ペアリフト": [324162819], "第3ペアリフト": [324162818],
        "第4ペアリフト": [324162817], "スノーエスカレーター": [1437033019],
    },
}

# the resort's name for a run -> the names on the map of the lines that are that run
RUNS = {
    "happo": {
        "リーゼングラートコース": ["リーゼングラートコース"], "黒菱ゲレンデ": ["黒菱ゲレンデ"],
        # the map has one line for Urakuro; the resort reports its upper and lower halves
        "裏黒コース 上部": ["裏黒"], "裏黒コース 下部": ["裏黒"],
        "兎平ゲレンデ": ["兎平ゲレンデ"], "スカイラインコース": ["スカイラインコース"], "おむすびコース": ["おむすび"],
        "HAPPO PARKS": ["HAPPO PARKS"],
        # the map splits Sakka into north and south; the resort reports it as one
        "咲花ゲレンデ": ["咲花ゲレンデ北", "咲花ゲレンデ南"],
        "パノラマコース": ["パノラマコース"], "パノラマ林道": ["パノラマ林道"], "咲花ウェーブ": ["咲花ウェーブ"],
        "国際 下部": ["国際下部"], "セントラルコース": ["セントラルコース"], "白樺ゲレンデ北": ["白樺ゲレンデ北"],
        "白樺ゲレンデ南": ["白樺ゲレンデ南"], "リーゼンスラロームコース": ["リーゼンスラロームコース"],
        "ウスバ迂回路": ["ウスバ迂回路"], "ウスバ下部": ["ウスバ下部"],
        # the map has two lines both named Nakiyama; the resort reports its wall and its front
        "名木山ゲレンデ壁": ["名木山ゲレンデ"], "名木山正面": ["名木山ゲレンデ"],
        "パブリックコース上部": ["パブリックコース"], "パブリックコース": ["パブリックコース"],
    },
    "iwatake": {
        "ノースゲレンデ": ["ノース"], "イーストゲレンデ": ["イースト"], "ホワイトリボンコース": ["ホワイトリボン"],
        # the resort's own page for "Iwatake Back Bowl" is filed as /course/view-d
        "Iwatake Back Bowl": ["ViewD"],
    },
    "sanosaka": {
        "パラダイスダウンヒル": ["パラダイスダウンヒル"], "パラダイス": ["パラダイス"], "レイクダウン": ["レイクダウン"],
        "レイクビュー": ["レイクビュー"], "ニューパラダイス": ["ニューパラダイス"], "カルメン": ["カルメン"],
    },
    "tsugaike": {  # the resort's list numbers its slopes; the number is dropped before matching
        "馬の背コース": ["Uma-no-se Course"], "チャンピオンゲレンデ": ["Champion Slope"],
        "栂の森ゲレンデ": ["Tsuga-no-mori Slope"],
        # the map data cuts this run in two; its upper half, from the gondola's top, is "Han-no-ki Green Slope"
        "ハンの木ゲレンデ": ["Han-no-ki Slope", "Han-no-ki Green Slope"],
        "白樺ゲレンデ": ["Shirakaba Slope"], "鐘の鳴る丘ゲレンデ": ["Kane-no-naru-oka Slope", "鐘の鳴る丘ゲレンデ"],
        "からまつゲレンデ": ["Karamatsu Slope"], "親の原ゲレンデ": ["Oya-no-hara Slope"],
    },
    "norikura": {
        "はくのりファミリーコース": ["はくのりファミリーコース"], "カモシカコース": ["カモシカコース"],
        "ハイウェイコース": ["ハイウエイコース"], "スネークコース": ["スネークコース"],
        "エキスパートコース": ["エキスパートコース"], "若栗中央ゲレンデ": ["若栗中央ゲレンデ"],
        "ラビットコース": ["ラビットコース"], "若栗林間コース": ["若栗林間コース"], "里見中央ゲレンデ": ["里見中央ゲレンデ"],
        "里見尾根コース": ["里見尾根コース"], "スカイビューコース": ["スカイビューゲレンデ"],
    },
    "kashimayari": {
        "コース1：遠見グランドビューA": ["遠見グランドビューA"],
        "コース1：遠見グランドビューB・C": ["遠見グランドビューB", "遠見グランドビューC"],
        "コース2：黒沢ゲレンデ": ["黒沢ゲレンデ"], "鹿島槍林道コース": ["鹿島槍林道コース"], "コース5-A": ["コース5-A"],
        "コース5-B": ["コース5-B"], "コース5-C": ["コース5-C"], "一本ブナダウンヒルコース": ["一本ブナダウンヒルコース"],
        "コース7：丸山ゲレンデ": ["丸山ゲレンデコース"], "丸山バイパス A": ["丸山バイパスAコース"],
    },
    "jiigatake": {
        "エコーゲレンデ": ["エコーゲレンデ"], "かもしかコース": ["かもしかコース"],
        "林間（スノードッグラン）コース": ["林間(ドッグラン)コース"], "雷鳥コース": ["雷鳥コース"],
        "ラビットコース": ["ラビットコース"],
    },
}

# Goryu and Hakuba 47: the resort's name for a run -> its lines, matched by eye (see the note at the top)
RUN_LINES = {
    "goryu": {
        # one long line on the map runs from the top of the Alps No.1 pair along the ridge into Hakuba 47;
        # its first stretch, and the short line down to the foot of that lift, are Panorama
        "パノラマコース": [(454570742, 0, 9), 454570734],
        # one line runs from the top of the Alps No.3 pair to the top of the Toomi No.2 pair: Grand Prix to
        # the foot of the Alps lifts, Champion Dynamic to where Champion Expert turns off, then Woody
        "グランプリコース": [(454570745, 0, 8.5)],
        "チャンピオンダイナミックコース": [(454570745, 8.5, 12)],
        "ウッディーコース": [(454570745, 12, 31)],
        "スーパーコース": [454570739],            # from beside the gondola's top station to the foot of the Alps lifts
        "テクニカルコース": [454570738],          # the line above Super that crosses under the Alps No.3 pair
        "チャンピオンエキスパートコース": [454570736],
        "とおみゲレンデ": [454570764],            # from the top of the Toomi Sky Four to the base
        "とおみゲレンデ（上部）": [454570762],    # from the top of the Toomi No.2 pair down to the main slope
        "パウダースノーコース": [454570757],      # beside the Iimori No.6 pair, on its north side
        "サニーウェイコース": [454570750],        # from the top of the Cosmo Four across to the Iimori No.6 pair
        "ソフトクリームコース": [454570752],      # beside the Milky Four
        "メリーランドコース": [454570754],        # beside the Iimori No.1 high-speed pair
        "DISCOVERY": [1453341584],                # south of the Cosmo Four
        "DEFENDER": [454570747],                  # north of the Cosmo Four, next to it
        "DISCOVERY SPORT": [454570749],           # the outer line north of the Cosmo Four
        "スノーダイビングコース": [454570748],
        "アドベンチャーコース": [454570746],      # from the top of Hakuba 47's Line C down to the top of the Cosmo Four
    },
    "hakuba47": {
        # the same long line as Goryu's Panorama: beside Line E, then the traverse to the gondola's top,
        # then down past the top of the Line A.B pairs to the top of Line D
        "R-1上部（ルート1上部）": [(454570742, 9, 18), 1453341585],
        "R-8上部（ルート8上部）": [(454570742, 9, 18), 1453341585, (454570742, 18, 60)],
        "R-8下部（ルート8下部）": [(454570742, 18, 65)],
        "R-7上部（ルート7上部）": [(454570742, 60, 71), (154250577, 0, 15)],
        "R-7下部（ルート7下部）": [154250577, 384123113],
        # one line from the top of Line C to the base; the middle stretch ends somewhere between its 10th
        # and 19th points (the two places the beginners' Route 7 comes alongside)
        "R-1中部（ルート1中部）": [(454570729, 0, 19)],
        "R-1下部（ルート1下部）": [(454570729, 10, 41)],
        "R-2（ルート2）": [454570723],            # advanced: ends at the top of the Line A.B pairs
        "R-3（ルート3）": [454570722],            # expert: ends at the gondola's top
        "R-5（ルート5）": [454570740],            # beside the Line A.B pairs
        "R-6（ルート6）": [454570741],            # from above the top of Line D across to the foot of Line C
    },
    # Happo: lines the map data leaves unnamed, or names "Olympic course", by the resort's own run outlines
    "happo": {
        # an unnamed line from the foot of the Kokusai No.3 pair across the foot of Panorama to the top of
        # Central: inside Panorama's outline to point 4.5, then 30 m of Kokusai steep, then Central
        "パノラマコース": [(1560753378, 0, 4.5)],
        "セントラルコース": [(1560753378, 5.05, 6)],
        # "Olympic course I" on the map lies wholly inside the outline of Kokusai steep
        "国際急斜面": [(1560753378, 4.5, 5.05), 454576777],
        # "Olympic course II" on the map lies inside the outline of Tatekko (98%)
        "たてっこ": [454576778],
        # an unnamed line from the foot of Sakka Wave across to Shirakaba: its first stretch is inside Sakka
        # Wave's outline, its last inside Shirakaba north's. Between them it is the Kokusai traverse: both
        # ends of that stretch are inside the traverse's outline, and where it crosses the foot of Kokusai
        # steep (points 9.5 to 11.3) it is still the traverse, so it follows the traverse's state alone.
        "咲花ウェーブ": [(454576781, 0, 2.5)],
        "国際トラバース": [(454576781, 2.5, 12.9)],
        "白樺ゲレンデ北": [(454576781, 13.35, 14)],
    },
}

BY_EYE = {"goryu", "hakuba47"}  # every run line of these was matched by eye; the page says so under the map

# the sentence the page prints under a map where only some lines were tied by hand
TIE_NOTES = {
    "tsugaike": "The map data cuts Han-no-ki Slope in two and names its upper half differently; both halves "
                "are shown as the one run the resort lists.",
    "happo": "Four lines the map data does not name as the resort does (the links to Central, Tatekko, Kokusai "
             "steep and the Kokusai traverse) were matched by where they lie in the resort's own run map.",
}

W, MAX_H, PAD = 360, 400, 16  # the drawing box, in units that are about one pixel on a phone


def norm(name):
    """A run name with full-width forms folded and spaces dropped; the page program matches on the same."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", name or ""))


def inside(pt, poly):
    x, y = pt
    c = False
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def simplify(pts, tol):
    """Douglas-Peucker: drop points that sit within tol of the line through their neighbours."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    length = math.hypot(x2 - x1, y2 - y1) or 1e-9
    far, where = 0.0, 0
    for i in range(1, len(pts) - 1):
        d = abs((x2 - x1) * (y1 - pts[i][1]) - (x1 - pts[i][0]) * (y2 - y1)) / length
        if d > far:
            far, where = d, i
    if far <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:where + 1], tol)[:-1] + simplify(pts[where:], tol)


def path(pts):
    out, last = [], None
    for x, y in pts:
        p = (round(x), round(y))
        if p != last:
            out.append("%s%d %d" % ("M" if last is None else "L", p[0], p[1]))
            last = p
    return "".join(out)


def stretch(geometry, a, b):
    """The points of a line from position a to position b; a half is half way to the next point."""
    def at(t):
        i = min(int(t), len(geometry) - 2)
        f = t - i
        p, q = geometry[i], geometry[i + 1]
        return {"lon": p["lon"] + (q["lon"] - p["lon"]) * f, "lat": p["lat"] + (q["lat"] - p["lat"]) * f}
    inner = [geometry[i] for i in range(int(math.floor(a)) + 1, int(math.ceil(b)))]
    return [at(a)] + inner + [at(b)]


def run_lines(ways, runs_all):
    """Every run line, cut where RUN_LINES cuts it. Returns the lines, each with the way it came from, its
    points and, by resort, the normalised run names it was tied to by eye; and a list of problems."""
    claims, problems = {}, []  # way -> [(resort, run name, from, to)]
    for key, table in RUN_LINES.items():
        for report, parts in table.items():
            for part in parts:
                way, a, b = part if isinstance(part, tuple) else (part, 0, None)
                if way not in ways:
                    problems.append("%s: way %d (%s) is no longer on the map" % (key, way, report))
                    continue
                last = len(ways[way]["geometry"]) - 1
                b = last if b is None else b
                if not 0 <= a < b <= last:
                    problems.append("%s: way %d has points 0 to %d, not %s to %s (%s)" % (key, way, last, a, b, report))
                    continue
                claims.setdefault(way, []).append((key, norm(report), a, b))
    lines = []
    for e in runs_all:
        got = claims.get(e["id"])
        if not got:
            lines.append({"way": e, "geometry": e["geometry"], "tied": {}})
            continue
        cuts = sorted({0, len(e["geometry"]) - 1} | {c[2] for c in got} | {c[3] for c in got})
        for a, b in zip(cuts, cuts[1:]):
            tied = {}
            for key, name, x, y in got:
                if x <= a and b <= y:
                    tied.setdefault(key, []).append(name)
            lines.append({"way": e, "geometry": stretch(e["geometry"], a, b), "tied": tied})
    return lines, problems


def build(osm):
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    outlines = {AREA[e["tags"]["name"]]: [(p["lon"], p["lat"]) for p in e["geometry"]]
                for e in ways.values() if e.get("tags", {}).get("landuse") == "winter_sports"
                and e["tags"].get("name") in AREA}
    runs_all = [e for e in ways.values() if e.get("tags", {}).get("piste:type") == "downhill"
                and e["tags"].get("area") != "yes"]
    maps = {}
    all_lines, problems = run_lines(ways, runs_all)
    for key, table in LIFTS.items():
        if key not in outlines:
            problems.append("%s: no resort outline on the map" % key)
            continue
        by_way = {}
        for name, ids in table.items():
            for i in ids:
                if i not in ways:
                    problems.append("%s: way %d (%s) is no longer on the map" % (key, i, name))
                    continue
                by_way.setdefault(i, []).append(name)
        lifts = [(ways[i], names) for i, names in by_way.items()]
        # a line tied by eye goes to the resort whose list names it; any other, to the outline it lies in
        runs = [ln for ln in all_lines
                if key in ln["tied"] or (not ln["tied"] and inside(
                    (ln["way"]["geometry"][len(ln["way"]["geometry"]) // 2]["lon"],
                     ln["way"]["geometry"][len(ln["way"]["geometry"]) // 2]["lat"]), outlines[key]))]
        pts = [(p["lon"], p["lat"]) for e, _ in lifts for p in e["geometry"]]
        lon0 = sum(p[0] for p in pts) / len(pts)
        lat0 = sum(p[1] for p in pts) / len(pts)

        def metres(p):
            return ((p["lon"] - lon0) * math.cos(math.radians(lat0)) * 111320.0, (p["lat"] - lat0) * 110540.0)

        # Lift lines are drawn on the map from the bottom station to the top: their sum points uphill.
        ux = sum(metres(e["geometry"][-1])[0] - metres(e["geometry"][0])[0] for e, _ in lifts)
        uy = sum(metres(e["geometry"][-1])[1] - metres(e["geometry"][0])[1] for e, _ in lifts)
        a = math.pi / 2 - math.atan2(uy, ux)

        def turned(p):
            x, y = metres(p)
            return (x * math.cos(a) - y * math.sin(a), -(x * math.sin(a) + y * math.cos(a)))

        # which of the resort's run names each run line answers to (none: the line is never shaded)
        table = RUNS.get(key, {})
        on_map = {ln["way"]["tags"].get("name") for ln in runs}
        for report, osm_names in table.items():
            for n in osm_names:
                if n not in on_map:
                    problems.append("%s: no run line named %s (for %s) is on the map any more" % (key, n, report))
        tied = [sorted({norm(report) for report, osm_names in table.items()
                        if ln["way"]["tags"].get("name") in osm_names} | set(ln["tied"].get(key, [])))
                for ln in runs]

        lift_pts = [[turned(p) for p in e["geometry"]] for e, _ in lifts]
        run_pts = [[turned(p) for p in ln["geometry"]] for ln in runs]
        every = [p for line in lift_pts + run_pts for p in line]
        x0, x1 = min(p[0] for p in every), max(p[0] for p in every)
        y0, y1 = min(p[1] for p in every), max(p[1] for p in every)
        scale = min((W - 2 * PAD) / (x1 - x0), (MAX_H - 2 * PAD) / (y1 - y0))
        height = round((y1 - y0) * scale + 2 * PAD)
        dx = (W - (x1 - x0) * scale) / 2

        def fit(line):
            return [((x - x0) * scale + dx, (y - y0) * scale + PAD) for x, y in line]

        maps[key] = {
            "w": W, "h": height, "north": round(-math.degrees(a)) % 360,
            "metres_per_unit": round(1 / scale, 1),
            "by_eye": key in BY_EYE,  # the page says so under the map
            "tie_note": TIE_NOTES.get(key, ""),
            "lifts": [{"names": names, "d": path(fit(line)),
                       "mid": [round(v) for v in fit([line[len(line) // 2]] if len(line) > 2 else
                                                     [((line[0][0] + line[-1][0]) / 2, (line[0][1] + line[-1][1]) / 2)])[0]],
                       "top": [round(v) for v in fit([line[-1]])[0]]}
                      for (e, names), line in zip(lifts, lift_pts)],
            # run lines the resort's list never names, as one faint path
            "plain": "".join(path(simplify(fit(line), 1.2)) for line, names in zip(run_pts, tied) if not names),
            # run lines that answer to names in the resort's own run list, one entry per set of names
            "runs": [{"names": list(group),
                      "d": "".join(path(simplify(fit(line), 1.2))
                                   for line, names in zip(run_pts, tied) if tuple(names) == group)}
                     for group in sorted({tuple(names) for names in tied if names})],
        }
    return maps, problems


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    folder = Path(argv[1])
    if "--from" in argv:
        osm = json.loads(Path(argv[argv.index("--from") + 1]).read_text(encoding="utf-8"))
    else:
        req = urllib.request.Request("https://overpass-api.de/api/interpreter",
                                     data=urllib.parse.urlencode({"data": QUERY}).encode(),
                                     headers={"User-Agent": "resort-map-build"})
        with urllib.request.urlopen(req, timeout=120) as r:
            osm = json.loads(r.read().decode("utf-8"))
    maps, problems = build(osm)
    for p in problems:
        print("PROBLEM:", p)
    if problems:
        print("Nothing written.")
        return 1
    out = {"source": "OpenStreetMap contributors, ODbL (openstreetmap.org/copyright)",
           "map_data_time": osm.get("osm3s", {}).get("timestamp_osm_base"), "resorts": maps}
    (folder / "resort-maps.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n",
                                             encoding="utf-8")
    for key, m in maps.items():
        print("%-12s %d lift lines, %d run names tied to lines, %dx%d, north at %d degrees, %.1f m per unit"
              % (key, len(m["lifts"]), len({n for r in m["runs"] for n in r["names"]}), m["w"], m["h"],
                 m["north"], m["metres_per_unit"]))
    print("Written: %s (%d bytes)" % (folder / "resort-maps.json", (folder / "resort-maps.json").stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
