"""Morning report for the ten Hakuba Valley ski resorts, as one web page (CEO, 2026-12-28).

Reads each resort's own weather, snow and lift report from the Hakuba Valley site
(hakubavalley.com), which every resort fills in itself each morning, and writes:

  resorts.html            the page (no scripts, opens anywhere)
  resorts.json            the same facts as data
  resort-update-log.csv   one line each time a resort's report time changes, to learn when they update

Each resort's card also carries a small outline map with every lift in its status colour. The map
lines are in resort-maps.json beside this program, made once by build_resort_maps.py from
OpenStreetMap. The reports say nothing about which ski runs are open, so the runs are drawn faint.

Two pages are read per resort: the Japanese one (figures, statuses and notes) and the official
English one (lift names and notes). 20 requests a run, nothing else. No AI, standard library only.
The resorts' Facebook and Instagram posts cannot be read by a program and are not included.

The files are rewritten only when a resort's report has changed since the last run. A resort whose
page cannot be read on one run keeps its last report.

    python fetch_resort_reports.py <output folder>            fetch live and write the three files
    python fetch_resort_reports.py <output folder> --season   the same, but do nothing outside 1 Dec to 7 May
    python fetch_resort_reports.py <output folder> --from <folder of saved pages>   (for testing)

Installed in the public GitHub repository hakubabrewery/happo-snow, where .github/workflows/resorts.yml
runs it every 15 minutes from 06:30 to 10:30 Japan time, 1 December to 7 May (CEO, 2026-12-28). The page
is hakubabrewery.github.io/happo-snow/resorts.html. This file in the factory is the original: change it
here, then copy it to the repository.
"""
import csv
import html
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

JST = timezone(timedelta(hours=9))
BASE = "https://www.hakubavalley.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

# key on the Hakuba Valley site, English name, Japanese name, municipality, the resort's own site
RESORTS = [
    ("happo", "Happo-One", "白馬八方尾根", "Hakuba Village", "https://www.happo-one.jp/"),
    ("hakuba47", "Hakuba 47", "Hakuba47", "Hakuba Village", "https://www.hakuba47.co.jp/winter/"),
    ("goryu", "Goryu", "エイブル白馬五竜", "Hakuba Village", "https://www.hakubaescal.com/"),
    ("iwatake", "Iwatake", "白馬岩岳", "Hakuba Village", "https://iwatake-mountain-resort.com/"),
    ("sanosaka", "Sanosaka", "白馬さのさか", "Hakuba Village", "https://sanosaka.jp/"),
    ("tsugaike", "Tsugaike", "つがいけ", "Otari", "https://www.tsugaike.gr.jp/"),
    ("norikura", "Norikura", "白馬乗鞍温泉", "Otari", "https://www.hakunori.com/"),
    ("cortina", "Cortina", "白馬コルチナ", "Otari", "https://www.hgp.co.jp/cortina/ski/"),
    ("kashimayari", "Kashimayari", "鹿島槍", "Omachi", "https://www.kashimayari.net/snow/"),
    ("jiigatake", "Jiigatake", "爺ガ岳", "Omachi", "http://www.jiigatake.com/"),
]

STATE = {"運行中": "open", "準備中": "standby", "営業時間外": "hours", "運休中": "closed", "運休": "closed"}
STATE_CLASS = {"status_open": "open", "status_standby": "standby", "status_closed": "closed"}
STATE_WORD = {"open": "Running", "standby": "Preparing", "hours": "Outside hours", "closed": "Closed"}

