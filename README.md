# Yemen Shows

A Nuvio / Stremio add-on that links Yemeni series to the full episodes their own TV channels publish on YouTube.

Add-on address: `https://mjcoding99.github.io/yemen-shows/manifest.json`

- `config.json`: channels and known shows. Add a playlist here to add a show by hand.
- `update.py`: finds new shows and episodes, then rebuilds `docs/`.
- `pick.py`: builds Help Me Choose (`docs/pick`), three random picks for every kind.
- `data/report.json`: what the last update found, including shows on TMDB with no official video yet.

It updates hourly from January to March and daily the rest of the year. TMDB is used for posters and descriptions. This product uses the TMDB API but is not endorsed or certified by TMDB.
