# memROMry

**More room for ROMs.** See what is filling the card in your retro handheld, on the handheld itself.
No computer, no SSH, no taking the card out.

![Overview: ROM, a small pink brain, beside the space used and a breakdown by category](docs/screenshots/overview.png)

Your guide is **ROM** (it rhymes with Ron), the resident memory administrator. He is a small brain
with big feelings about storage.

![ROM happy, worried, panicking, reading, confused, searching, thinking and hugging a heart](docs/screenshots/rom.png)

Made for the **Anbernic RG35XX H** running **KNULLI Scarab**.

> **Release candidate.** Confirmed working on a real RG35XX H with two cards. The [checklist](docs/PLATFORM.md#to-verify-on-the-handheld) lists what is left to check.

## What it does

- Shows used, free and total space, split into games, art and video, BIOS, saves, themes and other data.
- Lists every system by size, name or number of files, and lets you browse the files inside.
- Shows discs and tracks that belong together as one game.
- Finds the 100 largest files.
- Checks for empty game files, missing discs and incomplete copies.
- Estimates how much space compressing disc games would save, by testing small samples of each one.
- Suggests what you could live without, and tells you why.
- Works with one or two cards, and shows games left behind on a card KNULLI is not using.

**It never touches your games.** memROMry does not change, move or delete them, and never goes
online. The only thing it saves is one small settings file, and only when you change an option,
protect a game or dismiss a suggestion.

| | |
|---|---|
| ![Systems sorted by size](docs/screenshots/systems.png) | ![Files in one system](docs/screenshots/files.png) |
| ![The five kinds of suggestion](docs/screenshots/suggestions.png) | ![One suggestion explained](docs/screenshots/suggestions-detail.png) |
| ![Health check summary](docs/screenshots/health.png) | ![A nearly full card, with ROM panicking](docs/screenshots/state-full.png) |

*Screenshots use invented games.*

## Install

1. Download `memROMry-…-knulli.zip` from the Releases page.
2. Unzip it, and copy everything in its `roms/tools` folder into `roms/tools` on your card. That is in
   the `share` folder over the network, or on your second card.
3. On the handheld, press **Start**, then choose **Game settings** and **Update gamelists**.
4. Open **Tools** and choose **memROMry**.

To remove it, delete `memROMry.sh` and the `memROMry` folder from `roms/tools`, and the settings in
`system/configs/memromry` if there are any.

## ROM's suggestions

| | What is in it |
|---|---|
| **Forgotten memories** | Big games last played more than six months ago |
| **Questionable memories** | Big games rated 2.5 out of 5 or less |
| **Heavy memories** | Games taking up far more than their share |
| **Compressed memories** | Disc games that could shrink without losing anything |
| **Precious memories** | Favourites, regulars, games with saves, and anything you protect |

These are plain rules, not guesswork. Ratings, favourites and play history come from what KNULLI has
already recorded on your card, and each suggestion shows its reasons, the space involved and whether
there is save data to think about.

- **Unknown is not a fault.** Games without a rating or a play date are never called bad or
  forgotten. The lists tell you how many there are. Scraping in KNULLI fills in missing ratings.
- **Small games are left in peace.** Only games big enough to matter are suggested.
- **You have the last word.** Protect a game and it will never be suggested. Dismiss a suggestion and
  it stays away. You can undo both in Options.

Options also has reduced motion, which keeps ROM still, and a switch for his comments.

## Controls

| Button | Action |
|---|---|
| D-pad or left stick | Move |
| A | Open, or protect a game on its details screen |
| B | Back, or exit from the first screen |
| X | Change sorting, or dismiss a suggestion |
| Y | Rescan |
| L1 / R1 (or L2 / R2) | Previous or next page |
| Menu + Start | Exit |

## Reading the numbers

- **Sizes are space used on the card.** That can be more than the file size, because exFAT cards hand
  out space in blocks. The details screen shows both.
- **Units are decimal**, like the label on the card: 1 GB is 1,000,000,000 bytes.
- **A system's total includes its art and videos.** The overview lists those separately.
- **"Not scanned"** is space in use that memROMry could not match to a file, such as folders it was
  refused access to.
- **"Possibly incomplete"** means the file is shorter than its own header says, or its name shows an
  interrupted copy. Compare it with your backup before replacing it.

## Try it on a computer

You need Python 3.12.

```bash
git clone https://github.com/benjgorman/memromry.git
cd memromry
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python dev/desktop.py
```

This opens a pretend card full of invented games. Use the arrow keys, A, B, X, Y and Page Up/Down.

| Command | Purpose |
|---|---|
| `dev/desktop.py --scenario single` | Also `dual`, `full`, `empty`, `blank` and `missing` |
| `dev/desktop.py --root /path/to/card` | Read a real card or folder |
| `-m pytest` | Run the tests |
| `dev/screenshots.py` | Redraw the screenshots |
| `dev/art/build.py` | Redraw ROM, the icons and the lettering |
| `dev/package.py` | Build the release zip in `dist/` |

[AGENTS.md](AGENTS.md) explains the code, and [docs/PLATFORM.md](docs/PLATFORM.md) covers how KNULLI works.
[docs/DESIGN.md](docs/DESIGN.md) describes the look, and ROM.

## Later

Possible future additions: duplicate games, orphaned artwork, save management, exported reports,
compression tools, and support for Batocera and ROCKNIX. [docs/ENRICHMENT.md](docs/ENRICHMENT.md)
explains why memROMry does not look up ratings online.

## Licence

memROMry is free software under the [GNU General Public License, version 3](LICENSE). That covers the
code and the artwork, including ROM.

- **Share changes openly.** If you share a changed version, share its source code under the same licence.
- **Keep the credit.** Leave "memROMry by Benjamin Gorman" and the link to this page in the source and
  on the About screen. The [NOTICE](NOTICE) has the exact terms.
- **Say hello.** Please tag [@benjgorman](https://github.com/benjgorman) when you share your version.
  It isn't a condition, but it would be lovely to see it.

The bundled DejaVu fonts have [their own free licence](memromry/fonts/LICENSE_DEJAVU.txt).
memROMry is not affiliated with KNULLI or Anbernic, and includes no games or BIOS files.
