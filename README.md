# Wall of Manuscripts

[![Wall of Manuscripts: a world map of the manuscript collections in the guide](assets/og.png)](https://servantsofknowledge.github.io/wall-of-manuscripts/)

**The world's manuscript libraries and oriental research institutes on one map and one wall, with the reading rooms, exhibitions and online collections where anyone can meet them.**

It is a sister of **[Wall of Archives](https://servantsofknowledge.github.io/wall-of-archives/)**, **[Wall of Galleries](https://servantsofknowledge.github.io/wall-of-galleries/)**, **[Wall of Libraries](https://servantsofknowledge.github.io/wall-of-libraries/)** and **[Wall of Museums](https://servantsofknowledge.github.io/wall-of-museums/)**, part of the **[Grand Wall of GLAM](https://servantsofknowledge.github.io/grand-wall-of-glam/)**, and is built the same way: one static site, no account, no ads, works offline after the first visit.

## What you can do with it

| You want to… | Where to go |
|---|---|
| See every manuscript collection on a world map, zoom into a city | **Map** |
| Browse hand-picked collections by region, as a wall of boxes | **Wall** |
| Filter by kind: oriental research institutes, national and state, university, monastery/temple/mosque, royal and family, digital | The chips under the tabs |
| Find exhibitions, lectures and manuscript days this month and next | **Events** |
| Read manuscripts online, join a digitisation project | **Events → Any time** |
| Get a surprise, stamp a manuscript passport, find collections near you | **Surprise me**, **Passport**, **Map → Manuscripts near me** |

Links are shareable: `#map`, `#events`, and `#a-bori` opens one place.

## Layers

- **The world map** (`data/world-manuscripts.json`, built by `tools/world_manuscripts.py`): places on Wikidata that hold at least one manuscript item (collection P195 or location P276 of anything that is a manuscript, Q87167 or a subclass), plus institutions whose name or description says manuscript or oriental research. Refreshed weekly by `.github/workflows/world-manuscripts.yml`, which also adds cities, states, photos and logos.
- **IIMA rows** (`data/iima.json`, `tools/iima.py manuscripts`): manuscript and oriental institutes on IIMA Archives' [Archives on India](https://archives.iima.ac.in/archives_on_india.html) that Wikidata lacks; refreshed in the same weekly job.
- **The wall** (`data/manuscripts.json`, built by `tools/manuscripts.py`): a hand-picked list, India first, from the Oriental Research Institute in Mysuru, BORI and the Sarasvati Mahal to the Matenadaran, Timbuktu's family libraries, St Catherine's and the Vatican. Each has a short description, often one treasure to look for, and how to visit.

All data work runs in GitHub Actions (weekly map, daily news, photo copies, logos): nothing needs to be run by hand.

## Run it

Any static server: `python3 -m http.server` in this folder, then open http://localhost:8000. Published by GitHub Pages from the root of the main branch.

## Add a collection or an event

Add a row to `A` (or an event to `DAYS`) in `tools/manuscripts.py`, run `python3 tools/manuscripts.py`, and open a pull request. Places added on Wikidata reach the map at the next weekly refresh.

## Licence

Code: MIT. Data: see [LICENSE-DATA.md](LICENSE-DATA.md).
