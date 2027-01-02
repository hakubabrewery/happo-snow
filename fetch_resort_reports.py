"""Morning report for the ten Hakuba Valley ski resorts, as one web page (CEO, 2026-12-28).

Reads each resort's own weather, snow and lift report from the Hakuba Valley site
(hakubavalley.com), which every resort fills in itself each morning, and writes:

  resorts.html            the page (opens anywhere; its two small scripts are the weather stations chart
                          and the avalanche rating line)
  resorts.json            the same facts as data
  resort-update-log.csv   one line each time a resort's report time changes, to learn when they update
  lift-days.json          what each check saw of the key lifts, for the last ten days (see below)

Key lifts, the day before (CEO, 2026-12-30: "on the resort reports can you mention if key lifts didn't
open at all the day before - these are Cortina 4 and 5, Norikura 10 and 11, Tsugaike Tsuga 2, Happo
Alpen and Skyline, Goryu/47 Line C, Goryu Gondola"). No resort publishes yesterday's lift record, so
this program keeps its own: at every check it writes each key lift's status into lift-days.json. The
next day, a key lift that no check found running is named on its resort's card as "not seen running
yesterday", with the number of checks. That is said only if at least one check fell between 10:00
and 15:00; otherwise the card says the page cannot tell. It is a record of checks, not of the whole
day: a lift that ran only between two checks is missed, and the page says so.

Under the title sits the Japan Avalanche Network's most recent Hakuba rating with the day and time it
was issued (CEO, 2026-12-30: "We also need the most recent JAN data with the date"). The page reads
it from jan.json beside it (written by fetch_jan.py) each time it is opened.

Each resort's card also carries a small outline map with every lift in its status colour. The map
lines are in resort-maps.json beside this program, made once by build_resort_maps.py from
OpenStreetMap.

The runs the resort itself says are open are shaded on the map (CEO, 2026-12-28: "Shade the runs
that the resort has said are open"). The Hakuba Valley site says nothing about runs, so each
resort's run list is read from the resort's own website (RUN_SOURCES below): nine of the ten publish
one a program can read; Cortina does not. A run is shaded only where the map's line carries a name
that plainly matches the resort's name for it (the RUNS table in build_resort_maps.py) or, at Goryu
and Hakuba 47, where the line was matched to the name by eye (RUN_LINES there; CEO, 2026-12-29);
every run on the resort's list is also written out under the map, shaded or not. Nothing is worked
out from the lifts: a run is shown open only because the resort's list says so.

At the top of the page sits a small chart of fresh snow at the Hakuba and Otari weather stations
(CEO, 2026-12-29: "a small chart showing the fresh snow measured at the Hakuba weather station and
the Otari weather station over the last 6, 12, 24 and 48 hours as well as live temp. You can get
this from JMA"). This program does not fetch those figures: the page itself reads them from the
Japan Meteorological Agency each time it is opened (STATION_SCRIPT below), so
they are live at any hour and not only when this program has run. The agency publishes snowfall for
6, 12 and 24 hours; 48 hours is its 24-hour figure now added to its 24-hour figure of 24 hours
before, which matches the agency's own 48-hour table. Otari has no thermometer, so the temperature
is Hakuba's alone. Without scripts, or if the agency cannot be reached, the chart says so and
links to the agency's pages; the rest of the page needs no scripts.

Above those bars, when either station has measured snow in the last 24 hours, is a small chart of the
snow each hour at both (CEO, 2027-01-01: "when it's snowing On the live resorts page, please can we
have a chart going across near the top where we say the 6, 12, 24 hour, 48 hour, whatever it is,
snowfall for" Hakuba and Otari. "Just have a chart going across on top showing how much is falling per
hour for the last 12, 24 hours or something. Just small and simple."). It is the agency's own hourly
snowfall (snow1h), read by the page like the other figures; with no snow in 24 hours it is not shown.

The 6, 12, 24 and 48 hour figures were eight bars, four for each station, each station with its own
heading lines: about a screen of a phone. (CEO, 2027-01-01, with a picture of them: "these charts take
up too much space on the page, please make a way to make them smaller.") They are now one small table
of figures, a row for each station and a column for each period, with the snow lying on the ground
("Depth") as a last column and Hakuba's temperature on one line above. The bars added nothing the figures do not say.

The chart of snow each hour also carries Hakuba's temperature (CEO, 2027-01-01: "Add a line of the
Hakuba temperature on the hour by hour snowfall graph."). It is a line in a strip of its own under the
two rows of columns, on the same hours, and not drawn through the columns: degrees and centimetres on
one scale would make the line's height against the columns look like it meant something.

Little text (CEO, 2027-01-01, with a picture of an open card full of paragraphs: "there is way too
much text all over this page. Please reduce it by a lot."). A card says what was measured and where
each thing is from in a few words; how the page is made, and what its figures do and do not mean, is
kept in one closed "About these figures" line at the foot, so nothing said before is lost. Left out
of the cards since that day: the lifts' Japanese names, the names of closed runs (their number is
given), the stars for runs with no line on the map, and the key lifts' line when every one of them ran.

Two pages are read per resort from the Hakuba Valley site: the Japanese one (figures, statuses and
notes) and the official English one (lift names and notes), 20 requests, one for Happo's own home page (its snow and weather, see use_happo_own), one for Goryu's lift page
(lift status comes from the resorts' own sites first, see use_own_lifts), and 9 more for the run
lists. Nothing else. No AI, standard library only. The resorts' Facebook and Instagram posts cannot
be read by a program and are not included.

The files are rewritten only when a resort's report or run list has changed since the last run. A
resort whose page cannot be read on one run keeps its last report, and the same goes for a run list.

    python fetch_resort_reports.py <output folder>            fetch live and write the three files
    python fetch_resort_reports.py <output folder> --season   the same, but do nothing outside 1 Dec to 7 May
    python fetch_resort_reports.py <output folder> --from <folder of saved pages>   (for testing)

Installed in the public GitHub repository hakubabrewery/happo-snow, where .github/workflows/resorts.yml
runs it every 15 minutes from 06:30 to 22:00 Japan time, 1 December to 7 May. (CEO, 2026-12-28: every 15
minutes from 06:30 to 10:30. CEO, 2026-12-30: "Yes add the hourly checks 10:00 to 16:00", so the key lifts
are seen through the day. CEO, 2027-01-01, asked whether to check every 15 minutes all day in place of
hourly after 10:30, after wind stopped Happo's upper lifts between two hourly checks: "Yes to all".
CEO, 2027-01-01, in the evening, with the page still showing the 16:00 check: "we need to add more checks
to the lift and operating or running, according to their sites, because presently our site shows all the
lifts as open, whereas they would have stopped by now." So the checks go on to 22:00, past the last night
lift: the resorts' sites mark a lift outside its hours once it stops, and the page then shows that.
Kashimayari and Jiigatake do not: both their own sites and the Hakuba Valley site go on saying "running"
all evening. Asked the same evening "should the page show their lifts as 'Outside hours' after closing
time even though their sites still say running?", the CEO said "Yes": see PAST_HOURS.) The page
is hakubabrewery.github.io/happo-snow/resorts.html. This file in the factory is the original: change it
here, then copy it to the repository.
"""
import csv
import gzip
import html
import json
import math
import re
import sys
import time
import unicodedata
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

STATE = {"運行中": "open", "準備中": "standby", "営業時間外": "hours", "運休中": "closed", "運休": "closed",
         "待機調査中": "hold"}
STATE_CLASS = {"status_open": "open", "status_standby": "standby", "status_closed": "closed",
               "status_hold": "hold"}
# "待機調査中" (row class status_hold) is a lift stopped for now and being watched, usually for wind: the
# orange mark on Happo's own lift map (seen at Happo on 2027-01-01). It is a state of its own, "On hold",
# in orange (CEO, 2027-01-01, asked whether he wanted "On hold" as its own orange state, as on Happo's
# map, rather than counted as closed with a note: "Yes to all").
STATE_WORD = {"open": "Running", "standby": "Preparing", "hold": "On hold", "hours": "Outside hours",
              "closed": "Closed"}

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
    (r"^除雪(?:作業)?の(?:ため|為)$", "Snow clearing"),
    (r"^強風の(?:ため|為)$", "Strong wind"),
    (r"^悪天候の(?:ため|為)$", "Bad weather"),
    (r"^強風の(?:ため|為)終日運休$", "Strong wind: closed all day"),
    (r"^悪天候の(?:ため|為)終日運休$", "Bad weather: closed all day"),
    (r"^積雪不足の(?:ため|為)$", "Not enough snow"),
    (r"^点検の(?:ため|為)$", "Inspection"),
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
                raw = r.read()
            if raw[:2] == b"\x1f\x8b":  # some of the run-list sites send the page compressed unasked
                raw = gzip.decompress(raw)
            return raw.decode("utf-8", errors="replace")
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


# "Wet snow" that the resort's own temperature contradicts is not shown. CEO, 2027-01-02, with Norikura's
# card reading "-9 °C  Snow, wet snow" (the resort's 11:08 report did say 湿雪): "It's too cold to be wet
# snow", and, asked whether to leave it out when the resort's own temperature is well below freezing:
# "yes, leave out wet snow when it's below -3". Only the card leaves it out: resorts.json keeps the
# resort's word. With no temperature in the report, or at -3 and above, the word is shown as before.
WET_SNOW_BELOW_C = -3


def snow_shown(area):
    """The resort's word for its snow as a card shows it: "Wet snow" is left out below -3°C."""
    snow = area.get("snow") or ""
    temp = area.get("temp_c")
    if snow.strip().lower() in ("wet snow", "湿雪") and temp is not None and temp < WET_SNOW_BELOW_C:
        return ""
    return snow


# A lift that the report gives several rows: Goryu lists its Toomi Sky Four lift three times (the day, the
# early morning, the night) and its Toomi 2nd twice. CEO, 2027-01-01, asked "Should Goryu's count be of
# lifts (11) instead of report rows (14)?": "yes". A row whose name is another row's name with a bracketed
# word after it is that row's lift, and a lift counts once, in the most active state of its rows, as its
# line on the map is drawn. The list inside the card still shows every row.
def lift_groups(lifts):
    """The rows of a lift report gathered into lifts, in the report's order: a list of lists of rows."""
    names = {norm(x["name_ja"]) for x in lifts}
    base = lambda x: re.fullmatch(r"(.+?)\([^()]*\)", norm(x["name_ja"]))  # norm() makes （ ） into ( )
    extra = [x for x in lifts if base(x) and base(x).group(1) in names]
    groups = [[x] for x in lifts if not any(x is e for e in extra)]
    for x in extra:
        next(g for g in groups if norm(g[0]["name_ja"]) == base(x).group(1)).append(x)
    return groups


def lift_counts(lifts):
    """How many lifts are in each state, a lift with several rows counted once (lift_groups)."""
    states = [max((x["state"] for x in g), key=STATE_ORDER.index) for g in lift_groups(lifts)]
    return {s: states.count(s) for s in STATE_WORD}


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
    r["counts"] = lift_counts(r["lifts"])
    return r


# ------------------------------------------------------------------------- Happo-One's own figures
#
# CEO, 2026-12-31: "Can you get the happo data from their own website?" Happo had left its report on the
# Hakuba Valley site untouched since 29 December (40 cm new, 155 cm deep) while its own home page gave
# that morning's figures. The home page (happo-one.jp) has one box for each of three measuring points,
# each with snow depth, new snow, temperature, a weather symbol and its own "Update at" time.
# Rule (CEO, 2026-12-31: "check the resorts own website first and then Hakuba valleys if the resorts one
# hasn't updated for the day"): Happo's snow, temperature and weather come from its own page if the
# point shown at the top of the card was updated there today. If not, the Hakuba Valley report is used,
# unless the own page is still the newer of the two.
# Lifts always come from the Hakuba Valley site. The point at the top of the card is Usagidaira
# (1,400 m), the height the snow forecast page is drawn for; the other two are listed inside the card.
# The page gives no snow quality and no season total, so those are left out when it is used.
HAPPO_HOME = "https://www.happo-one.jp/"
HAPPO_POINTS = {"黒菱": "Kurobishi", "兎平": "Usagidaira", "ゴンドラ山麓駅": "Gondola base station"}
HAPPO_FIRST = "兎平"
HAPPO_SKY = {"SUN": "Clear", "CLOUD": "Cloudy", "RAIN": "Rain", "SNOW": "Snow"}  # the page's four symbols


def happo_points(page):
    """Happo's home page -> one row for each measuring point that gives a time, as the page lists them."""
    rows = []
    for box in page.split('<div class="condition-box">')[1:]:
        box = box.split('class="livecam"')[0]
        name = re.search(r'<span class="jp">(.*?)</span>', box, re.S)
        stamp = stamp_in(plain((re.search(r'<div class="update">(.*?)</div>', box, re.S) or [None, ""])[1]))
        if not name or not stamp:
            continue
        name = plain(name.group(1))
        high = re.search(r'<span class="elevation">[^<\d]*([\d,]+)\s*m', box)

        def figure(pattern):
            m = re.search(pattern, box, re.S)
            return int(m.group(1)) if m else None

        sky = re.search(r'<div class="weather">\s*<span class="([^"]*)"', box)
        rows.append({
            "area": HAPPO_POINTS.get(name, name) + (" (%s m)" % high.group(1) if high else ""),
            "weather": HAPPO_SKY.get(sky.group(1).strip(), "") if sky else "",
            "temp_c": figure(r'class="temp">\s*<strong>\s*(-?\d+)\s*</strong>'),
            "depth_cm": figure(r'積雪</span>\s*<strong>\s*(-?\d+)\s*</strong>'),
            "new_cm": figure(r'新雪</span>\s*<strong>\s*(-?\d+)\s*</strong>'),
            "season_cm": None, "snow": "", "time": stamp, "first": name == HAPPO_FIRST,
        })
    return rows


def use_happo_own(r, page, today):
    """Put Happo's own figures into its record if they are newer than the Hakuba Valley report.
    Returns what was done, in words."""
    rows = happo_points(page)
    first = next((x for x in rows if x["first"]), None)
    for x in rows:
        del x["first"]
    if not first or first["depth_cm"] is None:
        raise ValueError("the Usagidaira figures were not found on Happo's own page")
    if first["time"][:10] != today and (r.get("weather_time") or "") >= first["time"]:
        return ("Happo's own page is not today's (%s) and the Hakuba Valley report (%s) is no older: "
                "the Hakuba Valley report is kept" % (first["time"], r["weather_time"]))
    r["hv_weather_time"] = r.get("weather_time")
    r["areas"] = [first] + [x for x in rows if x is not first]
    r["weather_time"] = first["time"]
    r["figures_from"] = HAPPO_HOME
    r["today"] = first["time"][:10] == today
    return "snow and weather taken from Happo's own page (%s)" % first["time"]


# ------------------------------------------------------------------------- the resorts' own run lists
#
# CEO, 2026-12-28: "Shade the runs that the resort has said are open". Each reader below takes one
# resort's own page and returns (the list's time or None, what that time means, rows), a row being
# (the run's name as the resort writes it, state, an English name if the page gives one).
# States: open, part (part open), wait (the resort has not decided, or uses a word this program does
# not know), closed. Nothing here is worked out from the lifts.

RUN_WORD = {"open": "Open", "part": "Part open", "wait": "Not confirmed", "closed": "Closed"}
RUN_ORDER = ["closed", "wait", "part", "open"]  # drawn in this order, so open runs sit on top


def norm(name):
    """A run name with full-width forms folded and spaces dropped; build_resort_maps.py matches on the same."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", name or ""))


def plain(fragment):
    """A piece of a page as text."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\u3000", " ")).strip()


def stamp_in(text):
    """The first date and time in the text, in any of the forms the resorts use -> '2026-12-28 07:20'."""
    m = re.search(r"(\d{4})\s*[/.年-]\s*(\d{1,2})\s*[/.月-]\s*(\d{1,2})\s*日?[T\s]*(\d{1,2}):(\d{2})", text or "")
    return "%04d-%02d-%02d %02d:%02d" % tuple(int(x) for x in m.groups()) if m else None


