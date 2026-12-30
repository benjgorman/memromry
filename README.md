# memROMry

**More room for ROMs.** A read-only storage analyser for [KNULLI](https://knulli.org) handhelds. It shows what is
using the space on your SD card and suggests where you could get some back.

![Overview: ROM, a small pink brain, beside the space used and a breakdown by category](docs/screenshots/overview.png)

Your guide is **ROM**, a small brain with big feelings about storage. If you would rather have the numbers without the
commentary, you can turn his comments off in Options.

## Features

- **Storage breakdown.** See how much space is used by games, artwork and videos, BIOS files, saves and themes. Browse
  by system and folder, sort by size, name or number of files, or list the 100 largest files.
- **Multi-disc games and ports counted properly.** Discs and tracks that belong together appear as one game, and a
  port includes its data folder.
- **Health check.** Finds empty game files, disc files that a CUE, GDI or M3U names but that aren't there, and copies that
  look incomplete.
- **Suggestions.** Lists games you may not need on the card, and disc images that could be compressed.

| | |
|---|---|
| ![Systems sorted by size](docs/screenshots/systems.png) | ![The five kinds of suggestion](docs/screenshots/suggestions.png) |

### It cannot delete or modify your games

memROMry has no option to delete, move, rename or compress anything. If you agree with a suggestion, you make the change
yourself, on a computer or in KNULLI.

It saves one small settings file, and asks KNULLI to show its box art in the Tools menu. It never goes online.

### How the suggestions work

Every suggestion explains why the game was listed and how much space you could recover. It also says whether save files
were found.

| Category | What it lists |
|---|---|
| **Forgotten memories** | Large games last played more than six months ago |
| **Questionable memories** | Large games rated 2.5 out of 5 or lower |
| **Heavy memories** | Games that take up a large share of the card, or are much bigger than others for the same system |
| **Compressed memories** | Disc images that could be converted to CHD or CSO, with an estimate of the space saved |
| **Precious memories** | Favourites, games you play often, games with saves and games you have protected. These are listed for reference, not removal |

- **Favourites and games you play often** are never suggested for removal. They can still appear as compression
  opportunities.
- **Games with saves** can be suggested, but the details tell you about any save files found so that you can back them up.
- **Protected games** are never suggested for removal or compression. You can also dismiss individual suggestions.
- **Missing information is not held against a game.** Ratings and play history come from KNULLI's own game lists. A game
  without them is treated as unknown, not as unplayed or badly rated.

The [guide](docs/GUIDE.md) covers the controls, how sizes are calculated and how to remove memROMry.

## Install

There is nothing else to install: memROMry uses the Python and Pygame that come with KNULLI.

1. Download the zip from [Releases](https://github.com/benjgorman/memromry/releases) and unzip it on your computer.
2. Open its `roms/tools` folder, and copy everything inside (`memROMry.sh`, the `memROMry` folder and the `images` folder)
   into `roms/tools` on your card:
   - **Over the network, with one or two cards:** in the `share` folder. Turn on SAMBA in KNULLI first, as described in
     [KNULLI's network guide](https://knulli.org/play/add-games/network-transfer/).
   - **One card, in a card reader:** on the `SHARE` partition.
   - **Two cards, in a card reader:** on the second card.
3. On the handheld, press **Start**, then choose **Game settings** and **Update gamelists**.
4. Open **Tools** and choose **memROMry**. Its box art appears after you have opened it once.

If your computer cannot read the card, it may be formatted as ext4. Use the network instead.

If there is already an `images` folder in `roms/tools`, merge the two, so that your other tools keep their pictures.

To update, do the same again and replace the old files. Your settings are kept.

## Testing and compatibility

I have only been able to test memROMry on my own Anbernic RG35XX H, running KNULLI Scarab with two SD cards. KNULLI is the
only firmware it supports.

The layout adapts to 720 × 480, 720 × 720, 1024 × 768 and 1280 × 720 screens, but I have only simulated those on a desktop
computer. Single-card setups and external displays have not been tested on a real device either.

I would particularly like to hear from:

- RG CubeXX, RG34XX and TrimUI Brick owners
- anyone using a single SD card
- anyone using an external display

Please [open an issue](https://github.com/benjgorman/memromry/issues) to say what worked and what didn't, with your
handheld and KNULLI version.

## Development

With Python 3.12, this opens the interface on your computer, using a sample card of fictional games:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python dev/desktop.py
```

[AGENTS.md](AGENTS.md) describes the code and the other commands, including tests and packaging.

## Related projects

[eManuAL](https://github.com/benjgorman/emanual) is a reader for the game manuals on your handheld, with text search for
scanned pages. It also runs on KNULLI and is installed in the same way.

## Licence

The code and artwork, including ROM, are under [GPL-3.0](LICENSE). If you share a changed version, you must share its
source and [keep the credit](NOTICE) to Benjamin Gorman. A mention of [@benjgorman](https://github.com/benjgorman) on
GitHub is welcome too, but not required.

The DejaVu fonts have [their own licence](memromry/fonts/LICENSE_DEJAVU.txt).

## Acknowledgements

- memROMry was developed with AI assistance, using [Claude Code](https://claude.com/product/claude-code).
- The games in the screenshots are fictional. No games or BIOS files are included.
- memROMry is not affiliated with KNULLI or Anbernic.
