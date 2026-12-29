# Guide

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

## ROM's suggestions

| | What is in it |
|---|---|
| **Forgotten memories** | Big games last played more than six months ago |
| **Questionable memories** | Big games rated 2.5 out of 5 or less |
| **Heavy memories** | Games taking up far more than their share |
| **Compressed memories** | Disc games that could shrink without losing anything |
| **Precious memories** | Favourites, regulars, games with saves, and anything you protect |

Ratings, favourites and play history come from what KNULLI has already recorded on your card.

- **Unknown is not a fault.** Games without a rating or a play date are never called bad or
  forgotten. Scraping in KNULLI fills in missing ratings.
- **Small games are left in peace.** Only games big enough to matter are suggested.
- **You have the last word.** Protected games are never suggested, and dismissed suggestions stay
  away. You can undo both in Options, where you can also keep ROM still or turn his comments off.

## Reading the numbers

- **Sizes are space used on the card.** That can be more than the file size, because exFAT cards hand
  out space in blocks. The details screen shows both.
- **Units are decimal**, like the label on the card: 1 GB is 1,000,000,000 bytes.
- **A system's total includes its art and videos.** The overview lists those separately.
- **"Not scanned"** is space in use that memROMry could not match to a file, such as folders it was
  refused access to.
- **"Possibly incomplete"** means the file is shorter than its own header says, or its name shows an
  interrupted copy. Compare it with your backup before replacing it.

## What it saves

One small settings file, `system/configs/memromry/settings.json`, and only when you change an option,
protect a game or dismiss a suggestion.

When you open it, it also asks KNULLI's menu to show ROM's box art beside memROMry in Tools. That
changes only memROMry's own entry, and keeps any picture you have chosen yourself.

## Removing it

Delete `memROMry.sh`, the `memROMry` folder and `images/memROMry-*.png` from `roms/tools`, and
`system/configs/memromry` if it is there.