WEATHER = {
    "晴れ": "Clear", "晴": "Clear", "快晴": "Clear", "曇": "Cloudy", "曇り": "Cloudy", "くもり": "Cloudy",
    "雪": "Snow", "小雪": "Light snow", "大雪": "Heavy snow", "吹雪": "Blizzard", "雨": "Rain",
    "小雨": "Light rain", "霧": "Fog", "みぞれ": "Sleet", "晴れ時々曇": "Clear, some cloud",
    "曇時々雪": "Cloudy, some snow", "曇時々晴れ": "Cloudy, some sun",
}
SNOW = {
    "粉雪": "Powder", "新雪": "New snow", "圧雪": "Groomed", "圧雪(柔)": "Groomed, soft",
    "圧雪(硬)": "Groomed, firm", "ザラメ雪": "Corn snow", "ザラメ": "Corn snow", "人工雪": "Man-made snow",
    "湿雪": "Wet snow", "アイスバーン": "Icy", "シャーベット": "Slush", "締まり雪": "Packed snow",
}
AREA = {
    "山麓": "Base", "山頂": "Summit", "山頂エリア": "Summit", "黒菱": "Kurobishi", "兎平": "Usagidaira",
    "アルプス平": "Alps-daira", "栂の森": "Tsuga-no-mori", "とおみ": "Toomi", "いいもり": "Iimori",
}
# Lift names the official English page leaves in Japanese or blank.
LIFT = {
    "ミルキーフォーリフト": "Milky Four Lift",
    "いいもり第1高速ペアリフト": "Iimori 1st High-speed Pair",
    "いいもり第6ペアリフト": "Iimori 6th Pair",
    "LAND ROVER コスモフォーリフト": "Land Rover Cosmo Four Lift",
    "バニーエリア マジックカーペット": "Bunny Area Magic Carpet",
}
# Common Japanese lift notes. Anything not matched is shown in Japanese as written.
NOTE = [
    (r"^※?上り(?:線)?最終\s*(\d{1,2})[:：](\d{2})$", r"Last ride up \1:\2"),
    (r"^※?下り(?:線)?最終\s*(\d{1,2})[:：](\d{2})$", r"Last ride down \1:\2"),
    (r"^コース閉鎖\s*(\d{1,2})[:：](\d{2})$", r"Course closes \1:\2"),
    (r"^営業期間外$", "Not in its operating season"),
    (r"^営業準備中$", "Getting ready to open"),
    (r"^準備でき次第運行予定$", "Runs as soon as it is ready"),
    (r"^除雪作業のため$", "Snow clearing"),
    (r"^強風のため$", "Strong wind"),
    (r"^悪天候のため$", "Bad weather"),
    (r"^積雪不足のため$", "Not enough snow"),
    (r"^点検のため$", "Inspection"),
    (r"^観光営業のみ$", "Sightseeing only"),
    (r"^輸送用リフト$", "Transport lift"),
    (r"^初級者向けコース$", "Beginner course"),
    (r"^アルプス第2営業$", "Alps 2nd lift only"),
    (r"^全長約1,000ｍのレーシングコース$", "Racing course, about 1,000 m long"),
]
# kana and kanji; the middle dot and full-width brackets the English pages use do not count
JAPANESE = re.compile(r"[\u3041-\u3096\u30a1-\u30fa\u30fc\u4e00-\u9fff]")


def get(url):
    last = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ja,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # the page is reported as unread; the run goes on
            last = e
            time.sleep(3)
    raise last


def cells(row):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).replace("\u3000", " ").strip()
            for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]


def parse(page):
    """One resort page -> report times, weather rows and lift rows, as the page gives them."""
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    out = {"weather_time": None, "lift_time": None, "areas": [], "lifts": []}
    for key, pid in (("weather_time", "y-updateDate-"), ("lift_time", "y-updateDateLift-")):
        m = re.search(r'<p id="%s\d+"[^>]*>(.*?)</p>' % pid, page, re.S)
        if m:
            d = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})\s+(\d{1,2}):(\d{2})", m.group(1))
            if d:
                out[key] = "%04d-%02d-%02d %02d:%02d" % tuple(int(x) for x in d.groups())
    i = page.find('class="area_detail_table"')
    if i >= 0:
        rows = [cells(r) for r in re.findall(r"<tr.*?</tr>", page[i:page.find("</table>", i)], re.S)]
        out["areas"] = [r for r in rows[1:] if len(r) >= 7]
    i = page.find('id="y-lift-table"')
    if i >= 0:
        for r in re.findall(r"<tr.*?</tr>", page[i:page.find("</table>", i)], re.S):
            c = cells(r)
            cls = re.search(r'<tr class="([^"]*)"', r)
            if cls and len(c) >= 3:
                out["lifts"].append((cls.group(1), c[0], c[-2], c[-1]))
    return out


def number(text):
    text = (text or "").strip()
    return int(text) if re.fullmatch(r"-?\d+", text) else None


def note_text(ja, en):
    if en and not JAPANESE.search(en):
        return en
    for pattern, repl in NOTE:
        if re.match(pattern, ja or ""):
            return re.sub(pattern, repl, ja)
    return ja or ""


