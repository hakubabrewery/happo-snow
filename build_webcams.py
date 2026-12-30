"""Webcam page for the Hakuba Valley ski resorts (CEO, 2026-12-30: "On the weather forecast site, add
a webcam image tab/button at the top").

Reads each resort's own live camera page and writes:

  webcams.html   the page: one still picture per camera, grouped by resort; a tap opens the live view
  webcams.json   the same camera list as data

The page holds no pictures of its own and copies none. Each picture is loaded by the reader's phone
straight from where the resort's camera already publishes it:

  - a camera the resort streams on YouTube: YouTube's own preview picture of the live stream, which
    it renews every few minutes (most cameras print the time on the picture). A tap opens the stream.
  - a panorama camera (panomax.com, used by Goryu and Iwatake): its newest preview picture. A tap
    opens the panorama.
  - a camera the resort shows through skiday.app (Happo's powder meter, four of Tsugaike's): the same
    small frame the resort's own page embeds.

Why a program and not a fixed list: a resort's YouTube stream gets a new address whenever it is
restarted, so the list is read again from the resorts' pages on every run. A resort whose page cannot
be read on one run keeps the cameras read last time. The files are rewritten only when the list has
changed.

Eight of the ten resorts have cameras a program can read (Happo, Hakuba 47, Goryu, Iwatake, Sanosaka,
Tsugaike, Kashimayari, and Jiigatake as a link only). Hakuba 47's own site refuses a program (403): its
camera is read from Hakuba Village's live channel on YouTube instead, the address the CEO gave on
2026-12-30 (youtube.com/watch?v=nzJj0EZxMqg, "Hakuba47 ライブカメラ" on 白馬村ライブチャンネル). That channel
also carries a live camera for Iwatake, shown beside Iwatake's panorama. Norikura's and Cortina's sites
showed no camera on 2026-12-30; those two are named at the foot of the page.

Ten page requests per run. No AI, standard library only. The page has no script.

    python build_webcams.py <output folder>
    python build_webcams.py <output folder> --from <folder of saved pages>   (for testing)

Installed in the public GitHub repository hakubabrewery/happo-snow beside fetch_resort_reports.py,
which it borrows the page's look and the page switch from; .github/workflows/resorts.yml runs it
after the resort reports. The page is hakubabrewery.github.io/happo-snow/webcams.html. This file in
the factory is the original: change it here, then copy it to the repository.
"""
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from fetch_resort_reports import CSS, JAPANESE, JST, RESORTS, esc, get, nav, norm, plain

YT = re.compile(r"youtube(?:-nocookie)?\.com/embed/([\w-]{11})(?![\w-])")

# English for the camera names the resorts give only in Japanese, written by hand on 2026-12-30.
# A name not here is shown as the resort writes it.
CAM_EN = {norm(k): v for k, v in {
    # Happo-One gives its own English for the stream cameras
    "パウダーメーター": "Powder meter (snow stake)",
    # Goryu
    "アルプス平": "Alps-daira panorama", "第2駐車場": "Car park 2", "エスカルプラザ玄関": "Escal Plaza entrance",
    "ゴンドラとおみ駅": "Gondola, Toomi station", "いいもりベースセンター": "Iimori base centre",
    # Tsugaike
    "ゴンドラリフト山頂（栂の森駅）": "Gondola top, Tsuga-no-mori station",
    "ゴンドラリフト山頂積雪計(栂の森駅・スノーステーク）": "Snow stake at the gondola top, Tsuga-no-mori station",
    "栂池自然園と白馬三山": "Tsugaike Nature Park and the three Hakuba peaks",
    "鐘の鳴る丘ゲレンデ": "Kane-no-naru-oka slope", "中央駐車場": "Central car park",
    # Kashimayari
    "中央ゲレンデ": "Central slope", "山頂": "Summit",
}.items()}


def height(text):
    """'1,678m' or '標高1,580m' -> '1,678 m'."""
    m = re.search(r"([\d,]{3,6})\s*m", text or "")
    return m.group(1) + " m" if m else None