def run_state(word):
    w = norm(word).lower()
    if "一部" in w or w == "partial":
        return "part"
    if w in ("ng", "close", "closed", "×", "✕", "✖", "x") or re.search(r"不可|閉鎖|クローズ|休|終了", w):
        return "closed"
    if w in ("ok", "open", "○", "◯", "〇") or re.search(r"滑走可|営業中|オープン", w):
        return "open"
    return "wait"


def runs_happo(fetch):
    """Happo-One: the data behind the open/closed map on the resort's lift page (gelandemap.com)."""
    d = json.loads(fetch("https://gelandemap.com/api/public/maps/happo-one/library"))
    word = {"open": "open", "groomed": "open", "ungroomed": "open", "partial": "part", "closed": "closed"}
    rows, newest = [], ""
    for a in d.get("areas", []):
        if a.get("type") == "course" and a.get("name"):
            rows.append((a["name"], word.get(a.get("openStatus"), "wait"), None))
            newest = max(newest, a.get("updatedAt") or "")
    # Each run carries the time it was last changed, in UTC; the newest of them is the list's time.
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d)", newest)
    stamp = (datetime(*[int(x) for x in m.groups()], tzinfo=timezone.utc).astimezone(JST)
             .strftime("%Y-%m-%d %H:%M")) if m else None
    return stamp, "last changed", rows


GORYU_RUNS = "https://www.hakubagoryu.jp/ski/gelande/slope-conditions/"