def build(key, name, name_ja, town, site, ja_page, en_page, today):
    ja = parse(ja_page)
    en = parse(en_page) if en_page else {"areas": [], "lifts": []}
    if not ja["weather_time"] and not ja["lifts"]:
        raise ValueError("no report found on the page")
    r = {"key": key, "name": name, "name_ja": name_ja, "town": town, "site": site,
         "source": "%s/weather/detail_%s/" % (BASE, key), "ok": True,
         "weather_time": ja["weather_time"], "lift_time": ja["lift_time"]}
    stamp = ja["weather_time"] or ja["lift_time"] or ""
    r["today"] = stamp[:10] == today
    same = len(en["areas"]) == len(ja["areas"])
    r["areas"] = []
    for n, a in enumerate(ja["areas"]):
        e = en["areas"][n] if same else [""] * 7
        area = AREA.get(a[0], "" if (not a[0] or name_ja in a[0] or a[0].replace(" ", "") in name_ja
                                    or "白馬" in a[0]) else a[0])
        r["areas"].append({
            "area": area, "weather": WEATHER.get(a[1], e[1] if not JAPANESE.search(e[1]) else a[1]),
            "temp_c": number(a[2]), "depth_cm": number(a[3]), "new_cm": number(a[4]),
            "season_cm": number(a[5]),
            "snow": SNOW.get(a[6], re.sub(r"( Snow)+$", " snow", e[6]) if e[6] and not JAPANESE.search(e[6]) else a[6]),
        })
    # The two pages list the lifts in the same order (checked on all ten resorts, 2026-12-28), so the
    # English name is taken by position. The English page can lag the Japanese one by a few minutes:
    # status always comes from the Japanese page, and where the two disagree on a lift's status the
    # English note is not used either.
    same = len(en["lifts"]) == len(ja["lifts"])
    r["lifts"] = []
    for n, (cls, lname, status, note) in enumerate(ja["lifts"]):
        e = en["lifts"][n] if same else ("", "", "", "")
        en_name = re.sub(r"\s+", " ", e[1]).strip()
        r["lifts"].append({
            "name": en_name if en_name and not JAPANESE.search(en_name) else LIFT.get(lname, lname),
            "name_ja": lname,
            "state": STATE.get(status, STATE_CLASS.get(cls, "closed")),
            "note": note_text(note, e[3] if e[0] == cls else ""),
        })
    r["counts"] = {s: sum(1 for x in r["lifts"] if x["state"] == s) for s in STATE_WORD}
    return r


def in_season(day):
    """1 December to 7 May, both included (CEO, 2026-12-28)."""
    return (day.month, day.day) >= (12, 1) or (day.month, day.day) <= (5, 7)


def collect(saved=None, previous=None):
    now = datetime.now(JST)
    today = now.strftime("%Y-%m-%d")
    previous = {r["key"]: r for r in (previous or {}).get("resorts", []) if r.get("ok")}
    resorts = []
    live = 0  # how many resort pages were actually read on this run
    for key, name, name_ja, town, site in RESORTS:
        try:
            if saved:
                ja_page = (saved / ("hv_%s.html" % key)).read_text(encoding="utf-8", errors="replace")
                en_file = saved / ("en_%s.html" % key)
                en_page = en_file.read_text(encoding="utf-8", errors="replace") if en_file.exists() else None
            else:
                ja_page = get("%s/weather/detail_%s/" % (BASE, key))
                try:
                    en_page = get("%s/en/weather_en/detail_%s_en/" % (BASE, key))
                except Exception:
                    en_page = None  # the Japanese page alone is enough; names stay in Japanese
            resorts.append(build(key, name, name_ja, town, site, ja_page, en_page, today))
            live += 1
        except Exception as e:
            if key in previous:  # keep the last report read; its own time shows how old it is
                kept = dict(previous[key])
                kept["today"] = (kept.get("weather_time") or kept.get("lift_time") or "")[:10] == today
                resorts.append(kept)
                print("  kept the last report for %s (%s: %s)" % (key, type(e).__name__, e))
                continue
            resorts.append({"key": key, "name": name, "name_ja": name_ja, "town": town, "site": site,
                            "source": "%s/weather/detail_%s/" % (BASE, key), "ok": False,
                            "error": "%s: %s" % (type(e).__name__, e)})
    return {"collected": now.strftime("%Y-%m-%d %H:%M"), "resorts": resorts}, live


