# Happo One snow forecast

A one-page snow forecast for Happo One, Hakuba. It fetches the latest runs of nine weather models
(via Open-Meteo) and Yr (MET Norway) in the browser each time it is opened. No server, no data stored.

The page also shows the Japan Avalanche Network's latest Hakuba rating (data.nadare.jp) when one has
been issued in the last two days, with a link to the full bulletin. A GitHub Action
(`.github/workflows/jan.yml`) runs `fetch_jan.py` four times each morning, 05:30 to 08:30 Japan time:
one request to the network's Hakuba list, saved as `jan.json`, committed only when it changes.