def named(ja, en=None, high=None):
    """A camera's name: the resort's own English if it gives one, else ours, else as written. A height
    in brackets at the end of the Japanese name ('第2駐車場（820m）') is taken off and kept."""
    ja = (ja or "").strip()
    m = re.match(r"^(.*?)\s*[（(]\s*([\d,]{3,6})\s*m\s*[）)]$", ja)
    if m:
        ja, high = m.group(1).strip(), high or m.group(2) + " m"
    if en and not JAPANESE.search(en):
        name = en.strip()
    else:
        name = CAM_EN.get(norm(ja), ja)
    return {"name": name, "name_ja": ja if ja != name else "", "height": high}


def from_frame(src, cam, fetch):
    """Fill in how a camera is shown, from the address the resort's page embeds. None if not a camera."""
    src = html.unescape(src or "").strip()
    m = YT.search(src)
    if m:
        cam.update(kind="youtube", id=m.group(1))
    elif re.match(r"https://skiday\.app/[\w-]+/[\w-]+/embed$", src):
        cam.update(kind="frame", url=src)
    elif re.match(r"https://[\w-]+\.panomax\.com/?$", src):
        cam.update(kind="link", url=src.rstrip("/") + "/")
        try:  # the panorama's own page names its newest preview picture
            n = re.search(r"panodata\.panomax\.com/cams/(\d+)/", fetch(src))
            if n:
                cam.update(kind="panorama", picture="https://panodata.panomax.com/cams/%s/preview_og.jpg" % n.group(1))
        except Exception:
            pass  # shown as a link without a picture
    else:
        return None
    return cam


def cams_happo(fetch):
    """Happo-One: five stream cameras, each a named box filled in by a script further down the page,
    and the powder meter from skiday.app."""
    page = fetch("https://www.happo-one.jp/gelande/livecamera/")
    ids = dict(re.findall(r"['\"](livecam\d+)['\"]\s*,[^{]*\{\s*videoId\s*:\s*['\"]([\w-]*)['\"]", page))
    out = []
    for box, ja, en, high in re.findall(
            r'<div id="(livecam\d+)"></div></div>\s*<div class="text-box">\s*<p>(.*?)<br\s*/?>(.*?)</p>\s*'
            r'<p class="elevation">(.*?)</p>', page, re.S):
        if re.fullmatch(r"[\w-]{11}", ids.get(box, "")):
            cam = named(re.sub(r"ライブカメラ$", "", plain(ja)), plain(en), height(plain(high)))
            cam.update(kind="youtube", id=ids[box])
            out.append(cam)
    for ja, high, resort, camera in re.findall(
            r'<div class="text-box">\s*<strong>(.*?)</strong>(.*?)</div>\s*'
            r'<script src="https://skiday\.app/resorts/([\w-]+)/cameras/([\w-]+)\.js', page, re.S):
        cam = named(plain(ja), None, height(plain(high)))
        cam.update(kind="frame", url="https://skiday.app/%s/%s/embed" % (resort, camera))
        out.append(cam)
    return out


def cams_goryu(fetch):
    page = fetch("https://www.hakubagoryu.jp/live-camera/")
    out = []
    for ja, src in re.findall(r'<h2 class="c-title-type04">(.*?)</h2>\s*<div class="c-embed[^"]*">\s*'
                              r'<iframe[^>]*?\s(?:data-src|src)="([^"]+)"', page, re.S):
        cam = from_frame(src, named(plain(ja)), fetch)
        if cam:
            out.append(cam)
    return out


def cams_tsugaike(fetch):
    page = fetch("https://www.tsugaike.gr.jp/snow/livecamera/")
    out = []
    for item in re.findall(r'<li class="livecamera-list__item">(.*?)</li>', page, re.S):
        title = re.search(r'livecamera-list__title">(.*?)</h2>', item, re.S)
        src = re.search(r'<iframe[^>]*?\s(?:data-src|src)="([^"]+)"', item, re.S)
        high = re.search(r'livecamera-list__elevation">(.*?)</p>', item, re.S)
        if title and src:
            cam = from_frame(src.group(1), named(plain(title.group(1)), None, height(plain(high.group(1))) if high else None),
                             fetch)
            if cam:
                out.append(cam)
    return out