# ----------------------------------------------------------------------------------------- the page

def esc(x):
    return html.escape(str(x), quote=True)


def show(n, unit=""):
    return "–" if n is None else "%s%s" % (n, unit)


def short_time(stamp, today):
    """'2026-12-28 07:08' -> '07:08' today, otherwise '27 Dec 08:27'."""
    if not stamp:
        return "no time given"
    d = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
    return d.strftime("%H:%M") if stamp[:10] == today else "%d %s" % (d.day, d.strftime("%b %H:%M"))


CSS = """
/* The same look as the Happo One snow forecast page (index.html in the same repository):
   "Glacier Night", deep blue-black, ice-blue accent, big numbers. Dark only, as that page is.
   Layout: a page switch, the date line, then one card per resort; tap a card for its lifts. */
:root{
  color-scheme:dark;
  --page:#060b16; --surface:#0d1626; --ink:#eef4ff; --ink-2:#93a3bd; --ink-3:#647592;
  --grid:#18243a; --axis:#2e3d58; --line:#1a2740;
  --s1:#5cc8ff; --s2:#ff9150; --link:#7fd4ff;
  --open:#4fd08a; --standby:#f5b83d; --hours:#7f9cc4; --closed:#44536e;
  --font:system-ui,-apple-system,"SF Pro Display","Segoe UI","Hiragino Sans","Yu Gothic UI",Meiryo,sans-serif;
  --r-card:24px; --r-small:9px;
}
*{box-sizing:border-box;min-width:0}
html,body{margin:0}
body{background:radial-gradient(120% 60% at 50% -10%,#14305a 0%,#0a1530 35%,#060b16 70%) no-repeat,#060b16;
  color:var(--ink);font-family:var(--font);font-size:15px;line-height:1.5;overflow-x:clip;
  -webkit-font-smoothing:antialiased;-webkit-text-size-adjust:100%}
main{max-width:1040px;margin:0 auto;padding:30px 16px 56px;display:flex;flex-direction:column;gap:16px}
.toggles{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center}
.seg{display:flex;gap:2px;background:rgba(255,255,255,.06);border-radius:14px;padding:4px;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.toggle{font:inherit;font-size:14px;font-weight:600;color:#b6c4dc;min-height:40px;padding:8px 16px;
  white-space:nowrap;border-radius:10px;text-decoration:none;display:flex;align-items:center;
  justify-content:center;-webkit-tap-highlight-color:transparent}
.toggle[aria-current="page"]{background:linear-gradient(180deg,#5cc8ff,#3a9cff);color:#041226;font-weight:750;
  box-shadow:0 4px 14px rgba(60,160,255,.35)}
.toggle:focus-visible{outline:2px solid var(--s1);outline-offset:2px}
header{padding:6px 2px 0}
header h1{text-transform:uppercase;letter-spacing:.04em;font-size:15px;line-height:1.1;font-weight:700;
  color:#7fd4ff;margin:0 0 4px;text-wrap:balance}
header p{margin:0;color:#e3ebf8;font-size:16px;font-weight:500;line-height:1.4}
.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px;color:#a9b7cf;padding:0 2px}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px;vertical-align:-1px}
.dot.open,.bar .open{background:var(--open)} .dot.standby,.bar .standby{background:var(--standby)}
.dot.hours,.bar .hours{background:var(--hours)} .dot.closed,.bar .closed{background:var(--closed)}
h2{text-transform:uppercase;letter-spacing:.1em;font-size:11px;font-weight:700;color:var(--ink-2);margin:8px 2px -6px}
.list{display:grid;grid-template-columns:1fr;gap:10px;align-items:start}
@media(min-width:760px){.list{grid-template-columns:1fr 1fr}}
details{background:linear-gradient(180deg,rgba(23,38,64,.9),rgba(13,22,38,.95));border-radius:var(--r-card);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden}
details.old{box-shadow:inset 0 0 0 1px rgba(255,145,80,.4)}
summary{list-style:none;cursor:pointer;padding:16px 18px 14px;display:grid;grid-template-columns:1fr auto;
  gap:6px 12px;align-items:start;-webkit-tap-highlight-color:transparent}
summary::-webkit-details-marker{display:none}
summary:focus-visible{outline:2px solid var(--s1);outline-offset:-3px;border-radius:var(--r-card)}
.name{font-size:20px;font-weight:800;line-height:1.2;letter-spacing:-.01em}
.name small{font-weight:400;font-size:11.5px;color:var(--ink-2);margin-left:8px;letter-spacing:0}
.when{font-size:11.5px;color:var(--ink-2);text-align:right;white-space:nowrap;padding-top:5px}
.when.stale{color:var(--s2);font-weight:650}
.figs{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:2px 18px;align-items:baseline;font-variant-numeric:tabular-nums}
.fig{white-space:nowrap}
.fig b{font-size:30px;font-weight:800;letter-spacing:-.03em;color:#fff}
.fig.new b{color:#8fdcff}
.fig span{font-size:11.5px;color:var(--ink-2);margin-left:4px}
.wx{font-size:13.5px;color:#c3d0e6}
.bar{grid-column:1/-1;display:flex;gap:2px;height:6px;border-radius:3px;overflow:hidden;margin-top:2px}
.bar i{display:block;height:100%}
.tally{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:4px 14px;font-size:13px;color:#c3d0e6;font-variant-numeric:tabular-nums}
.more{grid-column:1/-1;font-size:12.5px;color:var(--link)}
details[open] .more{display:none}
.stalebox{margin:0 18px 12px;padding:8px 12px;border-radius:var(--r-small);background:rgba(255,145,80,.12);
  color:#ffb489;font-size:12.5px}
.body{border-top:1px solid var(--line);padding:12px 18px 16px;display:flex;flex-direction:column;gap:10px}
.areas{font-size:12.5px;color:var(--ink-2)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
td{padding:7px 0;border-bottom:1px solid var(--grid);vertical-align:top}
tr:last-child td{border-bottom:0}
td.st{white-space:nowrap;text-align:right;padding-left:12px;color:var(--ink-2);font-size:12.5px}
td .ja{display:block;font-size:11px;color:var(--ink-3)}
td .note{display:block;font-size:12px;color:var(--ink-2)}
tr.closed td:first-child{color:var(--ink-2)}
.links{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px}
/* the resort's outline map: ski runs faint, each lift in its status colour, numbered as in the list */
.map{display:block;width:100%;max-width:440px;height:auto;margin:0 auto;background:rgba(0,0,0,.25);
  border-radius:16px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.map .runs{fill:none;stroke:#93a3bd;stroke-opacity:.34;stroke-width:1.2;stroke-linejoin:round;stroke-linecap:round}
.map .lf{fill:none;stroke-linecap:round;stroke-width:3.6}
.map .lf.open{stroke:var(--open)} .map .lf.standby{stroke:var(--standby)} .map .lf.hours{stroke:var(--hours)}
.map .lf.closed{stroke:#61728f;stroke-width:2;stroke-dasharray:.1 5}
.map .tp.open{fill:var(--open)} .map .tp.standby{fill:var(--standby)} .map .tp.hours{fill:var(--hours)}
.map .tp.closed{fill:#61728f}
.map text{font-family:var(--font);font-variant-numeric:tabular-nums}
.map .ln{font-size:10.5px;font-weight:750;fill:#fff;text-anchor:middle;dominant-baseline:central;
  paint-order:stroke;stroke:#0a1322;stroke-width:3.2px;stroke-linejoin:round}
.map .ln.closed{fill:#a9b7cf;font-weight:600}
.map .nth{fill:#93a3bd}
.map .nth text{font-size:9px;font-weight:700;text-anchor:middle}
.mapnote{font-size:12px;line-height:1.5;color:var(--ink-2)}
td .no{display:inline-block;min-width:20px;margin-right:6px;font-size:11.5px;font-weight:700;color:var(--ink-2);
  font-variant-numeric:tabular-nums}
a{color:var(--link)}
footer{font-size:12.5px;line-height:1.55;color:var(--ink-2);display:flex;flex-direction:column;gap:8px;
  max-width:80ch;padding:6px 2px 0}
@media(max-width:560px){
  main{padding:22px 12px 48px;gap:14px}
  header h1{font-size:13px}
  .toggles{flex-wrap:nowrap}
  .seg{flex:1 1 auto}
  .toggle{flex:1 1 auto;padding:8px 4px;font-size:13px}
  summary{padding:14px 14px 12px}
  .body{padding:12px 14px 14px}
  .stalebox{margin:0 14px 12px}
  .fig b{font-size:26px}
}
"""


