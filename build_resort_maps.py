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
map, is never shaded: the page lists such runs in words instead. OpenStreetMap names no runs at all
at Goryu or Hakuba 47, so those two have no entries. Made by reading the name lists side by side on
2026-12-28.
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
        # The early-morning and night rows of the Toomi lifts are the same lines; only the daytime row is drawn.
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
        "栂の森ゲレンデ": ["Tsuga-no-mori Slope"], "ハンの木ゲレンデ": ["Han-no-ki Slope"],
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


def build(osm):
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    outlines = {AREA[e["tags"]["name"]]: [(p["lon"], p["lat"]) for p in e["geometry"]]
                for e in ways.values() if e.get("tags", {}).get("landuse") == "winter_sports"
                and e["tags"].get("name") in AREA}
    runs_all = [e for e in ways.values() if e.get("tags", {}).get("piste:type") == "downhill"
                and e["tags"].get("area") != "yes"]
    maps, problems = {}, []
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
        runs = [e for e in runs_all
                if inside((e["geometry"][len(e["geometry"]) // 2]["lon"],
                           e["geometry"][len(e["geometry"]) // 2]["lat"]), outlines[key])]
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
        on_map = {e["tags"].get("name") for e in runs}
        for report, osm_names in table.items():
            for n in osm_names:
                if n not in on_map:
                    problems.append("%s: no run line named %s (for %s) is on the map any more" % (key, n, report))
        tied = [sorted(norm(report) for report, osm_names in table.items() if e["tags"].get("name") in osm_names)
                for e in runs]

        lift_pts = [[turned(p) for p in e["geometry"]] for e, _ in lifts]
        run_pts = [[turned(p) for p in e["geometry"]] for e in runs]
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