def cams_kashimayari(fetch):
    """Kashimayari's slope page: each stream sits under a caption 'ライブカメラ：<where>'."""
    page = fetch("https://www.kashimayari.net/snow/fields/")
    out = []
    for ja, src in re.findall(r'ライブカメラ[：:]\s*([^<]+)<(?:(?!ライブカメラ[：:]).)*?<iframe[^>]*?\s(?:data-src|src)="([^"]+)"', page, re.S):
        cam = from_frame(src, named(plain(ja)), fetch)
        if cam:
            out.append(cam)
    return out


def cams_jiigatake(fetch):
    """Jiigatake embeds its YouTube channel's live stream, whichever it is at the moment: that has no
    fixed address to take a still picture from, so the camera is a link."""
    m = re.search(r'youtube\.com/embed/live_stream\?channel=([\w-]+)', fetch("https://jiigatake.com/"))
    if not m:
        return []
    return [{"name": "Live camera", "name_ja": "", "height": None, "kind": "link",
             "url": "https://www.youtube.com/channel/%s/live" % m.group(1)}]


def cams_sanosaka(fetch):
    """Sanosaka's front page embeds its one camera, which is the one on Hakuba Village's live channel:
    if the resort's page cannot be read, the camera is taken from the channel instead."""
    out = []
    try:
        for box in re.findall(r'class="small-camera-box">(.*?)</section>', fetch("https://sanosaka.jp/"), re.S):
            for src in re.findall(r'<iframe[^>]*?\s(?:data-src|src)="([^"]+)"', box):
                cam = from_frame(src, {"name": "Slope camera", "name_ja": "", "height": None}, fetch)
                if cam:
                    out.append(cam)
    except Exception as e:
        print("  sanosaka: the resort's page was not read (%s: %s)" % (type(e).__name__, e))
    if not out:
        vid = village_camera(fetch, "さのさか")
        if vid:
            out.append({"name": "Slope camera", "name_ja": "白馬村ライブチャンネル", "height": None, "kind": "youtube", "id": vid})
    return out


# Hakuba Village's live channel on YouTube (白馬村ライブチャンネル), which carries one live camera for each of
# several resorts. The CEO gave its Hakuba 47 camera on 2026-12-30. A stream's address changes when it is
# restarted, so the channel's list of streams is read on every run and the camera found by its title.
VILLAGE_CHANNEL = "https://www.youtube.com/channel/UCPldIceiQxfDX-nHAQOem7w/streams"


def village_camera(fetch, piece):
    """The channel's stream that is live now and has `piece` in its title -> its YouTube id, or None.
    Raises if the channel's page cannot be read or no longer lists its streams the way this reads them."""
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", fetch(VILLAGE_CHANNEL), re.S)
    if not m:
        raise ValueError("the channel page carries no list of streams")
    found = []

    def walk(x):
        if isinstance(x, dict):
            v = x.get("lockupViewModel")
            if isinstance(v, dict) and v.get("contentId"):
                title = ((v.get("metadata") or {}).get("lockupMetadataViewModel") or {}).get("title") or {}
                found.append((v["contentId"], title.get("content") or "",
                              "THUMBNAIL_OVERLAY_BADGE_STYLE_LIVE" in json.dumps(v)))
            for k in x.values():
                walk(k)
        elif isinstance(x, list):
            for k in x:
                walk(k)

    walk(json.loads(m.group(1)))
    if not found:
        raise ValueError("no stream found on the channel page")
    for vid, title, is_live in found:
        if is_live and norm(piece) in norm(title) and re.fullmatch(r"[\w-]{11}", vid):
            return vid
    return None


def cams_hakuba47(fetch):
    """Hakuba 47's own site refuses a program; its camera is the one on Hakuba Village's live channel."""
    vid = village_camera(fetch, "Hakuba47")
    if not vid:
        return []
    return [{"name": "Live camera", "name_ja": "白馬村ライブチャンネル", "height": None, "kind": "youtube", "id": vid}]