STATE_ORDER = ["closed", "hours", "standby", "open"]  # drawn in this order, so running lifts sit on top


def draw_map(r, m):
    """The resort's outline map as SVG: runs faint, each lift in its status colour, numbered as in the list.

    Returns the SVG and the list numbers of the lifts that have no line on the map."""
    row = {x["name_ja"]: n for n, x in enumerate(r["lifts"], 1)}
    drawn = set()
    lines = []
    for lift in m["lifts"]:
        nums = [row[name] for name in lift["names"] if name in row]
        if not nums:
            continue  # the resort no longer reports this lift
        drawn.update(nums)
        state = max((r["lifts"][n - 1]["state"] for n in nums), key=STATE_ORDER.index)
        lines.append((STATE_ORDER.index(state), state, lift, "/".join(str(n) for n in nums)))
    lines.sort(key=lambda t: t[0])
    out = ['<svg class="map" viewBox="0 0 %d %d" role="img" aria-label="Map of the lifts at %s, coloured by '
           'status and numbered as in the list below">' % (m["w"], m["h"], esc(r["name"])),
           '<path class="runs" d="%s"/>' % "".join(m["runs"])]
    for _, state, lift, label in lines:
        out.append('<path class="lf %s" d="%s"/><circle class="tp %s" cx="%d" cy="%d" r="%s"/>'
                   % (state, lift["d"], state, lift["top"][0], lift["top"][1], "2" if state == "closed" else "3"))
    for _, state, lift, label in lines:  # numbers last, above every line
        out.append('<text class="ln %s" x="%d" y="%d">%s</text>' % (state, lift["mid"][0], lift["mid"][1], label))
    out.append('<g class="nth" transform="translate(%d 20)"><path transform="rotate(%d)" d="M0 -11L4.5 5L0 2L-4.5 5Z"/>'
               '<text y="19">N</text></g>' % (m["w"] - 20, m["north"]))
    out.append('</svg>')
    return "".join(out), [n for n in range(1, len(r["lifts"]) + 1) if n not in drawn]


