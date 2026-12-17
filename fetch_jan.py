"""Read the Japan Avalanche Network's latest Hakuba rating and save it as jan.json for the snow page.

One request to the network's public bulletin list for Hakuba (data.nadare.jp, area 2), a few times each
morning. The page shows the rating with a link to the full bulletin. If the list cannot be read or
parsed, the old jan.json is left as it was and the run fails, so nothing wrong is shown.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

LIST = "https://data.nadare.jp/avalanche_informations?area_id=2"
JST = timezone(timedelta(hours=9))


def main():
    req = urllib.request.Request(LIST, headers={"User-Agent": "happo-snow-page/1.0 (shows the latest Hakuba rating with a link)"})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
    row = re.search(r'<tr class="tw:hover.*?</tr>', html, re.S)
    if not row:
        sys.exit("no bulletin row found")
    tr = row.group(0)
    m = re.search(r'avalanche_informations/(\d+)">\s*(\d{4})/(\d\d)/(\d\d) (\d\d:\d\d)', tr)
    area = re.findall(r"<td>([^<]+)</td>", tr)
    levels = re.findall(r'<img alt="([^"]*)"', tr)
    if not m or len(levels) != 3 or (area and area[0].strip() != "白馬"):
        sys.exit("bulletin row not as expected")
    ok = {"Low", "Moderate", "Considerable", "High", "Extreme", "No rating"}
    if not set(levels) <= ok:
        sys.exit(f"unknown rating {levels}")
    out = {
        "fetched_at": datetime.now(JST).isoformat(timespec="minutes"),
        "issued": f"{m.group(2)}-{m.group(3)}-{m.group(4)}T{m.group(5)}",
        "url": f"https://data.nadare.jp/avalanche_informations/{m.group(1)}",
        "alpine": levels[0], "treeline": levels[1], "below_treeline": levels[2],
    }
    old = None
    try:
        old = json.load(open("jan.json", encoding="utf-8"))
    except Exception:
        pass
    if old and {k: v for k, v in old.items() if k != "fetched_at"} == {k: v for k, v in out.items() if k != "fetched_at"}:
        print("unchanged:", out["issued"], levels)
        return
    with open("jan.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("saved:", out)


if __name__ == "__main__":
    main()