def cams_iwatake(fetch):
    """Iwatake's front page links its one panorama camera; Hakuba Village's live channel carries a
    second, live one. Either alone is shown if the other cannot be read."""
    out = []
    try:
        m = re.search(r'href="(https://[\w-]+\.panomax\.com/?)"', fetch("https://iwatake-mountain-resort.com/"))
        cam = from_frame(m.group(1), {"name": "Mountain-top panorama", "name_ja": "", "height": None}, fetch) if m else None
        if cam:
            out.append(cam)
    except Exception as e:
        print("  iwatake: the resort's page was not read (%s: %s)" % (type(e).__name__, e))
    try:
        vid = village_camera(fetch, "岩岳")
        if vid:
            out.append({"name": "Live camera", "name_ja": "白馬村ライブチャンネル", "height": None, "kind": "youtube", "id": vid})
    except Exception as e:
        print("  iwatake: the village channel was not read (%s: %s)" % (type(e).__name__, e))
    return out


# resort -> (the page a person opens to see the same cameras, the reader)
CAMERA_PAGES = {
    "happo": ("https://www.happo-one.jp/gelande/livecamera/", cams_happo),
    "hakuba47": (VILLAGE_CHANNEL, cams_hakuba47),
    "goryu": ("https://www.hakubagoryu.jp/live-camera/", cams_goryu),
    "iwatake": ("https://iwatake.panomax.com/", cams_iwatake),
    "sanosaka": ("https://sanosaka.jp/", cams_sanosaka),
    "tsugaike": ("https://www.tsugaike.gr.jp/snow/livecamera/", cams_tsugaike),
    "kashimayari": ("https://www.kashimayari.net/snow/fields/", cams_kashimayari),
    "jiigatake": ("https://jiigatake.com/", cams_jiigatake),
}
# The resorts with no camera a program can read, and why (looked at on 2026-12-30).
NO_CAMERAS = {
    "norikura": "no camera was found on its website",
    "cortina": "no camera was found on its website",
}


def saved_name(url):
    """The file a camera page is kept under in a folder of saved pages (for testing)."""
    return "cams_%s.txt" % re.sub(r"[^a-z0-9]+", "_", url.lower().split("://", 1)[-1]).strip("_")[:90]


def collect(saved=None, previous=None):
    previous = {r["key"]: r for r in (previous or {}).get("resorts", [])}
    pages = {}

    def fetch(url):
        if url not in pages:
            try:
                pages[url] = ((saved / saved_name(url)).read_text(encoding="utf-8", errors="replace")
                              if saved else get(url))
            except Exception as e:
                pages[url] = e
        if isinstance(pages[url], Exception):
            raise pages[url]
        return pages[url]

    resorts, live = [], 0
    for key, name, name_ja, town, site in RESORTS:
        r = {"key": key, "name": name, "name_ja": name_ja, "site": site}
        if key not in CAMERA_PAGES:
            r.update(link=None, cams=[], why=NO_CAMERAS.get(key, "no camera was found on its website"))
            resorts.append(r)
            continue
        link, reader = CAMERA_PAGES[key]
        r["link"] = link
        try:
            cams = reader(fetch)
            if not cams:
                raise ValueError("no camera found on the resort's page")
            r["cams"], r["kept"] = cams, False
            live += 1
        except Exception as e:
            r["cams"] = previous.get(key, {}).get("cams") or []
            r["kept"] = bool(r["cams"])
            print("  %s for %s (%s: %s)" % ("kept the last camera list" if r["cams"] else "no cameras",
                                           key, type(e).__name__, e))
        resorts.append(r)
    return {"collected": datetime.now(JST).strftime("%Y-%m-%d %H:%M"), "resorts": resorts}, live