def page(data, maps=None):
    maps = (maps or {}).get("resorts", {})
    today = data["collected"][:10]
    d = datetime.strptime(data["collected"], "%Y-%m-%d %H:%M")
    ok = [r for r in data["resorts"] if r["ok"]]
    fresh = sum(1 for r in ok if r["today"])
    out = ['<!DOCTYPE html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="robots" content="noindex, nofollow">',
           '<title>Hakuba resorts this morning</title>',
           '<meta name="claude:search" content="A one-page morning report for the ten Hakuba Valley ski resorts in '
           'Nagano, Japan. For each resort it shows new snow, snow depth, temperature, weather and how many lifts '
           'are running, preparing or closed, with the time the resort last updated its report. Tap a resort to '
           'see every lift. A ski conditions and lift status summary, built from the Hakuba Valley site.">',
           '<style>%s</style>' % CSS, '</head>', '<body>', '<main>',
           # the same switch sits at the top of the snow forecast page (index.html)
           '<nav class="toggles" aria-label="Pages"><div class="seg">'
           '<a class="toggle" href="./">Snow forecast</a>'
           '<a class="toggle" href="resorts.html" aria-current="page">Resorts this morning</a></div></nav>',
           '<header>',
           '<h1>Hakuba resorts this morning</h1>',
           '<p>%s %d %s. Latest change picked up at %s Japan time. %d of %d resorts have posted today\'s '
           'report.</p>'
           % (d.strftime("%A"), d.day, d.strftime("%B %Y"), d.strftime("%H:%M"), fresh, len(data["resorts"])),
           '</header>',
           '<div class="key">'
           '<span><i class="dot open"></i>Running</span><span><i class="dot standby"></i>Preparing to open</span>'
           '<span><i class="dot hours"></i>Outside its hours</span><span><i class="dot closed"></i>Closed</span></div>']
    town = None
    for r in data["resorts"]:
        if r["town"] != town:
            if town is not None:
                out.append('</div>')
            town = r["town"]
            out.append('<h2>%s</h2>' % esc(town))
            out.append('<div class="list">')
        if not r["ok"]:
            out.append('<details class="old"><summary><span class="name">%s<small>%s</small></span>'
                       '<span class="when stale">not read</span>'
                       '<span class="tally">The report page could not be read on this run.</span></summary>'
                       '<div class="body"><div class="links"><a href="%s">Report on the Hakuba Valley site</a>'
                       '<a href="%s">Resort\'s own site</a></div></div></details>'
                       % (esc(r["name"]), esc(r["name_ja"]), esc(r["source"]), esc(r["site"])))
            continue
        a = r["areas"][0] if r["areas"] else {}
        c = r["counts"]
        total = len(r["lifts"]) or 1
        stamp = r["weather_time"] or r["lift_time"]
        out.append('<details class="%s">' % ("" if r["today"] else "old"))
        out.append('<summary>')
        out.append('<span class="name">%s<small>%s</small></span>' % (esc(r["name"]), esc(r["name_ja"])))
        out.append('<span class="when%s">%s</span>' % ("" if r["today"] else " stale",
                                                       esc(("updated " if r["today"] else "last report ")
                                                           + short_time(stamp, today))))
        if a:
            out.append('<span class="figs">'
                       '<span class="fig new"><b>%s</b><span>cm new</span></span>'
                       '<span class="fig"><b>%s</b><span>cm deep</span></span>'
                       '<span class="fig"><b>%s</b><span>°C</span></span>'
                       '<span class="wx">%s%s</span></span>'
                       % (show(a.get("new_cm")), show(a.get("depth_cm")), show(a.get("temp_c")),
                          esc(a.get("weather") or ""), esc(", " + a["snow"].lower() if a.get("snow") else "")))
        out.append('<span class="bar">%s</span>' % "".join(
            '<i class="%s" style="width:%.1f%%"></i>' % (s, 100.0 * c[s] / total) for s in STATE_WORD if c[s]))
        out.append('<span class="tally">%s</span>' % "".join(
            '<span><i class="dot %s"></i>%d %s</span>' % (s, c[s], STATE_WORD[s].lower()) for s in STATE_WORD if c[s]))
        out.append('<span class="more">Show the %s all %d lifts</span>'
                   % ("lift map and" if r["key"] in maps else "list of", len(r["lifts"])))
        out.append('</summary>')
        if not r["today"]:
            out.append('<p class="stalebox">Not updated yet today. These are the figures from %s.</p>'
                       % esc(short_time(stamp, today)))
        out.append('<div class="body">')
        if r["areas"]:
            lines = []
            for x in r["areas"]:
                bits = []
                if x.get("season_cm") is not None:
                    bits.append("%d cm fallen this season" % x["season_cm"])
                if len(r["areas"]) > 1:
                    bits = ["%s cm new" % show(x["new_cm"]), "%s cm deep" % show(x["depth_cm"]),
                            "%s°C" % show(x["temp_c"]), x["weather"]] + bits
                label = "Measured at %s" % x["area"] if x["area"] else ""
                if label or bits:
                    lines.append(esc(". ".join(p for p in [label, ", ".join(b for b in bits if b)] if p) + "."))
            if lines:
                out.append('<div class="areas">%s</div>' % "<br>".join(lines))
        if r["lift_time"] and r["lift_time"] != r["weather_time"]:
            out.append('<div class="areas">Lift report updated %s.</div>' % esc(short_time(r["lift_time"], today)))
        has_map = r["key"] in maps and r["lifts"]
        if has_map:
            svg, missing = draw_map(r, maps[r["key"]])
            out.append(svg)
            out.append('<div class="mapnote">Each lift is in its status colour and numbered as in the list below; '
                       'uphill is up. The faint lines are ski runs, for bearings only: this report does not say '
                       'which runs are open.%s</div>'
                       % (" Not on the map: %s." % ", ".join("%d %s" % (n, esc(r["lifts"][n - 1]["name"]))
                                                             for n in missing) if missing else ""))
        out.append('<table>')
        for n, x in enumerate(r["lifts"], 1):
            ja = '<span class="ja">%s</span>' % esc(x["name_ja"]) if x["name_ja"] != x["name"] else ""
            note = '<span class="note">%s</span>' % esc(x["note"]) if x["note"] else ""
            no = '<span class="no">%d</span>' % n if has_map else ""
            out.append('<tr class="%s"><td>%s%s%s%s</td><td class="st"><i class="dot %s"></i>%s</td></tr>'
                       % (x["state"], no, esc(x["name"]), ja, note, x["state"], STATE_WORD[x["state"]]))
        out.append('</table>')
        out.append('<div class="links"><a href="%s">Report on the Hakuba Valley site</a>'
                   '<a href="%s">Resort\'s own site</a></div>' % (esc(r["source"]), esc(r["site"])))
        out.append('</div></details>')
    out.append('</div>')
    out.append('<footer><span>Every figure is the resort\'s own report on the Hakuba Valley site '
               '(<a href="https://www.hakubavalley.com/weather/">hakubavalley.com/weather</a>), read by a '
               'program. Snow figures are in centimetres at the point each resort measures. A dash means the '
               'resort gave no figure.</span>'
               '<span>The resorts\' morning posts on Facebook and Instagram are not included: those cannot be '
               'read by a program. Lift notes the program has no English for are shown in Japanese.</span>'
               '<span>The reports are checked every 15 minutes from 06:30 to 10:30 Japan time, 1 December to '
               '7 May, and this page is rebuilt whenever one has changed.</span>'
               '<span>Map lines: &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> '
               'contributors.</span></footer>')
    out += ['</main>', '</body>', '</html>']
    return "\n".join(out) + "\n"


