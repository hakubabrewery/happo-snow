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
Japan time, from 1 December to 7 May. Each run reads the resorts' own reports on the Hakuba Valley
site (hakubavalley.com/weather, 20 page requests) and commits `resorts.html`, `resorts.json` and
`resort-update-log.csv` only when a report has changed. All figures belong to the resorts; this page
only puts them side by side for personal use.

Each resort's card has a small outline map with every lift drawn in its status colour. The map lines
(`resort-maps.json`, made once by `build_resort_maps.py`) are lift lines and ski runs from
OpenStreetMap, (c) OpenStreetMap contributors, available under the Open Database License
(openstreetmap.org/copyright). The runs are drawn only for bearings: the reports do not say which
runs are open.