# The camera cards, on top of the resorts page's look.
CAM_CSS = """
.cams{display:grid;grid-template-columns:1fr;gap:12px;align-items:start}
@media(min-width:600px){.cams{grid-template-columns:1fr 1fr}}
@media(min-width:960px){.cams{grid-template-columns:1fr 1fr 1fr}}
.cam{display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(23,38,64,.9),rgba(13,22,38,.95));
  border-radius:18px;box-shadow:inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden;color:var(--ink);text-decoration:none}
a.cam:focus-visible{outline:2px solid var(--s1);outline-offset:2px}
.pic{display:block;aspect-ratio:16/9;background:#04080f;overflow:hidden}
.pic img{display:block;width:100%;height:100%;object-fit:cover;color:var(--ink-2);font-size:12px}
.pic.wide{aspect-ratio:1200/630}
.pic.frame{aspect-ratio:4/3}
.pic iframe{display:block;width:100%;height:100%;border:0}
.pic.none{display:flex;align-items:center;justify-content:center;color:var(--link);font-size:13.5px;aspect-ratio:16/5}
.cap{display:flex;flex-wrap:wrap;gap:2px 10px;align-items:baseline;padding:10px 14px 12px}
.cap b{font-size:15px;font-weight:750;line-height:1.25}
.cap small{font-size:11.5px;color:var(--ink-2)}
.cap .go{margin-left:auto;font-size:12px;color:var(--link);white-space:nowrap}
.rhead{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin:10px 2px -4px}
.rhead h2{margin:0;font-size:20px;font-weight:800;letter-spacing:-.01em;text-transform:none;color:var(--ink)}
.rhead h2 small{font-weight:400;font-size:11.5px;color:var(--ink-2);margin-left:8px}
.rhead a{font-size:12.5px}
.rhead .late{font-size:12px;color:var(--s2);font-weight:650}
.none-list{font-size:13.5px;color:#c3d0e6;line-height:1.6;padding:0 2px}
"""


def card(resort, cam):
    label = "%s, %s" % (resort["name"], cam["name"])
    small = " · ".join(x for x in (cam.get("height"), cam.get("name_ja")) if x)

    def cap(go):
        return ('<span class="cap"><b>%s</b>%s%s</span>'
                % (esc(cam["name"]), "<small>%s</small>" % esc(small) if small else "",
                   '<span class="go">%s</span>' % go if go else ""))

    if cam["kind"] == "youtube":
        # YouTube's preview of the live stream. Its 640 by 480 size has black bands above and below the
        # 16:9 picture; the 16:9 box crops exactly those.
        return ('<a class="cam" href="https://www.youtube.com/watch?v=%s" target="_blank" rel="noopener">'
                '<span class="pic"><img loading="lazy" referrerpolicy="no-referrer" '
                'src="https://i.ytimg.com/vi/%s/sddefault_live.jpg" alt="%s: the picture could not be loaded"></span>%s</a>'
                % (esc(cam["id"]), esc(cam["id"]), esc(label), cap("Watch live")))
    if cam["kind"] == "panorama":
        return ('<a class="cam" href="%s" target="_blank" rel="noopener">'
                '<span class="pic wide"><img loading="lazy" referrerpolicy="no-referrer" src="%s" '
                'alt="%s: the picture could not be loaded"></span>%s</a>'
                % (esc(cam["url"]), esc(cam["picture"]), esc(label), cap("Open the panorama")))
    if cam["kind"] == "frame":
        return ('<div class="cam"><span class="pic frame"><iframe loading="lazy" src="%s" title="%s" '
                'referrerpolicy="no-referrer" allowfullscreen></iframe></span>%s</div>'
                % (esc(cam["url"]), esc(label), cap("")))
    return ('<a class="cam" href="%s" target="_blank" rel="noopener"><span class="pic none">No still picture: '
            'open the live camera</span>%s</a>' % (esc(cam["url"]), cap("Open")))