def load_maps():
    """resort-maps.json, made by build_resort_maps.py, sits beside this program. Without it: no maps."""
    path = Path(__file__).with_name("resort-maps.json")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def log_updates(folder, data):
    """Append a line whenever a resort's report time differs from the last one logged for it."""
    path = folder / "resort-update-log.csv"
    last = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                last[row["resort"]] = row["report_time"]
    new = [(r["key"], r["weather_time"] or r["lift_time"]) for r in data["resorts"]
           if r["ok"] and (r["weather_time"] or r["lift_time"])
           and last.get(r["key"]) != (r["weather_time"] or r["lift_time"])]
    if new:
        fresh = not path.exists()
        with path.open("a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if fresh:
                w.writerow(["resort", "report_time", "first_seen"])
            for key, stamp in new:
                w.writerow([key, stamp, data["collected"]])


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    folder = Path(argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    if "--season" in argv and not in_season(datetime.now(JST)):
        print("Out of season (the page is kept up from 1 December to 7 May): nothing done.")
        return 0
    saved = Path(argv[argv.index("--from") + 1]) if "--from" in argv else None
    old = None
    if (folder / "resorts.json").exists():
        try:
            old = json.loads((folder / "resorts.json").read_text(encoding="utf-8"))
        except ValueError:
            old = None
    data, live = collect(saved, old)
    read = [r for r in data["resorts"] if r["ok"]]
    if not live:
        print("FAILED: no resort page could be read on this run; the page was left as it was.")
        for r in data["resorts"]:
            if not r["ok"]:
                print("  %s: %s" % (r["key"], r["error"]))
        return 1
    if old and old.get("resorts") == data["resorts"]:
        # Nothing new from the resorts: keep the time of the latest change. The page is still rewritten
        # if this program or the maps have changed since it was last built.
        checked, data["collected"] = data["collected"], old.get("collected") or data["collected"]
        built = page(data, load_maps())
        target = folder / "resorts.html"
        if target.exists() and target.read_text(encoding="utf-8") == built:
            print("Checked %s: no report has changed since %s." % (checked, data["collected"]))
        else:
            target.write_text(built, encoding="utf-8")
            print("Checked %s: no report has changed since %s; the page was rebuilt because the program "
                  "or the maps changed." % (checked, data["collected"]))
        return 0
    (folder / "resorts.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "resorts.html").write_text(page(data, load_maps()), encoding="utf-8")
    log_updates(folder, data)
    print("Collected %s: %d of %d resorts read, %d with today's report."
          % (data["collected"], len(read), len(data["resorts"]), sum(1 for r in read if r["today"])))
    for r in data["resorts"]:
        if not r["ok"]:
            print("  NOT READ %s: %s" % (r["key"], r["error"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
