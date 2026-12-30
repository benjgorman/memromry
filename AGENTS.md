# Working on memROMry

A small, read-only storage analyser for retro handhelds. Python 3.12 and Pygame 2.5.2, with no
other dependencies. Reliability, simplicity and usability come before features.

## Commands

    python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/python -m pytest -q            # under half a minute
    .venv/bin/python dev/desktop.py          # interface with a pretend card
                                             # --scenario single, full, empty, blank or missing
                                             # --root /path/to/card reads a real one
                                             # --size 720x720 for another handheld's screen
    .venv/bin/python dev/screenshots.py      # redraw docs/screenshots
    .venv/bin/python dev/art/build.py        # redraw ROM, the icons and the lettering
    .venv/bin/python dev/package.py          # build the release zip

## Layout

| File | Job |
|---|---|
| `memromry/platforms.py` | The only place that knows firmware paths and buttons |
| `memromry/volumes.py` | Which cards exist and how full they are |
| `memromry/systems.py` | System names and playable file types |
| `memromry/library.py` | Reads the card into a tree; assigns categories |
| `memromry/launchers.py` | Finds the game folder behind a port's launch script |
| `memromry/games.py` | Groups discs, tracks and playlists into games |
| `memromry/health.py` | Finds problems and possible savings |
| `memromry/gamelist.py` | Ratings, favourites and play history recorded by EmulationStation |
| `memromry/memories.py` | The rules behind ROM's suggestions |
| `memromry/prefs.py` | Options, protected and dismissed games. The only module that writes |
| `memromry/rom.py` | ROM's moods and everything he says |
| `memromry/worker.py` | Runs all of the above on a background thread |
| `memromry/pad.py` | Controller input to actions |
| `memromry/sprites.py` | Loads the pixel art and plays ROM's animations |
| `memromry/ui.py` | Fonts, colours and drawing |
| `memromry/screens.py` | Each screen |
| `memromry/app.py` | Main loop and navigation |
| `images/` | Box art and logo for the menu, also built by `dev/art/build.py` |
| `memromry/art/` | Built by `dev/art/build.py`. Change the drawings there, never the PNGs |
| `dev/` | Desktop mode, synthetic card, screenshots, packaging. Never shipped |

`platforms` to `worker` must not import Pygame, and neither must `rom`. `ui` must not know about storage.

## Rules

- **Never change the library.** memROMry writes one file, its own settings, from `prefs.py`, and only
  when the user changes something. No caches, logs or compiled files. A test enforces it.
- **Leave the menu alone**, except that `memROMry.sh` may ask it, at 127.0.0.1 only, to show our
  pictures beside our own entry.
- **Never follow symbolic links.** Never use the network.
- **Count every byte once.** Each file has one category and belongs to one list entry.
- **Report only what files prove.** A health check needs evidence, and unknown is not a fault. A
  missing rating or play date is `None` and must never count against a game.
- **Suggestions only suggest.** Give the reasons, the space and the saves, and leave favourites,
  regulars and protected games alone.
- **ROM speaks once per screen** and never blocks input. New lines must fit the bubble; a test checks.
- **Keep the interface thread off the card.** Reading happens in the worker.
- **Lay screens out from `canvas.wide` and `canvas.tall`**, never `WIDTH` or `HEIGHT`, which are only the
  smallest canvas. Tests draw every screen at each size in `demo.SCREENS`.
- **Draw through the canvas's own methods.** They turn those measurements into the screen's real pixels, so
  nothing is enlarged afterwards. Anything that has to touch `canvas.surface` goes through `canvas.spot`.
- Every text colour pairing needs 7:1 contrast, and colour is never the only cue.
- After changing a screen, run `dev/screenshots.py` and look at the result.

## Licence

GPL-3.0-only, plus the credit in `NOTICE`. New source files start with the same two lines as the
others. Do not bring in code or artwork that the GPL does not allow.

## Adding a firmware

Add a `Platform` to `platforms.py` and recognise it in `detect()`. Batocera shares KNULLI's folder
layout and configuration files. ROCKNIX uses different paths, so check `folders`,
`es_systems` and `es_input`. Record findings in `docs/`, as `PLATFORM.md` does for KNULLI.

## Out of scope for 1.0

Duplicate detection, orphaned artwork, save management, report exports, compression tools, online
lookups (see `docs/ENRICHMENT.md`) and anything else that modifies files.