def page(data):
    d = datetime.strptime(data["collected"], "%Y-%m-%d %H:%M")
    with_cams = [r for r in data["resorts"] if r["cams"]]
    out = ['<!DOCTYPE html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           '<meta name="robots" content="noindex, nofollow">',
           '<title>Hakuba webcams</title>',
           '<meta name="claude:search" content="Webcam pictures from the Hakuba Valley ski resorts in Nagano, Japan, '
           'on one page: Happo-One, Hakuba 47, Goryu, Iwatake, Sanosaka, Tsugaike, Kashimayari and Jiigatake. Each picture is '
           'a recent still from the resort\'s own live camera; tap it to watch the camera live.">',
           '<style>%s%s</style>' % (CSS, CAM_CSS), '</head>', '<body>', '<main>',
           nav("webcams.html"),
           '<header>', '<h1>Hakuba webcams</h1>',
           '<p>%d cameras at %d resorts. Each picture comes straight from the resort\'s own live camera and is '
           'usually a few minutes old; most cameras print the time on the picture. Tap a picture to watch it '
           'live. Reload the page for newer pictures.</p>'
           % (sum(len(r["cams"]) for r in with_cams), len(with_cams)),
           '</header>']
    for r in with_cams:
        out.append('<div class="rhead"><h2>%s<small>%s</small></h2><a href="%s" target="_blank" rel="noopener">'
                   '%s</a>%s</div>'
                   % (esc(r["name"]), esc(r["name_ja"]), esc(r["link"]),
                      "Hakuba Village's live channel" if r["link"] == VILLAGE_CHANNEL else "Resort's camera page",
                      '<span class="late">camera page not read on the last check: this is the list from before</span>'
                      if r.get("kept") else ""))
        out.append('<div class="cams">%s</div>' % "".join(card(r, c) for c in r["cams"]))
    rest = [r for r in data["resorts"] if not r["cams"]]
    if rest:
        out.append('<div class="rhead"><h2>Not shown</h2></div>')
        out.append('<p class="none-list">%s</p>' % "<br>".join(
            '<a href="%s" target="_blank" rel="noopener">%s</a>: %s.'
            % (esc(r["site"]), esc(r["name"]),
               esc(r.get("why") or "its camera page could not be read")) for r in rest))
    out.append('<footer><span>The pictures are not kept or copied by this page: your phone loads each one from where '
               'the resort\'s camera already publishes it. A camera streamed on YouTube shows YouTube\'s own preview '
               'of the live stream, renewed every few minutes; a panorama shows its newest preview; the powder '
               'meter and four of Tsugaike\'s cameras are the same small frames the resorts\' own pages show. A '
               'picture that looks old (see the time printed on it) means the camera or its stream has stopped. '
               'Hakuba 47\'s camera, and the live one at Iwatake, are the ones on Hakuba Village\'s own live '
               'channel on YouTube.</span>'
               '<span>The list of cameras is read again from the resorts\' own pages each time the resort reports '
               'are checked, because a stream gets a new address when it is restarted. Camera list last changed '
               '%s %d %s, %s Japan time.</span></footer>'
               % (d.strftime("%a"), d.day, d.strftime("%b %Y"), d.strftime("%H:%M")))
    out += ['</main>', '</body>', '</html>']
    return "\n".join(out) + "\n"


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    folder = Path(argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    saved = Path(argv[argv.index("--from") + 1]) if "--from" in argv else None
    old = None
    try:
        old = json.loads((folder / "webcams.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = None
    data, live = collect(saved, old)
    if not live and not any(r["cams"] for r in data["resorts"]):
        print("FAILED: no camera page could be read on this run and there is no earlier list; nothing written.")
        return 1
    if old and old.get("resorts") == data["resorts"]:
        checked, data["collected"] = data["collected"], old.get("collected") or data["collected"]
        built = page(data)
        target = folder / "webcams.html"
        if target.exists() and target.read_text(encoding="utf-8") == built:
            print("Checked %s: the camera list has not changed since %s." % (checked, data["collected"]))
        else:
            target.write_text(built, encoding="utf-8")
            print("Checked %s: the camera list has not changed since %s; the page was rebuilt because the "
                  "program changed." % (checked, data["collected"]))
        return 0
    (folder / "webcams.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "webcams.html").write_text(page(data), encoding="utf-8")
    print("Collected %s: %d cameras at %d resorts (%d camera pages read on this run)."
          % (data["collected"], sum(len(r["cams"]) for r in data["resorts"]),
             sum(1 for r in data["resorts"] if r["cams"]), live))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
