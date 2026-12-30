# Happo One snow forecast

A one-page snow forecast for Happo One, Hakuba. It fetches the latest runs of nine weather models
(via Open-Meteo) and Yr (MET Norway) in the browser each time it is opened. No server, no data stored.

The page also shows the Japan Avalanche Network's latest Hakuba rating (data.nadare.jp) when one has
been issued in the last two days, with a link to the full bulletin. A GitHub Action
(`.github/workflows/jan.yml`) runs `fetch_jan.py` four times each morning, 05:30 to 08:30 Japan time:
one request to the network's Hakuba list, saved as `jan.json`, committed only when it changes.

## Hakuba resorts this morning

`resorts.html` is a second page: the morning reports of the ten Hakuba Valley ski resorts on one
screen (new snow, depth, temperature, weather, and every lift's status). A GitHub Action
(`.github/workflows/resorts.yml`) runs `fetch_resort_reports.py` every 15 minutes from 06:30 to 10:30
Japan time and then on the hour from 11:00 to 16:00, from 1 December to 7 May. Each run reads the resorts' own reports on the Hakuba Valley
site (hakubavalley.com/weather, 20 page requests), and each resort's run list on the resort's own
website (9 more), and commits `resorts.html`, `resorts.json` and `resort-update-log.csv` only when a
report or a run list has changed. All figures belong to the resorts; this page only puts them side by
side for personal use.

Each resort's card has a small outline map with every lift drawn in its status colour. The map lines
(`resort-maps.json`, made once by `build_resort_maps.py`) are lift lines and ski runs from
OpenStreetMap, (c) OpenStreetMap contributors, available under the Open Database License
(openstreetmap.org/copyright).

The runs each resort's own website says are open are shaded on its map, and the resort's whole run
list is written out under the map with the time the resort gives for it. Nine of the ten resorts
publish a run list a program can read; Cortina does not. A run is shaded only where the map's line
carries a name that plainly matches the resort's name for it (the `RUNS` table in
`build_resort_maps.py`). OpenStreetMap names none of the runs at Goryu or Hakuba 47: there each line
was matched to its name by eye, from the piste map Goryu publishes for both resorts (the `RUN_LINES`
table), and the page says so under those two maps. Nothing is worked out from the lifts: a run is
shown open only because the resort's list says so.

At the top of the page a small chart shows fresh snow over the last 6, 12, 24 and 48 hours at the
Japan Meteorological Agency's Hakuba and Otari weather stations, the snow lying on the ground, and
the temperature at Hakuba (Otari has no thermometer). The page reads these from the agency itself
each time it is opened, with the page's one script, so they are live at any hour. 48 hours is the
agency's 24-hour figure added to its 24-hour figure of the day before.

Each resort's card also says which of its key lifts were not seen running the day before (Happo's
Alpen and Skyline, Hakuba 47's Line C, Goryu's gondola, Tsugaike's Tsuga 2, Norikura's lifts 10 and
11, Cortina's lifts 4 and 5). No resort publishes yesterday's record, so every run writes what it saw
of those lifts into `lift-days.json` (the last ten days). A lift is named only if no check that day
found it running and at least one check fell between 10:00 and 15:00; a lift that ran only between
two checks would be missed, and the page says so.

Under the title the page shows the Japan Avalanche Network's most recent Hakuba rating with the day
and time it was issued, read from `jan.json` each time the page is opened. The resorts job runs
`fetch_jan.py` as well, so the rating is as new as the latest run.

## Hakuba webcams

`webcams.html` is a third page: one still picture per camera from the resorts' own live cameras,
grouped by resort. `build_webcams.py` reads each resort's camera page on every run of the resorts job
(10 page requests) and writes `webcams.html` and `webcams.json`, because a YouTube stream gets a new
address whenever it is restarted. No picture is kept or copied here: the reader's phone loads each one
from where the resort's camera already publishes it (YouTube's own preview of the live stream, a
panomax.com panorama's newest preview, or the skiday.app frame the resort's own page embeds). A tap
opens the live view. Hakuba 47's own site refuses a program, so its camera is the one on Hakuba
Village's live channel on YouTube; the same channel gives Iwatake a live camera beside its panorama,
and Sanosaka's when that resort's own page cannot be read. Norikura's and Cortina's sites showed no
camera on 30 December 2026; those two are named at the foot of the page.

## iPhone widget

`widget.js` is a Home Screen widget for the free Scriptable app on iPhone and iPad: new snow in cm for
today and the two days after (Japan dates) at the top, middle and base of Happo One. It makes one request
to Open-Meteo about once an hour for the same nine models as the forecast page and works the figures out
the same way (each hour's precipitation turned into snow or rain by its temperature, added up by day for
each model, the middle model shown), so its figures agree with the page's cards and its "Next 3 days"
tile. A tap opens the forecast page. `widget.html` is the page to send to a friend: a button that copies
the script, and the steps to add the widget. The widget reads nothing from the phone and sends nothing
anywhere but the weather request. Weather data by Open-Meteo.com (CC BY 4.0).