def runs_goryu(fetch, hakuba47=False):
    """Goryu's slope page lists Goryu's runs and Hakuba 47's, each section with its own time.

    Rows whose name starts with * split a run already listed into shorter stretches; they are left out."""
    rows, stamps = [], []
    for title, updated, body in re.findall(
            r'<h2 class="c-status-table__title">(.*?)</h2>\s*<p class="c-status-table__update">(.*?)</p>'
            r'.*?<table>(.*?)</table>', fetch(GORYU_RUNS), re.S):
        if ("47" in plain(title)) != hakuba47:
            continue
        stamps.append(stamp_in(plain(updated)) or "")
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
            c = [plain(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            if len(c) >= 2 and c[0] and not c[0].startswith("*"):
                rows.append((c[0], run_state(c[1]), None))
    return max(stamps, default="") or None, "updated", rows


def runs_hakuba47(fetch):
    return runs_goryu(fetch, hakuba47=True)


def runs_iwatake(fetch):
    page = fetch("https://iwatake-mountain-resort.com/winter/course_lift")
    rows = []
    for body in re.findall(r'<table class="course"[^>]*>(.*?)</table>', page, re.S):
        for row in re.findall(r"<tr>(.*?)</tr>", body, re.S):
            name = re.search(r'class="course_name">(.*?)</td>', row, re.S)
            state = re.search(r'class="course_state\s*([a-z_]*)"[^>]*>(.*?)</td>', row, re.S)
            if name and state:
                rows.append((plain(name.group(1)), run_state(state.group(1) or plain(state.group(2))), None))
    m = re.search(r'class="course_update_data">([^<]*)', page)
    return stamp_in(m.group(1)) if m else None, "updated", rows


def runs_sanosaka(fetch):
    """Sanosaka's front page. The time printed there is the time the page was opened, so none is used."""
    page = fetch("https://sanosaka.jp/")
    i = page.find("コース営業状況")
    rows = []
    if i >= 0:
        for row in re.findall(r"<tr>(.*?)</tr>", page[i:page.find("</table>", i)], re.S):
            c = [plain(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            if len(c) >= 2 and c[0] and c[0] != "コース名":
                rows.append((c[0], run_state(c[1]), None))
    return None, None, rows


TSUGAIKE_MAP = "https://my.getslopes.com/b1c4c0d2-3bb1-7b0a-73fe-33d86e833874/interactive_map"
TSUGAIKE_LIVE = "https://my.getslopes.com/api/v2/resorts/live?resort=b1c4c0d2-3bb1-7b0a-73fe-33d86e833874"
# The status digits of the Tsugaike map, as its own script reads them: 0, 4, 9 closed; 1, 5, 6 open;
# 7, 8 part open; 2 on hold; 3 scheduled.
TSUGAIKE_CODE = {"0": "closed", "4": "closed", "9": "closed", "1": "open", "5": "open", "6": "open",
                 "7": "part", "8": "part", "2": "wait", "3": "wait"}


def runs_tsugaike(fetch):
    """Tsugaike: the interactive map on the resort's front page (getslopes.com).

    The map page names the runs in order; a short status feed gives one digit for each, in that order.
    A slope drawn in several pieces is one row: open if every piece is, closed if none is, else part open."""
    m = re.search(r'data-page="([^"]*)"', fetch(TSUGAIKE_MAP))
    if not m:
        raise ValueError("the map page carries no run names")
    nav = json.loads(html.unescape(m.group(1)))["props"]["navData"]
    named = sorted((v for v in nav.values() if v.get("dataType") == "runs"), key=lambda v: v["index"])
    feed = fetch(TSUGAIKE_LIVE).split()
    digits = next((x[1:] for x in feed if re.fullmatch(r"r\d+", x)), "")
    if len(digits) != len(named):
        raise ValueError("the status feed has %d runs and the map %d" % (len(digits), len(named)))
    groups = {}
    for v, digit in zip(named, digits):
        p = v.get("properties", {})
        ja = re.sub(r"^\d+\s*", "", (p.get("name_ja") or p.get("name") or "").strip())
        if not ja or ja == "Connector":
            continue
        en = re.sub(r"^\d+\s*", "", (p.get("name_en") or "").strip()) or None
        g = groups.setdefault(norm(ja), {"ja": ja, "en": en, "states": []})
        g["states"].append(TSUGAIKE_CODE.get(digit, "wait"))
    rows = []
    for g in groups.values():
        kinds = set(g["states"])
        state = g["states"][0] if len(kinds) == 1 else ("part" if kinds & {"open", "part"} else "wait")
        rows.append((g["ja"], state, g["en"]))
    t = next((x[1:] for x in feed if re.fullmatch(r"t\d{9,11}", x)), None)
    stamp = datetime.fromtimestamp(int(t), JST).strftime("%Y-%m-%d %H:%M") if t else None
    return stamp, "last changed", rows


def runs_norikura(fetch):
    """Norikura marks each run with a picture: a circle (open), a triangle (not decided) or a cross."""
    page = fetch("https://www.hakunori.com/guide/?id=gelande_info")
    i = page.find("オープン状況")
    rows = []
    if i >= 0:
        for row in re.findall(r"<tr>(.*?)</tr>", page[i:page.find("</table>", i)], re.S):
            name = re.search(r'<td class="first">(.*?)</td>', row, re.S)
            sign = re.search(r"sign_(maru|sankaku|batsu)", row)
            if name and sign:
                rows.append((plain(name.group(1)),
                             {"maru": "open", "sankaku": "wait", "batsu": "closed"}[sign.group(1)], None))
    return None, None, rows


def runs_kashimayari(fetch):
    page = fetch("https://www.kashimayari.net/snow/fields/")
    i = page.find('fields-course-lift-info_name">コース情報')
    if i < 0:
        raise ValueError("no course list on the page")
    j = page.find('fields-course-lift-info_name"', i + 10)
    part = page[i:j if j > 0 else len(page)]
    rows = []
    for name, state in re.findall(r'fields-course-lift-info_table-course">(.*?)</div>\s*'
                                  r'<div class="fields-course-lift-info_table-status">(.*?)</div>', part, re.S):
        if plain(name) and plain(name) != "コース名":
            rows.append((plain(name), run_state(plain(state)), None))
    m = re.search(r'fields-course-lift-info_update-time">([^<]*)', part)
    return stamp_in(m.group(1)) if m else None, "updated", rows


def runs_jiigatake(fetch):
    page = fetch("https://jiigatake.com/gelande/")
    i = page.find("コース一覧")
    rows = []
    if i >= 0:
        for name, state in re.findall(r'm-operation-card__name">(.*?)</p>\s*<p class="m-operation-card__status">'
                                      r'(.*?)</p>', page[i:page.find("</ul>", i)], re.S):
            rows.append((plain(name), run_state(plain(state)), None))
    m = re.search(r'<time datetime="([^"]*)"', page)
    return stamp_in(m.group(1)) if m else None, "updated", rows


# resort -> (the page a person opens to see the same list, the reader). Cortina publishes no run list
# a program can read: on 2026-12-28 its own site was a maintenance notice pointing to Facebook.
RUN_SOURCES = {
    "happo": ("https://www.happo-one.jp/gelande/lift/", runs_happo),
    "hakuba47": (GORYU_RUNS, runs_hakuba47),
    "goryu": (GORYU_RUNS, runs_goryu),
    "iwatake": ("https://iwatake-mountain-resort.com/winter/course_lift", runs_iwatake),
    "sanosaka": ("https://sanosaka.jp/", runs_sanosaka),
    "tsugaike": ("https://www.tsugaike.gr.jp/", runs_tsugaike),
    "norikura": ("https://www.hakunori.com/guide/?id=gelande_info", runs_norikura),
    "kashimayari": ("https://www.kashimayari.net/snow/fields/#course", runs_kashimayari),
    "jiigatake": ("https://jiigatake.com/gelande/", runs_jiigatake),
}

# ------------------------------------------------------------- lift status, from the resorts' own sites
#
# CEO, 2026-12-31: "Why don't you take the new snow from Hackaba Valley and the lift running data from
# their site first? Sometimes resorts will update their own site with a lift opening or closing, but
# not Hackaba Valley site."
# Each reader below takes one resort's own page and returns (the list's time or None, rows), a row being
# (the lift's name as the resort writes it, the resort's word or mark for its state, the resort's note),
# and for the two resorts in PAST_HOURS a fourth item, what the site prints beside the lift (its hours).
# The Hakuba Valley list stays the frame, because its lifts, names and order are what the maps, the
# marks and the key lifts are tied to: use_own_lifts() gives each lift on it the own site's state.
# Not read: Happo, Norikura and Cortina (no lift status found on the last two's sites). Those stay on
# the Hakuba Valley list. Snow, temperature and weather are not touched here.
# Happo, found 2027-01-01: the map on its own lift page (gelandemap.com) keeps a fixed record that marks
# every lift "closed today", last touched on 17 December, and draws the live states over it from a
# feed of the Yukiyama service (gelandemap.com/api/public/external/yukiyama?skiarea=229). The Hakuba
# Valley site's lift table is that same feed: compared lift by lift at 11:30 that day, all 20 lifts had
# the same state and the same note. So nothing is gained by reading Happo's own map, and it is not read.
# The time the Hakuba Valley site prints above its lift table is the morning report's, not the time a
# lift last changed (07:25 that day, with lifts changed at 11:24), so the page does not show it.

# The resorts' words and marks. "shut" is a lift the site only says is not running, without saying
# whether it is preparing or closed for the day (Tsugaike's map).
OWN_WORD = {
    "運行中": "open", "営業中": "open", "○": "open", "◯": "open", "〇": "open", "open": "open",
    "準備中": "standby", "△": "standby", "standby": "standby",
    "待機調査中": "hold", "hold": "hold",
    "運休中": "closed", "運休": "closed", "停止中": "closed", "×": "closed", "✕": "closed", "✖": "closed",
    "営業終了": "hours", "運行終了": "hours", "営業時間外": "hours", "終了": "hours",
    "本日営業終了": "hours", "本日運行終了": "hours",  # "finished for today": Sanosaka in the evening (seen 2027-01-01)
    "shut": "shut",
}
# A lift the resort's own site names differently from the Hakuba Valley site: own name -> Hakuba Valley name.
LIFT_ALIAS = {
    "iwatake": {"沢リフト": "沢"},
    "tsugaike": {"栂第2ペアリフト": "つが第2ペアリフト"},
    "jiigatake": {"トロイカ": "ちびっこトロイカ"},
}
GORYU_LIFTS = "https://www.hakubagoryu.jp/ski/gelande/lift-and-gondola-status/"

# Resorts that leave a lift marked "running" after it has stopped for the day, on their own site and on
# the Hakuba Valley site alike (seen 2027-01-01 at 18:36: Kashimayari's five lifts and four of
# Jiigatake's, with every other resort's day lifts marked outside their hours). CEO, 2027-01-01, asked
# "for Kashimayari and Jiigatake, should the page show their lifts as 'Outside hours' after closing time
# even though their sites still say running? Kashimayari's site gives each lift's hours (for example 9:00
# to 16:00), so I could use those; Jiigatake gives none, so it would need a fixed time such as 17:00":
# "Yes". Jiigatake's own page was then found to print each lift's hours too ("8:30~16:00"), so no fixed
# time is used: for both, a lift shown running is shown outside its hours from the minute the hours
# printed beside it on the resort's own site end, and its note says so. This is the one state the page
# works out and does not read. Nothing is done before the hours begin (the sites' "running" in the early
# morning says the lift is to run that day), nor for a lift with no hours beside it.
# Not yet seen: what either site prints on an evening with night skiing (Jiigatake's first of the season
# is 2 January 2027). If the hours beside the lift stay the day's, its night lift will be shown outside
# hours while it runs.
PAST_HOURS = ("kashimayari", "jiigatake")
HOURS_SPAN = re.compile(r"(\d{1,2})[:：](\d\d)\s*[~〜～\-－–―]\s*(\d{1,2})[:：](\d\d)")


def hours_end(text):
    """'16:00' from '9:00～16:00' (the end of the first span of hours in the text), or None."""
    m = HOURS_SPAN.search(unicodedata.normalize("NFKC", text or ""))
    return "%02d:%s" % (int(m.group(3)), m.group(4)) if m else None


def table_rows(part):
    """The cells of each row of the first table in this piece of a page, as text."""
    return [[plain(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            for row in re.findall(r"<tr.*?</tr>", part, re.S)]


def lifts_goryu(fetch, hakuba47=False):
    """Goryu's lift page lists Goryu's lifts in two sections and Hakuba 47's in a third, each with its time."""
    rows, stamps = [], []
    for title, updated, body in re.findall(
            r'<h2 class="c-status-table__title">(.*?)</h2>\s*<p class="c-status-table__update">(.*?)</p>'
            r'.*?<table>(.*?)</table>', fetch(GORYU_LIFTS), re.S):
        if ("47" in plain(title)) != hakuba47:
            continue
        stamps.append(stamp_in(plain(updated)) or "")
        rows += [(c[0], c[1], c[3] if len(c) > 3 else "") for c in table_rows(body) if len(c) >= 2 and c[0]]
    return max(stamps, default="") or None, rows


def lifts_hakuba47(fetch):
    return lifts_goryu(fetch, hakuba47=True)


def lifts_iwatake(fetch):
    page = fetch("https://iwatake-mountain-resort.com/winter/course_lift")
    rows = []
    for body in re.findall(r'<table class="lift"[^>]*>(.*?)</table>', page, re.S):
        rows += [(c[0], c[1], c[4] if len(c) > 4 else "") for c in table_rows(body) if len(c) >= 2 and c[0]]
    m = re.search(r'class="lift_update_data">([^<]*)', page)
    return stamp_in(m.group(1)) if m else None, rows


def lifts_sanosaka(fetch):
    """Sanosaka's front page. The time printed there is the time the page was opened, so none is used."""
    page = fetch("https://sanosaka.jp/")
    i = page.find("リフト運行情報")
    rows = []
    if i >= 0:
        rows = [(c[0], c[1], c[3] if len(c) > 3 else "") for c in table_rows(page[i:page.find("</table>", i)])
                if len(c) >= 2 and c[0]]
    return None, rows


def lifts_tsugaike(fetch):
    """Tsugaike: the same map and status feed as its runs (runs_tsugaike), one digit for each lift.
    The map's digits do not tell a lift that is preparing from one closed for the day."""
    m = re.search(r'data-page="([^"]*)"', fetch(TSUGAIKE_MAP))
    if not m:
        raise ValueError("the map page carries no lift names")
    nav = json.loads(html.unescape(m.group(1)))["props"]["navData"]
    named = sorted((v for v in nav.values() if v.get("dataType") == "lifts"), key=lambda v: v["index"])
    feed = fetch(TSUGAIKE_LIVE).split()
    digits = next((x[1:] for x in feed if re.fullmatch(r"l\d+", x)), "")
    if len(digits) != len(named):
        raise ValueError("the status feed has %d lifts and the map %d" % (len(digits), len(named)))
    word = {"1": "open", "5": "open", "6": "open", "7": "open", "8": "open", "2": "standby", "3": "standby"}
    rows = []
    for v, digit in zip(named, digits):
        p = v.get("properties", {})
        name = (p.get("name_ja") or p.get("name") or "").strip()
        if name:
            rows.append((name, word.get(digit, "shut"), ""))
    t = next((x[1:] for x in feed if re.fullmatch(r"t\d{9,11}", x)), None)
    return (datetime.fromtimestamp(int(t), JST).strftime("%Y-%m-%d %H:%M") if t else None), rows


def lifts_kashimayari(fetch):
    page = fetch("https://www.kashimayari.net/snow/fields/")
    i = page.find('fields-course-lift-info_name">リフト運行情報')
    if i < 0:
        raise ValueError("no lift list on the page")
    j = page.find('fields-course-lift-info_header"', i)
    part = page[i:j if j > 0 else len(page)]
    rows = []
    for piece in part.split('fields-course-lift-info_table-no">')[1:]:
        name = re.search(r'fields-course-lift-info_table-course">(.*?)</div>', piece, re.S)
        mark = re.search(r'fields-course-lift-info_table-status_\d+">(.*?)</div>', piece, re.S)
        hours = re.search(r'fields-course-lift-info_table-status">(.*?)</div>', piece, re.S)  # "9:00～16:00"
        if name and mark:
            rows.append((plain(name.group(1)), plain(mark.group(1)), "", plain(hours.group(1)) if hours else ""))
    m = re.search(r'fields-course-lift-info_update-time">([^<]*)', part)
    return stamp_in(m.group(1)) if m else None, rows


def lifts_jiigatake(fetch):
    page = fetch("https://jiigatake.com/gelande/")
    i = page.find("リフト一覧")
    rows = []
    if i >= 0:
        # the third line of a lift's card is its hours ("8:30~16:00") or, for a stopped lift, the reason
        rows = [(plain(name), plain(state), "", plain(beside)) for name, state, beside in re.findall(
            r'm-operation-card__name">(.*?)</p>\s*<p class="m-operation-card__status">(.*?)</p>'
            r'(?:\s*<p class="m-operation-card__note">(.*?)</p>)?',
            page[i:page.find("</ul>", i)], re.S)]
    m = re.search(r'<time datetime="([^"]*)"', page)
    return stamp_in(m.group(1)) if m else None, rows


# resort -> (the page a reader can follow, the reader)
OWN_LIFTS = {
    "hakuba47": (GORYU_LIFTS, lifts_hakuba47),
    "goryu": (GORYU_LIFTS, lifts_goryu),
    "iwatake": ("https://iwatake-mountain-resort.com/winter/course_lift", lifts_iwatake),
    "sanosaka": ("https://sanosaka.jp/", lifts_sanosaka),
    "tsugaike": ("https://www.tsugaike.gr.jp/", lifts_tsugaike),
    "kashimayari": ("https://www.kashimayari.net/snow/fields/#lift", lifts_kashimayari),
    "jiigatake": ("https://jiigatake.com/gelande/", lifts_jiigatake),
}


def use_own_lifts(r, stamp, rows, today, link, before=None, at=None):
    """Give each lift on the resort's Hakuba Valley list the state its own site shows. Returns what was
    done, in words. `before` is the resort's record from the last check, if there was one; `at` is the
    time of this check ("18:36"), for the resorts in PAST_HOURS.

    The own site comes first (CEO, 2026-12-31). It is set aside altogether only if it carries a time
    that is not today's and the Hakuba Valley lift report is no older. Lift by lift:
      - the own site says running, preparing, closed or finished for the day: that is the state;
      - it says preparing and the Hakuba Valley site says outside its hours (a night lift in the
        morning): outside its hours, the finer of the two;
      - it only says not running ("shut"): the Hakuba Valley word if that is also a not-running one,
        otherwise closed;
      - it does not list the lift, or uses a word this program does not know: the Hakuba Valley state stays.
    The newer change wins (CEO, 2026-12-31: "Newer change wins is right."). The CEO's reason for the own site was that a resort sometimes changes a
    lift on one site and not the other, and on 31 December that was seen the other way round too
    (Iwatake's View 2: open on the Hakuba Valley site while Iwatake's own page, updated half an hour
    earlier, still said preparing). Neither site gives a time for a single lift, so each lift
    remembers what both sites said at the last check ("own", "hv") and which one it is following
    ("lead"). If only one site has changed its word since then, that site is followed from now on;
    if both or neither have, nothing changes. A lift seen for the first time follows the own site.
    The resort's note replaces the Hakuba Valley note when the own site's state is the one shown and
    differs from the Hakuba Valley one.
    Last, for a resort in PAST_HOURS only: a lift left shown as running, whose hours on the own site
    ended at or before `at`, is shown outside its hours ("past": the time they ended), with a note."""
    if stamp and stamp[:10] != today and (r.get("lift_time") or "") >= stamp:
        return ("its own lift list is not today's (%s) and the Hakuba Valley one (%s) is no older: the "
                "Hakuba Valley list is kept" % (stamp, r.get("lift_time")))
    alias = {norm(k): norm(v) for k, v in LIFT_ALIAS.get(r["key"], {}).items()}
    own = {}
    ends = {}
    for row in rows:
        name, word, note = row[:3]
        if norm(name) == "リフト名":  # a heading row
            continue
        state = OWN_WORD.get(norm(word))
        if not state:
            print("  %s: its own site uses a lift word this program does not know: %s (%s)" % (r["key"], word, name))
            continue
        own[alias.get(norm(name), norm(name))] = (state, note)
        if len(row) > 3 and r["key"] in PAST_HOURS:
            ends[alias.get(norm(name), norm(name))] = hours_end(row[3])
    earlier = {norm(x["name_ja"]): x for x in (before or {}).get("lifts", [])}
    differ, newer, rest, past = [], [], [], []
    for x in r["lifts"]:
        hit = own.get(norm(x["name_ja"]))
        if not hit:
            rest.append(x["name"])
            continue
        said, note = hit
        hv = x["state"]
        lead = "own"
        old = earlier.get(norm(x["name_ja"]))
        if old and "own" in old and "hv" in old:
            lead = old.get("lead") or "own"
            own_moved, hv_moved = old["own"] != said, old["hv"] != hv
            if own_moved != hv_moved:
                lead = "own" if own_moved else "hv"
        x["own"], x["hv"], x["lead"] = said, hv, lead
        state = said
        if said == "shut":
            state = hv if hv != "open" else "closed"
        elif said == "standby" and hv == "hours":
            state = "hours"
        if state == hv:
            if note and not x["note"]:
                x["note"] = note_text(note, "")
        elif lead == "own":
            differ.append("%s %s -> %s" % (x["name_ja"], hv, state))
            x["state"] = state
            x["note"] = note_text(note, "") if note else ""
        else:
            newer.append(x["name"])
        end = ends.get(norm(x["name_ja"]))
        if end and at and at >= end and x["state"] == "open":
            x["state"], x["past"] = "hours", end
            x["note"] = "Hours ended %s (its sites still say running)" % end
            past.append(x["name"])
    if len(rest) == len(r["lifts"]):
        raise ValueError("none of its own lift names matches the Hakuba Valley list")
    r["counts"] = lift_counts(r["lifts"])
    r["lifts_from"], r["own_lift_time"], r["lifts_hv_only"], r["lifts_hv_newer"] = link, stamp, rest, newer
    return "lifts from its own site (%s), %d matched%s%s%s%s" % (
        stamp or "no time given", len(r["lifts"]) - len(rest),
        ", past the hours on its own site, so shown outside hours: %s" % ", ".join(past) if past else "",
        ", shown differently from the Hakuba Valley list: %s" % "; ".join(differ) if differ else "",
        ", the Hakuba Valley site's newer change kept for: %s" % ", ".join(newer) if newer else "",
        ", not on its own list: %s" % ", ".join(rest) if rest else "")


# English for the run names, written by hand on 2026-12-28. A name not here is shown as the resort writes it.
RUN_EN = {norm(k): v for k, v in {
    # Happo-One
    "リーゼングラートコース": "Riesen Grat", "黒菱ゲレンデ": "Kurobishi", "裏黒コース 上部": "Urakuro upper",
    "裏黒コース 下部": "Urakuro lower", "兎平ゲレンデ": "Usagidaira", "展望コース": "Tenbo",
    "スカイラインコース": "Skyline", "おむすびコース": "Omusubi", "北尾根の平": "Kitaone-no-taira",
    "HAPPO PARKS": "Happo Parks", "北尾根急斜面 上段": "Kitaone steep, upper", "北尾根急斜面 中段": "Kitaone steep, middle",
    "北尾根急斜面 下段": "Kitaone steep, lower", "北尾根林道": "Kitaone forest road", "北尾根新コース": "Kitaone new course",
    "咲花ゲレンデ": "Sakka", "たてっこ": "Tatekko", "パノラマコース": "Panorama", "パノラマ林道": "Panorama forest road",
    "咲花ウェーブ": "Sakka Wave", "国際急斜面": "Kokusai steep", "国際トラバース": "Kokusai traverse",
    "国際 下部": "Kokusai lower", "セントラルコース": "Central", "白樺ゲレンデ北": "Shirakaba north",
    "白樺ゲレンデ南": "Shirakaba south", "白樺中央下部": "Shirakaba centre, lower",
    "リーゼンスラロームコース": "Riesen Slalom", "ウスバ迂回路": "Usuba detour", "ウスバ下部": "Usuba lower",
    "名木山ゲレンデ壁": "Nakiyama wall", "名木山正面": "Nakiyama front", "パブリックコース上部": "Public course, upper",
    "パブリックコース": "Public course", "なきやまスノーランド": "Nakiyama Snow Land", "ソデグロ": "Sodeguro",
    "うさぎ平バニーエリア": "Usagidaira Bunny Area", "バレー前": "Valley-mae",
    # Goryu
    "グランプリコース": "Grand Prix", "スーパーコース": "Super", "テクニカルコース": "Technical",
    "チャンピオンダイナミックコース": "Champion Dynamic", "チャンピオンエキスパートコース": "Champion Expert",
    "ウッディーコース": "Woody", "とおみゲレンデ": "Toomi slope", "とおみゲレンデ（早朝営業）": "Toomi slope, early morning",
    "とおみゲレンデ（ナイター営業）": "Toomi slope, night", "とおみゲレンデ（上部）": "Toomi slope, upper",
    "非圧雪ツリーエリア": "Ungroomed tree area", "ソフトクリームコース": "Soft Cream", "メリーランドコース": "Merry Land",
    "パウダースノーコース": "Powder Snow", "サニーウェイコース": "Sunny Way", "スノーダイビングコース": "Snow Diving",
    "アドベンチャーコース": "Adventure", "[THE BEGINNERS] デビューエリア": "The Beginners: debut area",
    "[THE BEGINNERS] フレンドリーパーク": "The Beginners: Friendly Park",
    "[THE BEGINNERS] アドベンチャーツリーラン": "The Beginners: Adventure Tree Run",
    "[THE BEGINNERS]ステップアップテレイン": "The Beginners: step-up terrain",
    "[THE BEGINNERS] アクティビティエリア": "The Beginners: activity area",
    # Hakuba 47 (its numbered routes are handled in run_name)
    "フリーダムコース": "Freedom course", "Tree Riding Zone かもしかエリア（上部）": "Tree Riding Zone, Kamoshika (upper)",
    "Tree Riding Zone おさるエリア（下部）": "Tree Riding Zone, Osaru (lower)",
    # Iwatake
    "ノースゲレンデ": "North", "イーストゲレンデ": "East", "サウス / Five Side": "South / Five Side",
    "Hikage / 沢": "Hikage / Sawa", "サニーバレーコース": "Sunny Valley",
    "山麓エリア(かもしか・こめつが)": "Base area (Kamoshika, Kometsuga)", "ホワイトリボンコース": "White Ribbon",
    "クロスカントリーコース": "Cross-country course",
    # Sanosaka
    "パラダイスダウンヒル": "Paradise Downhill", "パラダイス": "Paradise", "カービングゲレンデ": "Carving slope",
    "レイクダウン": "Lake Down", "レイクビュー": "Lake View", "ニューパラダイス": "New Paradise", "カルメン": "Carmen",
    "レイクダウンアクセス": "Lake Down access", "パラダイスアクセス": "Paradise access",
    "貸切ポールバーン": "Race-training slope (private hire)",
    # Tsugaike (most names come in English from the resort's own map)
    "TSUGAPOW DBD パウダーエリア": "Tsugapow DBD powder area", "かねなる グランスノーパーク": "Kanenaru Gransnow Park",
    "キッズツリーランエリア": "Kids' tree run area", "キッズパーク": "Kids' Park", "林道コース": "Forest road course",
    # Norikura
    "はくのりファミリーコース": "Hakunori Family", "カモシカコース": "Kamoshika", "ハイウェイコース": "Highway",
    "スネークコース": "Snake", "エキスパートコース": "Expert", "若栗中央ゲレンデ": "Wakaguri Central",
    "ラビットコース": "Rabbit", "若栗林間コース": "Wakaguri Forest", "里見若栗アクセスライン": "Satomi to Wakaguri access line",
    "里見中央ゲレンデ": "Satomi Central", "里見尾根コース": "Satomi Ridge", "はくのりクロスコース": "Hakunori Cross course",
    "モーグルコース": "Mogul course", "ちびっこ広場": "Children's area", "スカイビューコース": "Sky View",
    # Kashimayari
    "コース1：遠見グランドビューA": "1A Toomi Grand View A", "コース1：遠見グランドビューB・C": "1B, 1C Toomi Grand View B and C",
    "コース2：黒沢ゲレンデ": "2 Kurosawa slope", "鹿島槍林道コース": "3 Kashimayari forest road",
    "コース5-A": "5A", "コース5-B": "5B", "コース5-C": "5C", "一本ブナダウンヒルコース": "6 Ipponbuna Downhill",
    "コース7：丸山ゲレンデ": "7 Maruyama slope", "丸山バイパス A": "9 Maruyama Bypass A",
    "中綱スーパー林道コース": "11 Nakatsuna Super forest road", "ロングダウンヒルコース・4100": "Long Downhill 4100 (1C, 9 and 11)",
    # Jiigatake
    "エコーゲレンデ": "Echo slope", "かもしかコース": "Kamoshika", "林間（スノードッグラン）コース": "Forest course (snow dog run)",
    "雷鳥コース": "Raicho", "ポルルコース": "Poruru",
}.items()}


def run_name(ja, given=None):
    if given and not JAPANESE.search(given):
        return given
    k = norm(ja)
    if k in RUN_EN:
        return RUN_EN[k]
    m = re.fullmatch(r"(R-\d)(上部|中部|下部)?\(ルート\d(?:上部|中部|下部)?\)", k)  # Hakuba 47: R-1上部（ルート1上部）
    if m:
        return m.group(1) + {"上部": " upper", "中部": " middle", "下部": " lower", None: ""}[m.group(2)]
    return ja


def run_list(key, fetch):
    """One resort's own run list, as it goes into resorts.json. Raises if the list cannot be read."""
    link, reader = RUN_SOURCES[key]
    stamp, kind, rows = reader(fetch)
    if not rows:
        raise ValueError("no runs found on the resort's page")
    return {"link": link, "stamp": stamp, "stamp_kind": kind if stamp else None,
            "items": [{"name": run_name(ja, en), "name_ja": ja, "state": state} for ja, state, en in rows]}


def saved_name(url):
    """The file a run-list page is kept under in a folder of saved pages (for testing)."""
    return "runs_%s.txt" % re.sub(r"[^a-z0-9]+", "_", url.lower().split("://", 1)[-1]).strip("_")[:90]


def in_season(day):
    """1 December to 7 May, both included (CEO, 2026-12-28)."""
    return (day.month, day.day) >= (12, 1) or (day.month, day.day) <= (5, 7)


def collect(saved=None, previous=None):
    now = datetime.now(JST)
    today = now.strftime("%Y-%m-%d")
    previous = {r["key"]: r for r in (previous or {}).get("resorts", []) if r.get("ok")}
    resorts = []
    live = []  # the resorts whose pages were actually read on this run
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
            live.append(key)
            if key == "happo":
                try:
                    own = ((saved / "happo_home.html").read_text(encoding="utf-8", errors="replace")
                           if saved else get(HAPPO_HOME))
                    print("  happo: %s" % use_happo_own(resorts[-1], own, today))
                except Exception as e:  # the Hakuba Valley figures stay as they are
                    print("  happo: its own page was not used (%s: %s)" % (type(e).__name__, e))
        except Exception as e:
            if key in previous:  # keep the last report read; its own time shows how old it is
                kept = dict(previous[key])
                kept["today"] = (kept.get("weather_time") or kept.get("lift_time") or "")[:10] == today
                kept["kept"] = True  # the card says its lift status is from an earlier check
                resorts.append(kept)
                print("  kept the last report for %s (%s: %s)" % (key, type(e).__name__, e))
                continue
            resorts.append({"key": key, "name": name, "name_ja": name_ja, "town": town, "site": site,
                            "source": "%s/weather/detail_%s/" % (BASE, key), "ok": False,
                            "error": "%s: %s" % (type(e).__name__, e)})

    # The run lists, from the resorts' own sites. One that cannot be read keeps the list read last time.
    pages = {}

    def fetch(url):
        if url not in pages:
            try:
                pages[url] = ((saved / saved_name(url)).read_text(encoding="utf-8", errors="replace")
                              if saved else get(url))
            except Exception as e:  # remembered, so a page two resorts share is not tried twice
                pages[url] = e
        if isinstance(pages[url], Exception):
            raise pages[url]
        return pages[url]

    for r in resorts:
        if not r["ok"]:
            continue
        if r["key"] not in RUN_SOURCES:
            r["runs"] = None
            continue
        try:
            r["runs"] = run_list(r["key"], fetch)
        except Exception as e:
            r["runs"] = previous.get(r["key"], {}).get("runs")
            print("  %s for %s (%s: %s)" % ("kept the last run list" if r["runs"] else "no run list",
                                           r["key"], type(e).__name__, e))

    # Lift status, from the resorts' own sites first (use_own_lifts). A resort kept from the last run
    # already carries it. If the own site cannot be read the Hakuba Valley list stays as it is.
    for r in resorts:
        if not r["ok"] or r["key"] not in live or r["key"] not in OWN_LIFTS:
            continue
        link, reader = OWN_LIFTS[r["key"]]
        try:
            stamp, rows = reader(fetch)
            print("  %s: %s" % (r["key"], use_own_lifts(r, stamp, rows, today, link, previous.get(r["key"]),
                                                          now.strftime("%H:%M"))))
        except Exception as e:
            print("  %s: its own lift list was not used (%s: %s)" % (r["key"], type(e).__name__, e))
    return {"collected": now.strftime("%Y-%m-%d %H:%M"), "resorts": resorts}, live


# ------------------------------------------------------------------------ key lifts, the day before
#
# CEO, 2026-12-30: "on the resort reports can you mention if key lifts didn't open at all the day
# before - these are Cortina 4 and 5, Norikura 10 and 11, Tsugaike Tsuga 2, Happo Alpen and Skyline,
# Goryu/47 Line C, Goryu Gondola."
#
# resort -> [(a piece of the lift's Japanese name on the Hakuba Valley site, what the page calls it)].
# Line C is Hakuba 47's lift and is on Hakuba 47's card; the gondola is Goryu's (its "Telecabin").
KEY_LIFTS = {
    "happo": [("アルペンクワッド", "Alpen"), ("スカイライン第2ペア", "Skyline")],
    "hakuba47": [("Line-C", "Line C")],
    "goryu": [("テレキャビン", "Gondola")],
    "tsugaike": [("つが第2ペア", "Tsuga 2")],
    "norikura": [("アルプス第10ペア", "Lift 10"), ("アルプス第11ペア", "Lift 11")],
    "cortina": [("コルチナ第4ペア", "Lift 4"), ("コルチナ第5ペア", "Lift 5")],
}
KEY_DAYS_KEPT = 10
# "Not seen running" is said only if a check fell inside these hours, when a lift that is going to
# run that day is normally running.
MIDDAY = ("10:00", "15:00")


def key_states(r):
    """{the page's name for a key lift: (its status, its note)} as this resort's report has them now."""
    out = {}
    for piece, label in KEY_LIFTS.get(r["key"], []):
        for x in r.get("lifts", []):
            if norm(piece) in norm(x["name_ja"]):
                out[label] = (x["state"], x.get("note") or "")
                break
    return out


def load_days(folder):
    try:
        days = json.loads((folder / "lift-days.json").read_text(encoding="utf-8")).get("days")
        return days if isinstance(days, dict) else {}
    except (OSError, ValueError):
        return {}


def record_key_lifts(folder, data, live, stamp):
    """Add this check to lift-days.json: for each resort read on this run, each key lift's status.

    A check is [time, {lift: status}] or [time, {lift: status}, {lift: note}] (the resort's note on a lift
    that is closed, on hold or preparing).
    A resort whose page could not be read on this run adds nothing. The last ten days are kept."""
    days = load_days(folder)
    day, at = stamp[:10], stamp[11:16]
    for r in data["resorts"]:
        if not r.get("ok") or r["key"] not in live or r["key"] not in KEY_LIFTS:
            continue
        seen = key_states(r)
        for _, label in KEY_LIFTS[r["key"]]:
            if label not in seen:
                print("  key lift %s is not in %s's report: its name there may have changed" % (label, r["key"]))
        if not seen:
            continue
        checks = days.setdefault(day, {}).setdefault(r["key"], [])
        if checks and checks[-1][0] >= at:
            continue  # this minute is already written down
        check = [at, {label: state for label, (state, _) in seen.items()}]
        notes = {label: note for label, (state, note) in seen.items() if note and state in ("closed", "hold", "standby")}
        if notes:
            check.append(notes)
        checks.append(check)
    for old in sorted(days)[:-KEY_DAYS_KEPT]:
        del days[old]
    # one check to a line, so the file reads as a list
    out = ['{', ' "about": "What each check of the resorts\' reports saw of the key lifts, by day (Japan time). '
           'Written by fetch_resort_reports.py; the last %d days.",' % KEY_DAYS_KEPT, ' "days": {']
    for d, day_name in enumerate(sorted(days)):
        out.append('  %s: {' % json.dumps(day_name))
        keys = [k for k in KEY_LIFTS if k in days[day_name]]
        for n, key in enumerate(keys):
            out.append('   %s: [' % json.dumps(key))
            rows = days[day_name][key]
            for i, row in enumerate(rows):
                out.append('    %s%s' % (json.dumps(row, ensure_ascii=False), "," if i < len(rows) - 1 else ""))
            out.append('   ]%s' % ("," if n < len(keys) - 1 else ""))
        out.append('  }%s' % ("," if d < len(days) - 1 else ""))
    out += [' }', '}']
    text = "\n".join(out) + "\n"
    json.loads(text)  # never write a file that cannot be read back
    (folder / "lift-days.json").write_text(text, encoding="utf-8")
    return days


def key_lift_day(days, day, key):
    """What the checks made on one day saw of one resort's key lifts.

    -> None if the resort has no key lifts, else {"labels", "checks" (their times), "midday" (was any
    check inside MIDDAY), "lifts": [(label, time it was first seen running or None, how many checks saw
    it, the last note while not running)]}."""
    if key not in KEY_LIFTS:
        return None
    labels = [label for _, label in KEY_LIFTS[key]]
    checks = (days or {}).get(day, {}).get(key, [])
    times = [c[0] for c in checks]
    lifts = []
    for label in labels:
        seen = [(c[0], c[1][label]) for c in checks if label in c[1]]
        ran = next((t for t, state in seen if state == "open"), None)
        note = ""
        for c in checks:
            if len(c) > 2 and c[2].get(label):
                note = c[2][label]
        lifts.append((label, ran, len(seen), note))
    return {"labels": labels, "checks": times, "midday": any(MIDDAY[0] <= t <= MIDDAY[1] for t in times),
            "lifts": lifts}


def and_list(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def yesterday_lines(days, today, key):
    """(the line for the front of the card or "", the line for inside it or "") about the key lifts on
    the day before `today`. Inside the card there is a line only when there is something to say: a key
    lift not seen running or not in the report, or too few checks to tell."""
    day = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=1))
    k = key_lift_day(days, day.strftime("%Y-%m-%d"), key)
    if not k:
        return "", ""
    name = "%s %d %s" % (day.strftime("%a"), day.day, day.strftime("%b"))
    lifts = "lift" if len(k["labels"]) == 1 else "lifts"
    if not k["checks"]:
        return "", "Key %s (%s) on %s: no check was made, so not known." % (lifts, esc(and_list(k["labels"])), name)
    n = len(k["checks"])
    if not k["midday"]:
        return "", ("Key %s (%s) on %s: no check between %s and %s, so not known."
                    % (lifts, esc(and_list(k["labels"])), name, MIDDAY[0], MIDDAY[1]))
    not_seen = [label for label, ran, seen, _ in k["lifts"] if seen and not ran]
    bits = []
    for label, ran, seen, note in k["lifts"]:
        if not seen:
            bits.append("%s not in the report" % esc(label))
        elif ran:
            bits.append("%s ran" % esc(label))
        else:
            bits.append("%s not seen running%s" % (esc(label), " (%s)" % esc(note) if note else ""))
    inside = ""
    if any(not (seen and ran) for _, ran, seen, _ in k["lifts"]):
        inside = "Key %s on %s, %s: %s." % (lifts, name, "%d checks" % n if n > 1 else "one check", " · ".join(bits))
    front = ""
    if not_seen:
        front = ('<span class="yest">Not seen running <span class="yd" data-day="%s">on %s</span>: <b>%s</b></span>'
                 % (day.strftime("%Y-%m-%d"), name, esc(and_list(not_seen))))
    return front, inside


# ----------------------------------------------------------------------------------------- the page

# The switch at the top of every page of the site; the snow forecast page (index.html) carries the same.
PAGES = [("./", "Snow forecast"), ("resorts.html", "Resorts Live"), ("webcams.html", "Webcams")]


def nav(current):
    return ('<nav class="toggles" aria-label="Pages"><div class="seg">%s</div></nav>' % "".join(
        '<a class="toggle" href="%s"%s>%s</a>' % (href, ' aria-current="page"' if href == current else "", label)
        for href, label in PAGES))


def esc(x):
    return html.escape(str(x), quote=True)


def show(n, unit=""):
    return "–" if n is None else "%s%s" % (n, unit)


def full_time(stamp):
    """'2026-12-28 07:08' -> '28 Dec 07:08'. The date is always written, because the page is also read on
    later days; the reader's browser turns it into "today" or "yesterday" (TIME_SCRIPT)."""
    if not stamp:
        return "no time given"
    d = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
    return "%d %s" % (d.day, d.strftime("%b %H:%M"))


def tm(stamp, pre="", hide_today=False):
    """A time on the page, with the words that go before it. TIME_SCRIPT rewrites it for the day the page
    is read on, marks it if it is not that day's, and hides it if it is and hide_today is set."""
    lead = pre + " " if pre else ""
    if not stamp:
        return esc(lead + "no time given")
    return '<span class="tm" data-t="%s"%s%s>%s</span>' % (
        esc(stamp), ' data-pre="%s"' % esc(pre) if pre else "", ' data-today="hide"' if hide_today else "",
        esc(lead + full_time(stamp)))


CSS = """
/* The same look as the Happo One snow forecast page (index.html in the same repository):
   "Glacier Night", deep blue-black, ice-blue accent, big numbers. Dark only, as that page is.
   Layout: a page switch, the date line, then one card per resort; tap a card for its lifts. */
:root{
  color-scheme:dark;
  --page:#060b16; --surface:#0d1626; --ink:#eef4ff; --ink-2:#93a3bd; --ink-3:#647592;
  --grid:#18243a; --axis:#2e3d58; --line:#1a2740;
  --s1:#5cc8ff; --s2:#ff9150; --link:#7fd4ff;
  --open:#4fd08a; --standby:#f5b83d; --hold:#ff7d3b; --hours:#7f9cc4; --closed:#44536e;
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
.dot.hold,.bar .hold{background:var(--hold)}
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
.name{grid-column:1/-1}
.when{grid-column:1/-1;font-size:12.5px;color:var(--ink-2);margin-top:-3px}
.when.stale,.tm.late,.chk.late{color:var(--s2);font-weight:650}
details.old .fig b{opacity:.5}
header p.late{margin-top:6px;padding:10px 12px;border-radius:var(--r-small);background:rgba(255,145,80,.12);
  color:#ffb489;font-size:14px}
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
.body{border-top:1px solid var(--line);padding:12px 18px 16px;display:flex;flex-direction:column;gap:10px}
.areas{font-size:12.5px;color:var(--ink-2)}
.areas a{color:var(--link)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
td{padding:7px 0;border-bottom:1px solid var(--grid);vertical-align:top}
tr:last-child td{border-bottom:0}
td.st{white-space:nowrap;text-align:right;padding-left:12px;color:var(--ink-2);font-size:12.5px}
td .ja{display:block;font-size:11px;color:var(--ink-3)}
td .note{display:block;font-size:12px;color:var(--ink-2)}
tr.closed td:first-child{color:var(--ink-2)}
.links{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:12.5px}
/* the resort's outline map: each lift in its status colour, marked with its own number; the runs the
   resort's own list says are open in bright blue, every other run faint */
.map{display:block;width:100%;max-width:440px;height:auto;margin:0 auto;background:rgba(0,0,0,.25);
  border-radius:16px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.06)}
.map .runs{fill:none;stroke:#93a3bd;stroke-opacity:.34;stroke-width:1.2;stroke-linejoin:round;stroke-linecap:round}
.map .rn{fill:none;stroke-linejoin:round;stroke-linecap:round;stroke:#93a3bd;stroke-opacity:.34;stroke-width:1.2}
.map .rn.open{stroke:var(--s1);stroke-opacity:.95;stroke-width:2.4}
.map .rn.part{stroke:var(--s1);stroke-opacity:.9;stroke-width:2.2;stroke-dasharray:5 4}
.map .lf{fill:none;stroke-linecap:round;stroke-width:3.6}
.map .lf.open{stroke:var(--open)} .map .lf.standby{stroke:var(--standby)} .map .lf.hours{stroke:var(--hours)}
.map .lf.closed{stroke:#61728f;stroke-width:2;stroke-dasharray:.1 5}
.map .lf.hold{stroke:var(--hold);stroke-width:3;stroke-dasharray:5 7} .map .tp.hold{fill:var(--hold)}
.map .tp.open{fill:var(--open)} .map .tp.standby{fill:var(--standby)} .map .tp.hours{fill:var(--hours)}
.map .tp.closed{fill:#61728f}
.map text{font-family:var(--font);font-variant-numeric:tabular-nums}
.map .ln{font-size:10.5px;font-weight:750;fill:#fff;text-anchor:middle;dominant-baseline:central;
  paint-order:stroke;stroke:#0a1322;stroke-width:3.2px;stroke-linejoin:round}
.map .ln.closed{fill:#a9b7cf;font-weight:600}
.map .ln.w{font-size:9.5px;letter-spacing:-.02em}
.map .nth{fill:#93a3bd}
.map .nth text{font-size:9px;font-weight:700;text-anchor:middle}
.mapnote{font-size:12px;line-height:1.5;color:var(--ink-2)}
.mapnote .sw{display:inline-block;width:18px;height:0;border-top:3px solid var(--s1);vertical-align:middle;margin:0 5px 0 1px}
.mapnote .sw.part{border-top-style:dashed}
/* the resort's own run list, in words */
.runsaid{font-size:13px;line-height:1.55;color:#c3d0e6;display:flex;flex-direction:column;gap:5px}
.runsaid .head{font-size:12px;color:var(--ink-2)}
.runsaid .head b{color:var(--ink);font-weight:700}
.runsaid .late{color:var(--s2);font-weight:650}
.runsaid p{margin:0}
.runsaid .rs{font-weight:700;margin-right:6px;white-space:nowrap}
.runsaid .rs.open,.runsaid .rs.part{color:var(--s1)} .runsaid .rs.wait{color:var(--standby)}
.runsaid .rs.closed{color:var(--ink-2)}
.runsaid p.closed{color:var(--ink-2);font-size:12.5px}
.tally .runs b{color:var(--s1);font-weight:700}
/* fresh snow at the two weather stations: one bar per period, both stations on one scale */
.stations{background:linear-gradient(180deg,rgba(23,38,64,.9),rgba(13,22,38,.95));border-radius:var(--r-card);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);padding:16px 18px 14px;display:flex;flex-direction:column;gap:12px}
.stations h2{margin:0;color:var(--ink-2)}
.sttemp{font-size:12.5px;color:#c3d0e6;font-variant-numeric:tabular-nums}
.sttemp b{font-size:20px;font-weight:800;color:#fff;letter-spacing:-.02em;margin:0 3px 0 5px}
/* a row for each station, a column for each period: figures only */
.sttab{display:flex;flex-direction:column;gap:3px;max-width:520px;font-variant-numeric:tabular-nums}
.sth,.stn{display:grid;grid-template-columns:minmax(0,1fr) repeat(4,32px) 44px;gap:0 4px;align-items:baseline}
.sth{font-size:11.5px;color:var(--ink-2)}
.sth span,.stn b{text-align:right;white-space:nowrap}
.sth .sto{text-align:left;overflow:hidden;text-overflow:ellipsis}
.stn .sname{font-size:15px;font-weight:800;letter-spacing:-.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stn .sname small{font-weight:400;font-size:11.5px;color:var(--ink-2);margin-left:6px;letter-spacing:0}
.stn b{font-size:15px;font-weight:700;color:var(--ink)}
.stn.off b{color:var(--ink-3)}
@media(max-width:380px){.stn .sname small{display:none}}
.stnote{font-size:12px;line-height:1.5;color:var(--ink-2)}
/* snow each hour at the two stations: a row of thin columns for each station, both on one scale */
.sthours{display:flex;flex-direction:column;gap:4px}
.sthours[hidden]{display:none}
.sthours svg{display:block;overflow:visible}
.sthours text{font-family:var(--font);font-variant-numeric:tabular-nums}
.sthours .hn{font-size:12px;font-weight:700;fill:var(--ink)}
.sthours .ht{font-size:10px;fill:var(--ink-2)}
.sthours .hv{font-size:10.5px;font-weight:700;fill:var(--ink)}
.sthours .hg{stroke:rgba(255,255,255,.09);stroke-width:1}
.sthours .hb{stroke:var(--axis);stroke-width:1}
.sthours .hbar{fill:var(--s1)}
.sthours .hsel{fill:rgba(255,255,255,.08)}
.sthours .htl{fill:none;stroke:#ff8a70;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.sthours .hz{stroke:rgba(255,255,255,.4);stroke-width:1;stroke-dasharray:3 3}
.sthours .hh{cursor:pointer}
.sthours .hread{font-size:12.5px;color:#c3d0e6;font-variant-numeric:tabular-nums;min-height:19px}
.sthours .hread b{color:#fff;font-weight:700}
/* the notes at the foot, closed until asked for */
footer details{background:none;box-shadow:none;border-radius:0;overflow:visible}
footer summary{display:block;padding:0;color:var(--link)}
footer .ab{display:flex;flex-direction:column;gap:8px;margin-top:8px}
/* the key lifts the day before, and the avalanche network's rating */
.yest{grid-column:1/-1;font-size:13px;color:#ffcf8a}
.yest b{color:#fff;font-weight:700}
.jan{background:linear-gradient(180deg,rgba(23,38,64,.9),rgba(13,22,38,.95));border-radius:var(--r-card);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.06);padding:14px 18px 16px;font-size:13px;line-height:1.35;color:#e3ebf8}
.jan .jh{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.jan h2{margin:0;min-width:0}
.jan a{white-space:nowrap;font-size:12.5px;flex:none}
.jan .jw{margin:5px 0 10px}
.jan .jw.late{color:var(--s2);font-weight:650}
.jan .jg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;max-width:420px}
.jan .jk{display:block;font-size:11.5px;color:var(--ink-2);white-space:nowrap;margin:0 0 3px 2px}
.jan .jv{display:block;border-radius:var(--r-small);padding:5px 3px;text-align:center;font-weight:700;
  font-size:clamp(11.5px,3.3vw,13px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;
  border:1px solid rgba(255,255,255,.22)}
.jan .jv.none{border-style:dashed;color:var(--ink-2);font-weight:400}
.jan .m{color:var(--ink-2)}
td .no{display:inline-block;min-width:31px;margin-right:6px;font-size:11.5px;font-weight:700;color:var(--ink-2);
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
  .stations{padding:14px 14px 12px}
  .jan{padding:14px 14px 14px}
  .fig b{font-size:26px}
}
@media(max-width:380px){nav .toggle{font-size:12px;padding:8px 2px}}
"""


# Runs in the reader's browser each time the page is opened: the Japan Avalanche Network's most recent
# Hakuba rating, from jan.json beside the page (fetch_jan.py writes it), with the day and time the
# network issued it (CEO, 2026-12-30: "We also need the most recent JAN data with the date"). Shown
# however old it is, because it carries its date; one that is not today's is marked. The colours are
# the network's own five levels, as on the snow forecast page. Laid out as a small card (CEO, 2026-12-30:
# "Tidy up the JAN avalanche report zone please. Looks messy now"): the heading with the link to the
# bulletin, when it was issued, then one box for each height band, each label above its own rating.
JAN_SCRIPT = r"""
(function () {
  var box = document.getElementById('jan');
  if (!box || !window.fetch) { return; }
  var LV = { Low: 1, Moderate: 2, Considerable: 3, High: 4, Extreme: 5 };
  var COL = [null, ['#50b848', '#000'], ['#fff200', '#000'], ['#f7941e', '#000'], ['#ed1c24', '#fff'], ['#231f20', '#fff']];
  var DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }
  function band(name, word) {
    var v = LV[word];
    return '<div><span class="jk">' + name + '</span>' +
      (v ? '<span class="jv" style="background:' + COL[v][0] + ';color:' + COL[v][1] + '">' + v + ' ' + esc(word) + '</span>'
         : '<span class="jv none">no rating</span>') + '</div>';
  }
  fetch('jan.json', { cache: 'no-store' }).then(function (r) {
    if (!r.ok) { throw new Error('jan'); }
    return r.json();
  }).then(function (j) {
    var m = /^(\d{4})-(\d\d)-(\d\d)T(\d\d:\d\d)/.exec(j.issued || '');
    if (!m) { return; }
    var d = new Date(Date.UTC(+m[1], m[2] - 1, +m[3]));
    var now = new Date(Date.now() + 9 * 3600e3);  // Japan clock time, whatever the phone is set to
    var today = now.getUTCFullYear() === +m[1] && now.getUTCMonth() === m[2] - 1 && now.getUTCDate() === +m[3];
    var when = DOW[d.getUTCDay()] + ' ' + d.getUTCDate() + ' ' + MON[d.getUTCMonth()] + ' ' + m[1] + ', ' + m[4];
    var link = /^https:\/\/([a-z0-9-]+\.)*nadare\.jp\//.test(j.url || '') ? j.url : 'https://nadare.jp/';
    box.innerHTML = '<div class="jh"><h2>Japan Avalanche Network, Hakuba</h2><a href="' + esc(link) +
      '" target="_blank" rel="noopener" aria-label="Read the bulletin at nadare.jp">Bulletin ›</a></div>' +
      (today ? '<div class="jw">Issued today, ' + when + '</div>'
             : '<div class="jw late">Most recent rating, issued ' + when + ' (not today’s)</div>') +
      '<div class="jg">' + band('Alpine', j.alpine) + band('Treeline', j.treeline) +
      band('Below treeline', j.below_treeline) + '</div>';
  }).then(null, function () {});
})();
"""


# CEO, 2026-12-31: "I think it should be clearer about when the fresh snow depth and information is
# actually from, as in if it's from yesterday and not up to date. Also the time where it says updated,
# is that when the web page is updated, this one, or when the resorts web page was updated, or it
# doesn't really make sense at the moment."
# The page is built when a report changes, but it is read later, sometimes the next morning before the
# first check of the day. So the page is written with full dates, and this script, run in the reader's
# browser, words every time for the day it is read on (Japan time, whatever the phone is set to):
#   - each card: "Report: today 07:02", or in orange "yesterday 19:08", and the card is marked
#     old (its figures dimmed) when the report is not today's;
#   - the line under the title: when this page last checked the reports. Every check is written to
#     lift-days.json, changed report or not, so the newest check is read from there; if that fails the
#     time of the last change (data-collected) is used. If there has been no check today the line says so;
#   - the run lists' times, and the day "Not seen running" is about.
#
# CEO, 2027-01-01, with a screenshot of the Happo card (12 lifts running) beside Happo's own lift map
# (most upper lifts stopped for wind): "Look at the difference between what our weather widget is
# showing and Hapo's actual open lifts. Completely different." The published page had shown 7 running
# since the 10:59 check, so the copy on the phone was an older one: a page left open, or brought back
# by the phone, went on showing what it was loaded with. So the page now looks for a newer check
# itself: when it is opened, when it comes back into view, and every three minutes while it is in
# view (never more than once a minute). lift-days.json gives the time of the newest check, for the
# line under the title and each card's "when this page last checked"; resorts.json gives the time the
# reports last changed, and if that is later than this copy's the page reloads itself and opens again
# the cards that were open. It reloads once for any one change, so a copy that cannot be renewed does
# not go round in a loop.
TIME_SCRIPT = r"""
(function () {
  var DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var lastCheck = null;  // the newest check in lift-days.json, once it has been read
  function parse(s) {  // '2026-12-30 07:02' or '2026-12-30' -> the day's number, its date and the time
    var m = /^(\d{4})-(\d\d)-(\d\d)(?: (\d\d:\d\d))?/.exec(s || '');
    if (!m) { return null; }
    var d = Date.UTC(+m[1], m[2] - 1, +m[3]);
    return { n: Math.round(d / 864e5), d: new Date(d), at: m[4] || '' };
  }
  function shortDay(p) { return DOW[p.d.getUTCDay()] + ' ' + p.d.getUTCDate() + ' ' + MON[p.d.getUTCMonth()]; }
  function words(p, t) {
    var back = t - p.n;
    return (back === 0 ? 'today' : back === 1 ? 'yesterday' : shortDay(p)) + (p.at ? ' ' + p.at : '');
  }
  function draw() {
    var t = Math.floor((Date.now() + 9 * 3600e3) / 864e5);  // today's number by the Japan clock
    var head = document.getElementById('asof');
    var seen = head ? parse(head.getAttribute('data-collected')) : null;
    if (lastCheck && (!seen || lastCheck.n > seen.n || (lastCheck.n === seen.n && lastCheck.at > seen.at))) {
      seen = lastCheck;
    }
    var checked = !!seen && seen.n === t;
    var i, el, p, w, now, fresh = 0;
    var cards = document.querySelectorAll('details[data-rep]');
    for (i = 0; i < cards.length; i++) {
      el = cards[i];
      p = parse(el.getAttribute('data-rep'));
      w = el.querySelector('.when');
      if (!p || !w) { continue; }
      now = p.n === t;
      if (now) { fresh++; }
      el.className = now ? '' : 'old';
      w.className = now ? 'when' : 'when stale';
      w.textContent = 'Report: ' + words(p, t);
    }
    var times = document.querySelectorAll('.tm[data-t]');
    for (i = 0; i < times.length; i++) {
      el = times[i];
      p = parse(el.getAttribute('data-t'));
      if (!p) { continue; }
      now = p.n === t;
      el.className = now ? 'tm' : 'tm late';
      el.hidden = now && el.getAttribute('data-today') === 'hide';
      el.textContent = (el.getAttribute('data-pre') ? el.getAttribute('data-pre') + ' ' : '') + words(p, t);
    }
    var days = document.querySelectorAll('.yd[data-day]');
    for (i = 0; i < days.length; i++) {
      p = parse(days[i].getAttribute('data-day'));
      if (p) { days[i].textContent = t - p.n === 1 ? 'yesterday' : 'on ' + shortDay(p); }
    }
    var chk = document.querySelectorAll('.chk');
    for (i = 0; seen && i < chk.length; i++) {
      chk[i].className = checked ? 'chk' : 'chk late';
      chk[i].textContent = words(seen, t);
    }
    if (head && seen) {
      var d = new Date(t * 864e5);
      var date = DOW[d.getUTCDay()] + ' ' + d.getUTCDate() + ' ' + MON[d.getUTCMonth()];
      if (checked) {
        head.className = '';
        head.textContent = date + ' · checked ' + seen.at + ' · ' + fresh + ' of ' +
          head.getAttribute('data-total') + ' resorts have reported today';
      } else {
        head.className = 'late';
        head.textContent = 'Not checked yet today (' + date + '). Last check: ' + words(seen, t) + '.';
      }
    }
  }
  // The page looks for a newer check itself and reloads when the reports have changed.
  var built = document.getElementById('asof') ? document.getElementById('asof').getAttribute('data-collected') : '';
  var looked = 0;
  function store(key, value) {
    try {
      if (value === undefined) { return window.sessionStorage.getItem(key); }
      window.sessionStorage.setItem(key, value);
      return true;
    } catch (e) { return null; }
  }
  function openCards() {
    var all = document.querySelectorAll('details'), list = [], i;
    for (i = 0; i < all.length; i++) { if (all[i].open) { list.push(i); } }
    return list.join(',');
  }
  function look() {
    if (!window.fetch || document.hidden || Date.now() - looked < 60e3) { return; }
    looked = Date.now();
    fetch('lift-days.json', { cache: 'no-store' }).then(function (r) {
      if (!r.ok) { throw new Error('days'); }
      return r.json();
    }).then(function (j) {
      var best = '', day, key, rows, at;
      for (day in j.days) {
        for (key in j.days[day]) {
          rows = j.days[day][key];
          at = rows.length ? day + ' ' + rows[rows.length - 1][0] : '';
          if (at > best) { best = at; }
        }
      }
      lastCheck = parse(best);
      draw();
    }).then(null, function () {});
    fetch('resorts.json', { cache: 'no-store' }).then(function (r) {
      if (!r.ok) { throw new Error('reports'); }
      return r.json();
    }).then(function (j) {
      if (!built || !j.collected || j.collected <= built || store('reloaded-for') === j.collected) { return; }
      if (!store('reloaded-for', j.collected)) { return; }
      store('open-cards', openCards());
      window.location.reload();
    }).then(null, function () {});
  }
  (function () {  // after a reload: open the cards that were open before it
    var was = store('open-cards'), all = document.querySelectorAll('details'), i, list;
    if (!was) { return; }
    store('open-cards', '');
    list = was.split(',');
    for (i = 0; i < list.length; i++) { if (all[+list[i]]) { all[+list[i]].open = true; } }
  })();
  draw();
  document.addEventListener('visibilitychange', function () { if (!document.hidden) { draw(); look(); } });
  window.addEventListener('pageshow', function () { draw(); look(); });
  window.setInterval(look, 180e3);
  look();
})();
"""


# The two Japan Meteorological Agency stations in the chart at the top of the page: the agency's
# station number, name, height above sea level in metres (from the agency's station table), and
# whether the station has a thermometer (Otari measures only rain and snow).
STATIONS = [("48141", "Hakuba", "白馬", 701, True), ("48097", "Otari", "小谷", 553, False)]
STATION_PAGE = "https://www.jma.go.jp/bosai/amedas/#amdno=%s&format=table1h&elems=53414"

# Runs in the reader's browser each time the page is opened. For each station it reads the agency's
# newest three-hour file of readings (temperature every ten minutes; snow on the hour) and the file
# for 24 hours before the newest snow reading, then fills in the chart. Each reading comes with a
# quality mark: 0 and 1 are good, 4 means some hours were missing (shown as "at least"), anything
# else is treated as no reading. Times are kept as Japan clock time whatever the phone is set to.
#
# Snow each hour (CEO, 2027-01-01: "a chart going across on top showing how much is falling per hour for
# the last 12, 24 hours or something. Just small and simple"). For the 24 hours to the newest snow
# reading the script reads each station's hourly snowfall (snow1h, whole cm, marks 0 and 1 only) from
# the nine three-hour files that cover them; a file is asked for once however many parts of the script
# want it. If neither station has measured any snow in those hours the chart stays hidden ("when it's
# snowing"). Drawn as two rows of thin columns, one row for each station, on one scale, at the width of
# the page: the hour under a column is the hour its snow fell up to. Only two columns in a row carry
# their figure, the newest hour and the heaviest hour; the line under the chart gives the newest hour
# in words, and the hour of any column that is tapped or pointed at.
#
# Hakuba's temperature (CEO, 2027-01-01: "Add a line of the Hakuba temperature on the hour by hour
# snowfall graph."): the station's reading every ten minutes, from the same nine files, as a line in a
# strip under the two rows. A reading sits where its time falls under the columns' hours, so the reading
# on the hour is over the middle of that hour's column: the line starts over the middle of the first
# column, clear of the station's name, and runs on to the newest reading, up to half an hour after the
# last column. Its scale is its own: the highest and lowest readings are at the
# top and bottom of the strip (at least two degrees apart, so a steady night is not drawn as a storm) and
# each carries its figure; 0 degrees is a dashed line when the readings cross it. A break of more than
# twenty minutes in the readings is left as a gap.
STATION_SCRIPT = r"""
(function () {
  var BASE = 'https://www.jma.go.jp/bosai/amedas/data/';
  var box = document.getElementById('stations');
  if (!box || !window.fetch || !window.Promise) { return; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function parse(s) {
    var m = /^(\d{4})-?(\d\d)-?(\d\d)T?(\d\d):?(\d\d)/.exec(s);
    return m ? new Date(Date.UTC(+m[1], m[2] - 1, +m[3], +m[4], +m[5])) : null;
  }
  function key(d) {
    return '' + d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) + pad(d.getUTCHours()) +
      pad(d.getUTCMinutes()) + '00';
  }
  var asked = {};  // each address is asked for once
  function get(url, text) {
    if (!asked[url]) {
      asked[url] = fetch(url, { cache: 'no-store' }).then(function (r) {
        if (!r.ok) { throw new Error(url); }
        return text ? r.text() : r.json();
      });
    }
    return asked[url];
  }
  function block(code, d) {
    return get(BASE + 'point/' + code + '/' + key(d).slice(0, 8) + '_' + pad(Math.floor(d.getUTCHours() / 3) * 3) + '.json');
  }
  function read(entry, name) {
    var v = entry && entry[name];
    if (!v || typeof v[0] !== 'number' || (v[1] !== 0 && v[1] !== 1 && v[1] !== 4)) { return null; }
    return { n: v[0], short: v[1] === 4 };
  }
  function newest(data, name) {
    var keys = Object.keys(data || {}).sort().reverse();
    for (var i = 0; i < keys.length; i++) {
      if (read(data[keys[i]], name)) { return { at: parse(keys[i]), entry: data[keys[i]] }; }
    }
    return null;
  }
  function station(code, latest) {
    return block(code, latest).then(function (cur) {
      var snow = newest(cur, 'snow24h');
      if (snow) { return [cur, snow]; }
      return block(code, new Date(latest.getTime() - 3 * 3600e3)).then(function (old) {
        return [cur, newest(old, 'snow24h')];
      });
    }).then(function (got) {
      var snow = got[1], out = { temp: newest(got[0], 'temp'), snow: snow, v: {} };
      if (!snow) { return out; }
      [6, 12, 24].forEach(function (h) { out.v[h] = read(snow.entry, 'snow' + h + 'h'); });
      out.depth = read(snow.entry, 'snow');
      var before = new Date(snow.at.getTime() - 24 * 3600e3);
      return block(code, before).then(function (prev) {
        var a = out.v[24], b = read(prev[key(before)], 'snow24h');
        out.v[48] = a && b ? { n: a.n + b.n, short: a.short || b.short } : null;
        return out;
      }, function () { return out; });
    });
  }
  // The snow in each of the 24 hours to `end`, oldest first: whole cm, or null where there is no good reading.
  function dayfiles(code, end) {  // every reading in the nine three-hour files that cover the 24 hours to `end`
    var jobs = [], k;
    for (k = 0; k < 9; k++) {
      jobs.push(block(code, new Date(end.getTime() - k * 3 * 3600e3)).then(null, function () { return null; }));
    }
    return Promise.all(jobs).then(function (files) {
      var all = {}, name;
      files.forEach(function (f) { if (f) { for (name in f) { all[name] = f[name]; } } });
      return all;
    });
  }
  // The temperature every ten minutes from 24 hours before `end` to half an hour after it, oldest first:
  // [minutes after the start of the 24 hours, degrees]. Only good readings.
  function temps(code, end) {
    return dayfiles(code, end).then(function (all) {
      var out = [], m, x;
      for (m = 0; m <= 147; m++) {
        x = read(all[key(new Date(end.getTime() - (144 - m) * 600e3))], 'temp');
        if (x && !x.short) { out.push([m * 10, x.n]); }
      }
      return out;
    });
  }
  function hourly(code, end) {
    return dayfiles(code, end).then(function (all) {
      var out = [], h, x;
      for (h = 23; h >= 0; h--) {
        x = read(all[key(new Date(end.getTime() - h * 3600e3))], 'snow1h');
        out.push(x && !x.short ? x.n : null);
      }
      return out;
    });
  }
  function hhmm(d) { return pad(d.getUTCHours()) + ':' + pad(d.getUTCMinutes()); }
  function clock(d) {
    var now = new Date(Date.now() + 9 * 3600e3), t = hhmm(d);
    if (now.getUTCFullYear() === d.getUTCFullYear() && now.getUTCMonth() === d.getUTCMonth() &&
        now.getUTCDate() === d.getUTCDate()) { return t; }
    return t + ' on ' + d.getUTCDate() + ' ' +
      ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()];
  }
  function cm(x) { return x ? (x.short ? 'at least ' : '') + x.n + ' cm' : '\u2013'; }
  function deg(v) { return v.toFixed(1).replace('-', '\u2212') + '\u00b0'; }
  var temp = document.getElementById('sttemp');
  function failed(el) {  // its figures stay as dashes
    el.className = 'stn off';
    el.title = 'This station could not be read just now.';
  }

  // ---- snow each hour
  var hours = document.getElementById('sthours'), shown = null, N = 24;
  function say(j) {  // under the chart: the hour of column j, in words
    var to = new Date(shown.end.getTime() - (N - 1 - j) * 3600e3), from = new Date(to.getTime() - 3600e3);
    hours.querySelector('.hread').innerHTML = hhmm(from) + ' to ' + clock(to) + ': ' + shown.rows.map(function (r) {
      var n = r.hours ? r.hours[j] : null, c = r.at ? r.at[(j + 1) * 60] : undefined;  // c: the reading on the hour
      return r.name + ' ' + (n === null ? 'no reading' : '<b>' + n + ' cm</b>') +
        (c === undefined ? '' : ', <b>' + deg(c) + '</b>');
    }).join(' \u00b7 ');
  }
  function drawHours() {
    var plot = hours.querySelector('.hplot');
    var W = Math.max(220, Math.floor(plot.clientWidth || 300)), L = 48, R = 30, RH = 38, PAD = 13, AX = 14;
    var slot = (W - L - R) / N, bw = Math.max(2, Math.min(24, slot - 2)), ph = RH - PAD;
    var cap = shown.top <= 2 ? 2 : shown.top < 10 ? Math.ceil(shown.top / 2) * 2 : Math.ceil(shown.top / 5) * 5;
    var SH = shown.rows.length * RH, TP = 14, TH = 20, TB = 12, trow = null;  // the temperature strip
    shown.rows.forEach(function (r) { if (r.temps && r.temps.length > 5) { trow = r; } });
    var H = SH + (trow ? TP + TH + TB : 0) + AX, every = slot * 3 >= 20 ? 3 : 6, s = [], said = [], j, t;
    function f(v) { return (Math.round(v * 10) / 10).toString(); }
    s.push('<rect class="hsel" x="0" y="0" width="' + f(slot) + '" height="' + (H - AX) + '" visibility="hidden"></rect>');
    shown.rows.forEach(function (r, i) {
      var yt = i * RH + PAD, yb = yt + ph, last = null, peak = null, sum = 0;
      s.push('<text class="hn" x="0" y="' + f(yt + ph / 2 + 4) + '">' + r.name + '</text>');
      s.push('<line class="hg" x1="' + L + '" x2="' + (W - R) + '" y1="' + (yt + 0.5) + '" y2="' + (yt + 0.5) + '"></line>');
      s.push('<text class="ht" x="' + W + '" y="' + (yt + 4) + '" text-anchor="end">' + cap + ' cm</text>');
      s.push('<line class="hb" x1="' + L + '" x2="' + (W - R) + '" y1="' + (yb + 0.5) + '" y2="' + (yb + 0.5) + '"></line>');
      (r.hours || []).forEach(function (n, j) {
        if (!(n > 0)) { return; }
        var h = Math.max(2, n / cap * ph), x0 = L + j * slot + (slot - bw) / 2, c = Math.min(2, bw / 2, h);
        s.push('<path class="hbar" d="M' + f(x0) + ' ' + yb + 'V' + f(yb - h + c) + 'Q' + f(x0) + ' ' + f(yb - h) + ' ' +
          f(x0 + c) + ' ' + f(yb - h) + 'H' + f(x0 + bw - c) + 'Q' + f(x0 + bw) + ' ' + f(yb - h) + ' ' + f(x0 + bw) + ' ' +
          f(yb - h + c) + 'V' + yb + 'Z"></path>');
        sum += n;
        if (j === N - 1) { last = j; }
        if (peak === null || n > r.hours[peak]) { peak = j; }
      });
      // the figure on two columns only: the newest hour, and the heaviest hour unless it would touch the newest
      [last, peak].forEach(function (j, k) {
        if (j === null || (k === 1 && (j === last || (last !== null && (last - j) * slot < 14)))) { return; }
        var h = Math.max(2, r.hours[j] / cap * ph);
        s.push('<text class="hv" x="' + f(L + (j + 0.5) * slot) + '" y="' + f(yb - h - 3) + '" text-anchor="middle">' +
          r.hours[j] + '</text>');
      });
      said.push(r.name + ': ' + (peak === null ? 'none' : sum + ' cm in all, most ' + r.hours[peak] + ' cm in the hour to ' +
        hhmm(new Date(shown.end.getTime() - (N - 1 - peak) * 3600e3))));
    });
    if (trow) {
      var ty0 = SH + TP, hi = null, lo = null, d = '', was = null;
      var pts = trow.temps.map(function (q) { return [L + (q[0] / 60 - 0.5) * slot, q[1], q[0]]; })
        .filter(function (q) { return q[2] >= 60; });  // from the first column's hour, clear of the name
      pts.forEach(function (q) {
        if (hi === null || q[1] >= hi[1]) { hi = q; }
        if (lo === null || q[1] <= lo[1]) { lo = q; }
      });
      var tmax = hi[1], tmin = lo[1];
      if (tmax - tmin < 2) { tmax = (hi[1] + lo[1]) / 2 + 1; tmin = tmax - 2; }
      var ty = function (v) { return ty0 + (tmax - v) / (tmax - tmin) * TH; };
      var at = function (q) { return hhmm(new Date(shown.end.getTime() - (N * 60 - q[2]) * 60e3)); };
      pts.forEach(function (q) {
        d += (was === null || q[2] - was > 20 ? 'M' : 'L') + f(q[0]) + ' ' + f(ty(q[1]));
        was = q[2];
      });
      s.push('<text class="hn" x="0" y="' + f(ty0 + TH / 2 - 1) + '">' + trow.name + '</text>');
      s.push('<text class="ht" x="0" y="' + f(ty0 + TH / 2 + 11) + '">\u00b0C</text>');
      if (lo[1] <= 0 && hi[1] >= 0) {  // 0 degrees, when the readings cross it
        s.push('<line class="hz" x1="' + L + '" x2="' + (W - R) + '" y1="' + f(ty(0)) + '" y2="' + f(ty(0)) + '"></line>');
        s.push('<text class="ht" x="' + (W - R + 5) + '" y="' + f(ty(0) + 3.5) + '">0\u00b0</text>');
      }
      s.push('<path class="htl" d="' + d + '"></path>');
      // the figure on the highest and the lowest reading: above the one, below the other, so never on the line
      [hi, lo].forEach(function (q, k) {
        if (k === 1 && lo[1] === hi[1]) { return; }
        s.push('<text class="hv htv" x="' + f(Math.max(L + 18, Math.min(W - R - 16, q[0]))) + '" y="' +
          f(ty(q[1]) + (k ? 11 : -4)) + '" text-anchor="middle">' + deg(q[1]) + '</text>');
      });
      said.push(trow.name + ' temperature: highest ' + deg(hi[1]) + 'C at ' + at(hi) + ', lowest ' + deg(lo[1]) +
        'C at ' + at(lo));
    }
    for (j = 0; j < N; j++) {
      t = new Date(shown.end.getTime() - (N - 1 - j) * 3600e3);
      if (t.getUTCHours() % every === 0) {
        s.push('<text class="ht" x="' + f(L + (j + 0.5) * slot) + '" y="' + (H - 3) + '" text-anchor="middle">' +
          pad(t.getUTCHours()) + '</text>');
      }
    }
    for (j = 0; j < N; j++) {
      s.push('<rect class="hh" data-j="' + j + '" data-v="' + shown.rows.map(function (r) {
        return r.hours && r.hours[j] !== null ? r.hours[j] : '';
      }).join(',') + '" x="' + f(L + j * slot) + '" y="0" width="' + f(slot) + '" height="' + (H - AX) +
        '" fill="transparent"></rect>');
    }
    plot.innerHTML = '<svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' +
      'Snow each hour over the 24 hours to ' + clock(shown.end) + ', in centimetres' +
      (trow ? ', and ' + trow.name + '\u2019s temperature as a line' : '') + '. ' + said.join('. ') + '.">' +
      s.join('') + '</svg>';
  }
  function pick(e) {
    var j = e.target && e.target.getAttribute ? e.target.getAttribute('data-j') : null, sel;
    if (j === null || !shown) { return; }
    sel = hours.querySelector('.hsel');
    sel.setAttribute('x', e.target.getAttribute('x'));
    sel.setAttribute('visibility', 'visible');
    say(+j);
  }
  function showHours(rows, end) {
    var top = 0;
    rows.forEach(function (r) { (r.hours || []).forEach(function (n) { if (n > top) { top = n; } }); });
    if (!hours || top <= 0) { return; }  // no snow in the 24 hours: no chart
    var line = false;
    rows.forEach(function (r) {
      if (!r.temps || r.temps.length <= 5) { return; }
      line = true;
      r.at = {};  // the reading at each minute after the start, for the line under the chart
      r.temps.forEach(function (q) { r.at[q[0]] = q[1]; });
    });
    shown = { rows: rows, end: end, top: top };
    hours.hidden = false;
    hours.querySelector('.hcap').textContent = (line ? 'Snow and temperature' : 'Snow each hour') + ', last 24 hours';
    drawHours();
    say(N - 1);
  }
  if (hours) {
    hours.addEventListener('mouseover', pick);
    hours.addEventListener('click', pick);
    hours.addEventListener('mouseleave', function () {
      if (shown) { hours.querySelector('.hsel').setAttribute('visibility', 'hidden'); say(N - 1); }
    });
    window.addEventListener('resize', function () { if (shown) { drawHours(); say(N - 1); } });
  }

  get(BASE + 'latest_time.txt', true).then(function (t) {
    var latest = parse(t);
    if (!latest) { throw new Error('time'); }
    var cards = [].slice.call(box.querySelectorAll('.stn'));
    return Promise.all(cards.map(function (el) {
      return station(el.getAttribute('data-code'), latest).then(null, function () { return null; });
    })).then(function (all) {
      var end = null;  // the newest snow reading at either station: the chart of each hour runs up to it
      var read_any = false, said = '';
      all.forEach(function (s) {
        if (s && s.snow && (!end || s.snow.at > end)) { end = s.snow.at; }
      });
      cards.forEach(function (el, i) {
        var s = all[i];
        if (!s || !s.snow) { failed(el); return; }
        read_any = true;
        if (el.getAttribute('data-temp')) {
          said = el.getAttribute('data-name') + (s.temp ? ' <b>' + s.temp.entry.temp[0].toFixed(1).replace('-', '\u2212') +
            '\u00b0C</b> at ' + clock(s.temp.at) : ': no temperature just now');
        }
        [6, 12, 24, 48].forEach(function (h) {
          var cell = el.querySelector('[data-h="' + h + '"]'), x = s.v[h];
          cell.textContent = x ? x.n + (x.short ? '+' : '') : '\u2013';
          cell.title = 'Fresh snow in the ' + h + ' hours to ' + clock(s.snow.at) + ': ' + cm(x);
        });
        el.querySelector('.sd').textContent = s.depth ? s.depth.n : '\u2013';
        el.querySelector('.sd').title = 'Snow lying on the ground: ' + cm(s.depth);
        if (s.snow.at.getTime() !== end.getTime()) {  // this station's newest snow reading is an earlier hour
          el.querySelector('.sname small').textContent = 'to ' + clock(s.snow.at);
        }
      });
      if (temp) { temp.innerHTML = read_any ? said : 'The agency\u2019s figures could not be read just now.'; }
      if (end) { box.querySelector('.sto').textContent = 'cm to ' + clock(end); }
      if (end && hours) {
        Promise.all(cards.map(function (el) {
          var code = el.getAttribute('data-code');
          return Promise.all([
            hourly(code, end).then(null, function () { return null; }),
            el.getAttribute('data-temp') ? temps(code, end).then(null, function () { return null; }) : null
          ]);
        })).then(function (rows) {
          showHours(rows.map(function (got, i) {
            return { name: cards[i].getAttribute('data-name'), hours: got[0], temps: got[1] };
          }), end);
        }).then(null, function () {});
      }
    });
  }).then(null, function () {
    [].forEach.call(box.querySelectorAll('.stn'), failed);
    if (temp) { temp.textContent = 'The agency\u2019s figures could not be read just now.'; }
  });
})();
"""


def stations_chart():
    """The frame, as the page is written: the hidden box for the chart of snow each hour, a line for
    Hakuba's temperature, and a small table with a row for each station and dashes where STATION_SCRIPT
    will put the figures."""
    out = ['<section class="stations" id="stations">',
           '<h2>Fresh snow at the weather stations</h2>',
           '<div class="sthours" id="sthours" hidden><div class="stnote hcap"></div><div class="hplot"></div>'
           '<div class="hread" aria-live="polite"></div></div>',
           '<div class="sttemp" id="sttemp">Reading…</div>',
           '<div class="sttab">',
           '<div class="sth"><span class="sto">cm</span><span>6 h</span><span>12 h</span>'
           '<span>24 h</span><span>48 h</span><span>Depth</span></div>']
    for code, name, name_ja, height, thermometer in STATIONS:
        out.append('<div class="stn" data-code="%s" data-name="%s"%s><span class="sname">%s<small>%d m</small></span>'
                   '%s<b class="sd">–</b></div>'
                   % (code, esc(name), ' data-temp="1"' if thermometer else "", esc(name), height,
                      "".join('<b data-h="%d">–</b>' % hours for hours in (6, 12, 24, 48))))
    out.append('</div>')
    out.append('<div class="stnote">Japan Meteorological Agency: %s.'
               '<noscript> These figures need scripts switched on; the links show the same.</noscript></div>'
               % ", ".join('<a href="%s">%s</a>' % (STATION_PAGE % code, name) for code, name, _, _, _ in STATIONS))
    out.append('</section>')
    return "".join(out)


STATE_ORDER = ["closed", "hours", "hold", "standby", "open"]  # drawn in this order, so running lifts sit on top

# What each lift is marked with on its resort's map and beside its name in the list. CEO, 2026-12-30:
# "the numbers on this image should line up much more closely across all of the resorts with the actual
# lift numbers." (Until then a lift carried its place in the list, so Norikura's Lift 10 was marked 8.)
#
# A lift whose name carries the resort's own number or line letter is marked with exactly that, with no
# table needed: Norikura's アルプス第10 is 10, Sanosaka's 第5 is 5, Iwatake's ３線 is 3, Hakuba 47's Line-C
# is C (own_mark below). The table is for the rest. Where a resort names its lifts and several share a
# number (Happo has five "No.3" lifts), the mark is a letter or two from the name and then the lift's own
# number: K3 is Kokusai 3, N3 is Nakiyama 3. A lift with no number at all has letters only; every gondola
# is G. No number is made up. Keyed by the lift's name as the Hakuba Valley site writes it.
# A value in brackets is for one row of the report that is several lines on the map: the mark for the
# list first, then one mark for each line, in the order build_resort_maps.py lists the lines.
MAP_MARKS = {
    "happo": {
        "八方尾根ゴンドラリフト「アダム」": "G", "パノラマペア": "P", "国際第3ペア": "Ko3", "アルペンクワッド": "A",
        "黒菱第2クワッド": "Kb2", "黒菱第3ペア": "Kb3", "スカイライン第2ペア": "Sk2", "八方リーゼンクワッド": "R",
        "グラートクワッド": "Gr", "兎平ペア": "U", "国際第1ペア": "Ko1", "名木山第3トリプル": "N3",
        "名木山第2ペア": "N2", "白樺第1ペア": "Sh1", "白樺第2ペア": "Sh2", "咲花北尾根クワッド": "KQ",
        "北尾根第3ペア": "Ki3", "咲花第3トリプル": "Sa3", "咲花第2ペア": "Sa2",
    },
    "goryu": {
        "五竜テレキャビン": "G", "アルプス第1ペアリフト": "A1", "アルプス第3ペアリフト": "A3",
        # one row in the report, two lines on the map: way 309911080 is Alps No.2, way 309911079 is No.4
        "アルプス第2・第4ペアリフト": ("A2·4", "A2", "A4"),
        "とおみスカイフォーリフト": "SF", "とおみ第1ペアリフト": "T1", "とおみ第2ペアリフト": "T2",
        # the early-morning and night rows of those two lifts: the same lines, so the same marks (the line is
        # drawn in the state of whichever of its rows is running; CEO, 2027-01-01, in the evening with the
        # night row running: "Why does it say that one lift is running and the map shows none?")
        "とおみスカイフォーリフト（早朝営業時）": "SF", "とおみスカイフォーリフト（ナイター営業時）": "SF",
        "とおみ第2ペアリフト（ナイター営業時）": "T2",
        "ミルキーフォーリフト": "M", "いいもり第1高速ペアリフト": "I1", "いいもり第6ペアリフト": "I6",
        "LAND ROVER コスモフォーリフト": "C",
    },
    "iwatake": {
        "ゴンドラリフト": "G", "ビュー2": "V2", "沢": "Sw", "かも １": "K1", "らいペア": "R", "中央高速": "C",
    },
    "tsugaike": {
        "栂池ロープウェイ": "RW", "ゴンドラリフト２区": "G", "ゴンドラリフト１区": "G", "つが第2ペアリフト": "Ts2",
        "つが第1ペアリフト": "Ts1", "ハンの木高速ペアリフト": "HP", "T3": "T3", "ハンの木第1クワッドリフト": "H1",
        "白樺クワッドリフト": "S", "丸山第1クワッドリフト": "M1", "からまつ高速ペアリフト": "K",
        "チャンピオンクワッドリフト": "C", "栂池第1ペアリフト": "Tk1", "栂池中央トリプルチェアリフト": "TC",
        "鐘の鳴る丘スカイライナーⅡ": "SL2", "鐘の鳴る丘スカイライナーⅢ": "SL3", "鐘の鳴る丘ロマンスリフト": "R",
    },
    "jiigatake": {"スノーエスカレーター": "SE"},
}


def own_mark(name_ja):
    """The resort's own number or line letter, where the lift's name carries one: アルプス第10ペアリフト -> 10,
    ３線ノース -> 3, ペアリフトLine-A.B -> A·B. None where the name has none."""
    s = unicodedata.normalize("NFKC", name_ja or "")
    m = re.search(r"Line-?\s*([A-Z0-9]+(?:\.[A-Z0-9]+)*)", s)
    if m:
        return m.group(1).replace(".", "·")
    m = re.search(r"第\s*(\d+)", s) or re.search(r"(\d+)\s*線", s)
    return m.group(1) if m else None


def lift_marks(r, m):
    """For each lift of the report that has a line on the map (by its place in the list, from 1): its mark
    for the list, and its marks for its lines, in the map's order. From MAP_MARKS, else the lift's own
    number. A lift the table does not know whose number another lift there already carries, or that has no
    number, gets letters from its English name in front, so that no two lifts on one map are marked alike."""
    table = MAP_MARKS.get(r["key"], {})
    drawn = {name for lift in m["lifts"] for name in lift["names"]}
    marks, taken = {}, {}
    for n, x in enumerate(r["lifts"], 1):  # the table's marks first: they are the ones chosen by hand
        if x["name_ja"] in drawn and x["name_ja"] in table:
            got = table[x["name_ja"]]
            marks[n] = (got[0], list(got[1:])) if isinstance(got, tuple) else (got, [])
            taken.setdefault(marks[n][0], x["name_ja"])
    for n, x in enumerate(r["lifts"], 1):
        if x["name_ja"] not in drawn or n in marks:
            continue
        own = own_mark(x["name_ja"])
        mark = own
        if not mark or mark in taken:
            letters = re.sub(r"[^A-Za-z]", "", x["name"] or "")[:2].capitalize()
            mark = (letters + (own or "")) or str(n)
            print("  %s: no map mark is set for %s (%s); it is marked %s" % (r["key"], x["name_ja"], x["name"], mark))
        marks[n] = (mark, [])
        taken.setdefault(mark, x["name_ja"])
    return marks


def mark_place(lift, label, placed):
    """Where a lift's mark goes: the middle of its line, or, if another mark already sits there, the nearest
    place along the line that is clear (the least covered one if none is). The mark's box is added to placed."""
    pts = [(int(x), int(y)) for x, y in re.findall(r"[ML](-?\d+) (-?\d+)", lift["d"])]
    steps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(steps)

    def at(t):
        left = t * total
        for (a, b), step in zip(zip(pts, pts[1:]), steps):
            if left <= step and step:
                return (a[0] + (b[0] - a[0]) * left / step, a[1] + (b[1] - a[1]) * left / step)
            left -= step
        return pts[-1]

    half_w, half_h = (5.6 if len(label) > 2 else 6.4) * len(label) / 2 + 2, 6.5
    spots = [tuple(lift["mid"])]
    if total:
        spots += [at(t) for t in (.5, .42, .58, .34, .66, .26, .74, .18, .82)]
    best = None
    for x, y in spots:
        over = sum(max(0, min(x + half_w, q[2]) - max(x - half_w, q[0])) * max(0, min(y + half_h, q[3]) - max(y - half_h, q[1]))
                   for q in placed)
        if best is None or over < best[0]:
            best = (over, x, y)
        if not over:
            break
    placed.append((best[1] - half_w, best[2] - half_h, best[1] + half_w, best[2] + half_h))
    return round(best[1]), round(best[2])


def draw_map(r, m):
    """The resort's outline map as SVG: each lift in its status colour and marked with its own number
    (lift_marks), and each run line that answers to a name on the resort's own run list in that run's
    state. A line that answers to several names (the map has one line where the resort lists two
    stretches) is open only if all of them are, and part open if some are.

    Returns the SVG, each drawn lift's mark for the list (by its place in the list, from 1), the places of
    the lifts that have no line on the map, and the names (as norm() gives them) of the listed runs that
    do have a line."""
    said = {norm(x["name_ja"]): x["state"] for x in (r.get("runs") or {}).get("items", [])}
    faint, shaded, on_map = m.get("plain", ""), [], set()
    for run in m.get("runs", []):
        states = [said[n] for n in run["names"] if n in said]
        if not states:
            faint += run["d"]  # the resort's list no longer has this name
            continue
        on_map.update(n for n in run["names"] if n in said)
        kinds = set(states)
        state = states[0] if len(kinds) == 1 else ("part" if kinds & {"open", "part"} else "wait")
        shaded.append((RUN_ORDER.index(state), state, run["d"]))
    shaded.sort(key=lambda t: t[0])
    row = {x["name_ja"]: n for n, x in enumerate(r["lifts"], 1)}
    marks = lift_marks(r, m)
    drawn = set()
    lines = []
    for lift in m["lifts"]:
        nums = [row[name] for name in lift["names"] if name in row]
        if not nums:
            continue  # the resort no longer reports this lift
        drawn.update(nums)
        state = max((r["lifts"][n - 1]["state"] for n in nums), key=STATE_ORDER.index)
        on_line = []
        for n in nums:  # a row of the report that is several lines on the map hands out one mark to each
            mark = marks[n][1].pop(0) if marks[n][1] else marks[n][0]
            if mark not in on_line:
                on_line.append(mark)
        lines.append((STATE_ORDER.index(state), state, lift, "/".join(on_line)))
    lines.sort(key=lambda t: t[0])
    out = ['<svg class="map" viewBox="0 0 %d %d" role="img" aria-label="Map of %s: the lifts coloured by '
           'status and marked with their own numbers, as in the list below, and the runs the resort says are '
           'open in bright blue">'
           % (m["w"], m["h"], esc(r["name"])),
           '<path class="runs" d="%s"/>' % faint]
    for _, state, d in shaded:
        out.append('<path class="rn %s" d="%s"/>' % (state, d))
    for _, state, lift, label in lines:
        out.append('<path class="lf %s" d="%s"/><circle class="tp %s" cx="%d" cy="%d" r="%s"/>'
                   % (state, lift["d"], state, lift["top"][0], lift["top"][1], "2" if state == "closed" else "3"))
    placed = []
    for _, state, lift, label in reversed(lines):  # marks last, above every line; running lifts choose first
        x, y = mark_place(lift, label, placed)
        out.append('<text class="ln %s%s" x="%d" y="%d">%s</text>'
                   % (state, " w" if len(label) > 2 else "", x, y, esc(label)))
    out.append('<g class="nth" transform="translate(%d 20)"><path transform="rotate(%d)" d="M0 -11L4.5 5L0 2L-4.5 5Z"/>'
               '<text y="19">N</text></g>' % (m["w"] - 20, m["north"]))
    out.append('</svg>')
    return ("".join(out), {n: marks[n][0] for n in drawn},
            [n for n in range(1, len(r["lifts"]) + 1) if n not in drawn], on_map)


def runs_in_words(r):
    """The resort's own run list under the map: its time, then the runs by state. Closed runs are
    counted, not named."""
    runs = r["runs"]
    stamp = runs.get("stamp")
    when = tm(stamp, runs.get("stamp_kind") or "updated") if stamp else "no time given"
    out = ['<div class="runsaid">', '<div class="head"><b>Runs</b> (%s)</div>' % when]
    for state in ("open", "part", "wait", "closed"):
        names = [esc(x["name"]) for x in runs["items"] if x["state"] == state]
        if names:
            out.append('<p class="%s"><span class="rs %s">%s (%d)</span>%s</p>'
                       % (state, state, RUN_WORD[state], len(names), "" if state == "closed" else ", ".join(names)))
    out.append('</div>')
    return "".join(out)


def runs_tally(r, today):
    """One line for the closed card: how many of the resort's listed runs it says are open."""
    runs = r.get("runs")
    if not runs:
        return ""
    n = {s: sum(1 for x in runs["items"] if x["state"] == s) for s in RUN_WORD}
    old = ""
    if runs.get("stamp"):  # shown only when the list is not from the day the page is read on
        old = " " + tm(runs["stamp"], "list from", hide_today=True)
    return ('<span class="tally"><span class="runs">Runs: <b>%d</b> of %d open%s%s</span></span>'
            % (n["open"], len(runs["items"]), ", %d part open" % n["part"] if n["part"] else "", old))


def page(data, maps=None, days=None):
    maps = (maps or {}).get("resorts", {})
    today = data["collected"][:10]
    d = datetime.strptime(data["collected"], "%Y-%m-%d %H:%M")
    ok = [r for r in data["resorts"] if r["ok"]]
    fresh = sum(1 for r in ok if r["today"])
    out = ['<!DOCTYPE html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="robots" content="noindex, nofollow">',
           '<title>Hakuba resorts live</title>',
           '<meta name="claude:search" content="A one-page morning report for the ten Hakuba Valley ski resorts in '
           'Nagano, Japan. For each resort it shows new snow, snow depth, temperature, weather and how many lifts '
           'are running, preparing or closed, with the time the resort last updated its report. Tap a resort to '
           'see every lift on a map, and which ski runs the resort says are open. At the top, fresh snow over '
           'the last 6, 12, 24 and 48 hours at the Hakuba and Otari weather stations, a chart of the snow each '
           'hour when it has snowed, the live temperature '
           'at Hakuba, from the Japan Meteorological Agency, and the Japan Avalanche Network\'s most recent '
           'Hakuba rating with its date. Each card also says which of its key lifts were not seen running '
           'the day before. A ski conditions, lift status and open runs summary, built from the Hakuba '
           'Valley site and the resorts\' own sites.">',
           '<style>%s</style>' % CSS, '</head>', '<body>', '<main>',
           nav("resorts.html"),  # the same switch sits at the top of the snow forecast page (index.html)
           '<header>',
           '<h1>Hakuba resorts live</h1>',
           # TIME_SCRIPT rewrites this line for the day the page is read on, and says so if the reports
           # have not been checked that day.
           '<p id="asof" data-collected="%s" data-total="%d">Checked %s %d %s at %s Japan time · %d of %d '
           'resorts had reported that day</p>'
           % (esc(data["collected"]), len(data["resorts"]), d.strftime("%a"), d.day, d.strftime("%b %Y"),
              d.strftime("%H:%M"), fresh, len(data["resorts"])),
           '</header>',
           '<section class="jan" id="jan" aria-label="Avalanche rating"><div class="jh"><h2>Japan Avalanche Network, '
           'Hakuba</h2><a href="https://nadare.jp/" target="_blank" rel="noopener" '
           'aria-label="Read the bulletin at nadare.jp">Bulletin ›</a></div>'
           '<div class="jw m">The most recent rating could not be read just now.</div></section>',
           stations_chart(),
           '<div class="key">'
           '<span><i class="dot open"></i>Running</span><span><i class="dot standby"></i>Preparing</span>'
           '<span><i class="dot hold"></i>On hold</span>'
           '<span><i class="dot hours"></i>Outside hours</span><span><i class="dot closed"></i>Closed</span></div>']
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
                       '<span class="tally">Could not be read at the last check.</span></summary>'
                       '<div class="body"><div class="links"><a href="%s">Hakuba Valley report</a>'
                       '<a href="%s">Resort site</a></div></div></details>'
                       % (esc(r["name"]), esc(r["name_ja"]), esc(r["source"]), esc(r["site"])))
            continue
        a = r["areas"][0] if r["areas"] else {}
        c = lift_counts(r["lifts"])  # lifts, not rows of the report: see lift_groups
        total = sum(c.values()) or 1
        stamp = r["weather_time"] or r["lift_time"]
        out.append('<details class="%s" data-rep="%s">' % ("" if r["today"] else "old", esc(stamp or "")))
        out.append('<summary>')
        out.append('<span class="name">%s<small>%s</small></span>' % (esc(r["name"]), esc(r["name_ja"])))
        out.append('<span class="when%s">Report: %s</span>' % ("" if r["today"] else " stale", esc(full_time(stamp))))
        if a:
            out.append('<span class="figs">'
                       '<span class="fig new"><b>%s</b><span>cm new</span></span>'
                       '<span class="fig"><b>%s</b><span>cm deep</span></span>'
                       '<span class="fig"><b>%s</b><span>°C</span></span>'
                       '<span class="wx">%s%s</span></span>'
                       % (show(a.get("new_cm")), show(a.get("depth_cm")), show(a.get("temp_c")),
                          esc(a.get("weather") or ""), esc(", " + snow_shown(a).lower() if snow_shown(a) else "")))
        out.append('<span class="bar">%s</span>' % "".join(
            '<i class="%s" style="width:%.1f%%"></i>' % (s, 100.0 * c[s] / total) for s in STATE_WORD if c[s]))
        out.append('<span class="tally">%s</span>' % "".join(
            '<span><i class="dot %s"></i>%d %s</span>' % (s, c[s], STATE_WORD[s].lower()) for s in STATE_WORD if c[s]))
        out.append(runs_tally(r, today))
        yest_front, yest_inside = yesterday_lines(days, today, r["key"])
        out.append(yest_front)
        out.append('<span class="more">%s ›</span>' % ", ".join(
            (["Map"] if r["key"] in maps else []) + ["%d lifts" % len(lift_groups(r["lifts"]))] + (["runs"] if r.get("runs") else [])))
        out.append('</summary>')
        out.append('<div class="body">')
        # Inside the card: a line for each place the resort measures at, one line saying where the lift
        # status is from and when, the key lifts' line when there is something to say, then the map, the
        # runs and the lifts. How each of these is made is in the notes at the foot, not here.
        if r["areas"]:
            lines = []
            several = len(r["areas"]) > 1
            for x in r["areas"]:
                bits = []
                if several:
                    bits = ["%s cm new" % show(x["new_cm"]), "%s cm deep" % show(x["depth_cm"]),
                            "%s°C" % show(x["temp_c"]), x["weather"]]
                if x.get("season_cm") is not None:
                    bits.append("%d cm this season" % x["season_cm"])
                said = " · ".join(b for b in bits if b)
                label = x["area"] if several or not x["area"] else "Measured at %s" % x["area"]
                if label or said:
                    lines.append(esc((": " if several else " · ").join(p for p in [label, said] if p))
                                 + (" · %s" % tm(x["time"]) if x.get("time") else ""))
            if lines:
                out.append('<div class="areas">%s</div>' % "<br>".join(lines))
        if r.get("lifts_from"):  # see use_own_lifts
            out.append('<div class="areas">Lifts: <a href="%s">resort\'s own site</a>%s</div>'
                       % (esc(r["lifts_from"]),
                          ", " + tm(r["own_lift_time"], "updated") if r.get("own_lift_time") else ""))
        elif r.get("kept"):  # its page could not be read on the last run: see collect()
            out.append('<div class="areas">Lifts: from an earlier check; the last one could not read this '
                       'resort.</div>')
        elif r["lifts"]:
            # CEO, 2027-01-01, with a screenshot of this card beside Happo's own lift map: "Look at the
            # difference between what our weather widget is showing and Hapo's actual open lifts.
            # Completely different." The card then said "Lift report updated today 07:25", the time the
            # Hakuba Valley site prints above its lift table. That is the morning report's time: the
            # table itself changes through the day. What a reader needs is when this page last read it,
            # so that is what is said; TIME_SCRIPT writes the time of the newest check into .chk.
            out.append('<div class="areas">Lifts checked <span class="chk">%s</span></div>'
                       % esc(full_time(data["collected"])))
        if yest_inside:
            out.append('<div class="areas">%s</div>' % yest_inside)
        has_map = r["key"] in maps and r["lifts"]
        marks = {}
        if has_map:
            svg, marks, missing, on_map = draw_map(r, maps[r["key"]])
            out.append(svg)
            # under the map: what the bright lines are, where the resort's run list could be put on the
            # map, and any lift the map has no line for
            under = []
            if r.get("runs") and on_map:
                under.append('<i class="sw"></i>open run <i class="sw part"></i>part open')
            if missing:
                under.append("Not on the map: %s" % ", ".join(esc(r["lifts"][n - 1]["name"]) for n in missing))
            if under:
                out.append('<div class="mapnote">%s</div>' % " · ".join(under))
        if r.get("runs"):
            out.append(runs_in_words(r))
        out.append('<table>')
        for n, x in enumerate(r["lifts"], 1):
            # A resort's note left over from last season on a row that is running is not shown (CEO,
            # 2027-01-01, asked "Should the page hide Goryu's 'has ended for the 2026 season' note on a row
            # that is running?": "yes"; its night row read "Night Ski has ended for the 2026 season." while
            # it ran).
            stale = x["state"] == "open" and re.search(r"has ended for the \d{4} season", x["note"] or "")
            note = '<span class="note">%s</span>' % esc(x["note"]) if x["note"] and not stale else ""
            no = '<span class="no">%s</span>' % esc(marks.get(n, "")) if has_map else ""
            out.append('<tr class="%s"><td>%s%s%s</td><td class="st"><i class="dot %s"></i>%s</td></tr>'
                       % (x["state"], no, esc(x["name"]), note, x["state"], STATE_WORD[x["state"]]))
        out.append('</table>')
        out.append('<div class="links"><a href="%s">Hakuba Valley report</a>%s<a href="%s">Resort site</a></div>'
                   % (esc(r["source"]),
                      '<a href="%s">Run list</a>' % esc(r["runs"]["link"]) if r.get("runs") else "",
                      esc(r["site"])))
        out.append('</div></details>')
    out.append('</div>')
    # The foot: one line of sources, then everything the page used to say in full about how it is made,
    # closed until a reader asks for it (CEO, 2027-01-01: "way too much text all over this page").
    out.append('<footer><span>Sources: the <a href="https://www.hakubavalley.com/weather/">Hakuba Valley site</a> '
               'and the resorts\' own sites, checked every 15 minutes from 06:30 to 22:00 Japan time. Map lines: '
               '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors.</span>'
               '<details class="about"><summary>About these figures ›</summary><div class="ab">'
               '<span>Every figure in a resort\'s card is the resort\'s own report on the Hakuba Valley site, read '
               'by a program. Snow figures are in centimetres at the point each resort measures. A dash means the '
               'resort gave no figure. "Wet snow" is left out when the resort\'s own temperature is below '
               '-3°C. Happo-One\'s snow, temperature and weather are read from its own website '
               '(happo-one.jp) when it has updated them today, and otherwise from whichever report is newer; the '
               'figures at the top of its card are the first point listed inside it.</span>'
               '<span>Whether a lift is running is read from the resort\'s own website first, for the seven '
               'resorts that publish it in a form a program can read (Hakuba 47, Goryu, Iwatake, Sanosaka, '
               'Tsugaike, Kashimayari and Jiigatake), because a resort sometimes changes a lift there and not '
               'on the Hakuba Valley site. If the Hakuba Valley site changes a lift after the resort\'s own '
               'site last did, that newer change is shown. Happo-One, Norikura and Cortina lifts are from the '
               'Hakuba Valley site, which for Happo-One carries the same live lift feed as the map on the '
               'resort\'s own lift page; a lift can change between two checks.</span>'
               '<span>"Report" on a card is the time the resort posted that report, with its snow, weather and '
               'lift figures, on the Hakuba Valley site. It is not the time this page was last refreshed: the '
               'line under the title says when this page last checked the reports. A report from an earlier '
               'day is written in orange and its figures are dimmed.</span>'
               '<span>Which runs are open comes from each resort\'s own website (linked in its card as "Run '
               'list"), with the time the resort gives for it. A run is shown open only because that list says '
               'so; nothing is worked out from the lifts. Closed runs are counted, not named. Cortina publishes '
               'no run list a program can read.</span>'
               '<span>On a map each lift is in its status colour and marked with its own number, or with letters '
               'from its name where it has no number or shares one; uphill is up. A run is drawn bright only '
               'where the resort\'s list says it is open and the map\'s line could be matched to that name, so an '
               'open run can be missing from the map: the list under the map is the resort\'s word. Faint lines '
               'are runs that are closed, or that the map does not name. At Goryu and Hakuba 47 the lines were '
               'matched to their names by eye.</span>'
               '<span>"Not seen running yesterday" is about each resort\'s key lifts (Happo\'s Alpen and Skyline, '
               'Hakuba 47\'s Line C, Goryu\'s gondola, Tsugaike\'s Tsuga 2, Norikura\'s lifts 10 and 11, '
               'Cortina\'s lifts 4 and 5). No resort publishes yesterday\'s record, so this page keeps its own: '
               'each time it checks the reports it writes down whether each key lift is running. A lift is named '
               'only if no check that day found it running and at least one check fell between %s and %s. A lift '
               'that ran only between two checks would be missed; open the card to see how many checks there '
               'were.</span>'
               '<span>The weather stations are the Japan Meteorological Agency\'s, read from it each time this '
               'page is opened. Both are in the valley, far below the ski slopes, so the resorts\' own figures '
               'differ. 48 h is the agency\'s 24-hour figure added to its 24-hour figure of the day before; a '
               'figure with a plus sign had hours missing, so at least that much fell. "Depth" is the snow '
               'lying at the station, in cm. The chart of snow each hour is shown when either station has measured snow '
               'in the last 24 hours; tap a column for its hour. The line under it is Hakuba\'s temperature every '
               'ten minutes, on a scale of its own. Otari has no thermometer.</span>'
               '<span>The avalanche rating under the title is the Japan Avalanche Network\'s most recent one for '
               'Hakuba, with the day and time it was issued.</span>'
               '<span>The resorts\' morning posts on Facebook and Instagram are not included: those cannot be '
               'read by a program. Lift notes the program has no English for are shown in Japanese.</span>'
               '<span>Kashimayari and Jiigatake leave their lifts marked running after they close. Here a lift of '
               'theirs is shown outside hours once the hours printed beside it on the resort\'s own site have ended.</span>'
               '<span>The reports are checked from 1 December to 7 May, and this page is rebuilt whenever one has '
               'changed. A page left open looks for a newer check every three minutes and reloads itself when '
               'the reports have changed. A lift "on hold" is stopped for now and being watched, usually for '
               'wind; it may run again later in the day.</span>'
               '</div></details></footer>' % MIDDAY)
    out += ['</main>', '<script>%s</script>' % TIME_SCRIPT, '<script>%s</script>' % STATION_SCRIPT,
            '<script>%s</script>' % JAN_SCRIPT, '</body>', '</html>']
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
    # every check is written down, changed report or not: tomorrow's page reads the key lifts from it
    days = record_key_lifts(folder, data, live, data["collected"])
    if old and old.get("resorts") == data["resorts"]:
        # Nothing new from the resorts: keep the time of the latest change. The page is still rewritten
        # if this program or the maps have changed since it was last built.
        checked, data["collected"] = data["collected"], old.get("collected") or data["collected"]
        built = page(data, load_maps(), days)
        target = folder / "resorts.html"
        if target.exists() and target.read_text(encoding="utf-8") == built:
            print("Checked %s: no report has changed since %s." % (checked, data["collected"]))
        else:
            target.write_text(built, encoding="utf-8")
            print("Checked %s: no report has changed since %s; the page was rebuilt because the program "
                  "or the maps changed." % (checked, data["collected"]))
        return 0
    (folder / "resorts.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "resorts.html").write_text(page(data, load_maps(), days), encoding="utf-8")
    log_updates(folder, data)
    print("Collected %s: %d of %d resorts read, %d with today's report."
          % (data["collected"], len(read), len(data["resorts"]), sum(1 for r in read if r["today"])))
    for r in data["resorts"]:
        if not r["ok"]:
            print("  NOT READ %s: %s" % (r["key"], r["error"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
