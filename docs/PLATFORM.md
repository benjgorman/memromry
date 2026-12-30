# Platform notes: KNULLI Scarab on the RG35XX H

Findings that shaped memROMry, gathered before it was written. Paths refer to
[knulli-linux](https://github.com/knulli-cfw/knulli-linux) at tag `20260511`, the Scarab release.
Most of this comes from reading KNULLI's source and documentation. The versions, card mounts, button
map and scan were then confirmed over SSH on an RG35XX H running Scarab 2026/05/11, and the display
and buttons by hand. The checklist at the end shows what is left.

## Why Python and Pygame

Everything needed is already in the firmware, so the download is small and there is nothing to
compile.

| Component | Version | Source |
|---|---|---|
| Python | 3.12.8 | `buildroot` submodule, `package/python3/python3.mk` |
| Pygame | 2.5.2 | `batocera` submodule, `package/batocera/emulators/python-pygame2` |
| SDL | 2.32.8, with a custom framebuffer driver | `buildroot`, and `board/allwinner/h700/patches/sdl2` |
| Kernel | 4.9.170 | `configs/knulli-h700.board` |

Pygame is selected for every KNULLI target except H3 (`package/system/knulli-system/Config.in`).

## Existing utilities

- **OD Commander** ships with KNULLI. It is a two-panel file manager that can show disk totals
  and the size of a selection, but has no overview by system.
- **Pocket Curator** and **EmuDrop** are community Python tools for adding and removing games.
- We found no existing tool that shows what is using the space, so memROMry fills a gap.

## Decisions and constraints

**Launch from Tools, not from the Pygame menu.** `roms/tools/*.sh` is a standard KNULLI system
that starts scripts exactly as Ports does (`generators/sh/shGenerator.py`). The Pygame menu also
runs a key mapper that turns every button into a key press *as well as* a joystick event, so each
press would count twice. As a second safeguard, memROMry ignores the keyboard on the handheld
whenever a controller is present.

**Buttons come from KNULLI's own table.** `es_input.cfg` maps the RG35XX H by the printed label:

| Button | ID | | Button | ID |
|---|---|---|---|---|
| A | 3 | | L1 / R1 | 7 / 8 |
| B | 4 | | L2 / R2 | 13 / 14 |
| X | 6 | | Start / Menu | 10 / 11 |
| Y | 5 | | D-pad | hat 0 |

memROMry reads that file at start-up, using KNULLI's own matching order. The table above is only
a fallback. Menu + Start exits, as elsewhere in KNULLI.

**Screens differ, and the button maps are already there.** From KNULLI's `knulli-resolution` script: the RG34XX and
RG34XX SP are 720 × 480, the RG CubeXX is 720 × 720, and the other H700 handhelds are 640 × 480. The
RG28XX's panel is upright, but KNULLI's SDL turns it and reports 640 × 480. The TrimUI Brick (1024 × 768)
and Smart Pro (1280 × 720) sizes come from muOS's device list. `es_input.cfg` has a map for each of them by
printed label, so no other handheld needs one here.

**Only one card holds games at a time.** `/userdata` is either the SHARE partition of card 1 or
the whole of card 2 (`board/fsoverlay/etc/init.d/S11share`). With two cards, card 2 is mounted at
`/var/knullifs`, bound to `/userdata`, and may also appear under `/media`. memROMry removes the
repeats, and lists an unused SHARE partition separately because it often still holds old games.

**A failed card looks like an empty one.** If no card can be mounted, KNULLI puts `/userdata` in
memory. memROMry recognises that and reports a storage problem.

**exFAT wastes space on small files.** Space is handed out in clusters, often 128 KB, so a 40 KB
game can take 128 KB. memROMry shows space used on the card, and the file size in the details
view. exFAT also has no symbolic links; ext4 cards can have them, and they are never followed.

**PortMaster mounts things inside the library.** Bind mounts and runtime images under `/userdata`
would be counted twice, so they are skipped.

**Game counts follow EmulationStation.** File types come from KNULLI's `es_systems.cfg`, plus any
`es_systems_*.cfg` in the user's settings, which native ports use to add their own sections. Media,
hidden and `assets` folders are ignored for counting, as in EmulationStation's `SystemData.cpp`.
There is one difference: discs named `(Disc 1)`, `(Disc 2)` count as one game even without a playlist.

**A port's launcher and its data live apart.** The menu lists a small `.sh` file; the game can be
beside it, outside `roms`, or behind a second launcher in Ports. All the launchers seen so far change
into the game's folder before starting it, so memROMry reads the script (it never runs it) and counts
that folder with the launcher. If a game is in both a console's section and Ports, the console's
section counts it. A folder used by several different games, or one with a job of its own such as
`saves`, is left where it is. A launcher that finds its folder some other way is listed by itself.

**Play history lives in `gamelist.xml`, and gaps mean nothing.** EmulationStation leaves out every
value that is still at its default, so an unplayed game and a game with lost history look the same.
memROMry treats both as unknown.

| Tag | Meaning |
|---|---|
| `rating` | 0 to 1, from the scraper. ScreenScraper's mark out of 20, divided by 20. `-1` is no rating |
| `playcount`, `gametime` | Times started, and seconds played |
| `lastplayed` | `YYYYMMDDTHHMMSS`, from the handheld's clock, which can be wrong |
| `favorite` | `true`, or missing |

Changes made since the list was last written wait in `system/configs/emulationstation/recovery`. Each
one names the size of the list it belongs to, and is ignored if that no longer matches, by
EmulationStation and by memROMry. Dates before 2024 are ignored too, because KNULLI did not exist yet.

**The menu needs to be told about pictures.** EmulationStation shows a picture only if the game list
names one; it looks for matching files by itself only when "Search for local art" is on, and that is
off by default. Editing `gamelist.xml` while the menu is running is unsafe, because the menu writes it
too. Instead, `memROMry.sh` uses the menu's own local interface (`127.0.0.1:1234`), which other devices
cannot reach by default. It sets three pictures, because themes differ: `thumbnail` is box art, `image`
is a screenshot and `marquee` is a logo. The Art Book Next theme on box art shows only `thumbnail`.

**Some empty files are normal.** KNULLI ships zero-byte launchers such as `sdlpop.sdlpop`, so
types like that are never reported as broken.

**SDL has no off-screen driver.** KNULLI's build leaves out `dummy`, so the full interface cannot be
tested over SSH while the menu is running. Drawing to a surface without a display does work.

## To verify on the handheld

Confirmed over SSH on 29 December 2026, with an exFAT second card holding 7,500 files:

- [x] Used and free space match `df /userdata`.
- [x] A two-card setup is labelled correctly, with the double mount listed once.
- [x] exFAT reports real disk use.
- [x] Ports kept outside `roms` and behind a second launcher match `du` for their folders.
- [x] The button map is found for the built-in controls and for an 8BitDo SN30 Pro.
- [x] First scan 6 seconds and health check 5; about 1 second each once cached. Peak memory 41 MB.
- [x] Drawing a screen takes about 10 ms.

Confirmed again for 1.0.0-rc.2, off screen, on the same card:

- [x] Reads ratings for 61 games, play dates for 28 and saves for 18, out of 69 games.
- [x] Drawing a screen takes 7 to 21 ms, and a frame of ROM's animation up to 1.4 ms. Peak memory 48 MB.

Confirmed again on 30 December 2026, off screen, on the same handheld:

- [x] Drawing the overview takes 21 ms at 640 × 480 and 48 ms at 1280 × 720, the size of a television. A list
      takes 14 and 27 ms.

Confirmed on the handheld's own screen, installing the public 1.0.0-rc.3 download from scratch:

- [x] memROMry is listed after **Update gamelists**, opens with A and closes with B.
- [x] ROM's box art appears after the first time it is opened, and stays after the menu reloads.

Confirmed by hand on the same device:

- [x] memROMry opens from Tools.
- [x] The buttons do what the footer says.

Still to check by hand:

- [ ] Menu + Start exits, and the menu returns normally.
- [ ] A single-card setup is labelled correctly.
- [ ] ROM's animations are smooth, and a protected game is still protected after a restart.
- [ ] Scrolling stays smooth while the health check is running.
- [ ] Game counts are close to the counts shown in the KNULLI menu.
- [ ] Text is comfortable to read at arm's length.
- [ ] Sleep and wake while memROMry is open.

Still to check on other handhelds, none of which we have:

- [ ] RG34XX, RG CubeXX, TrimUI Brick and TrimUI Smart Pro: the picture fills the screen, and the buttons do
      what the footer says.
- [ ] TrimUI Brick and Smart Pro: moving through a list is smooth.

And on a television, from any handheld with HDMI:

- [ ] The picture fills the screen, and text and pixel art are sharp.
- [ ] Plugging the cable in or out while memROMry is open leaves it usable.

If it closes straight away, the reason is in `/tmp/memromry.log` until the next restart.
