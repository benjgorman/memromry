# Changelog

## 1.0.1 (30 December 2026)

- Fills the screen of the other handhelds KNULLI supports, instead of leaving black bars: 720 × 480,
  720 × 720, 1024 × 768 and 1280 × 720. Taller screens show more of each list, and ROM grows. Not yet
  tried on those handhelds. Nothing moves on a 640 × 480 screen.
- Sharp on a television, the TrimUI Brick and the TrimUI Smart Pro: text and pixel art are drawn with
  every pixel the screen has, instead of being enlarged. Not yet seen on a television.

## 1.0.0 (29 December 2026)

First full release. The same as 1.0.0-rc.3, which was tested as a fresh install on an RG35XX H.

## 1.0.0-rc.3 (29 December 2026)

- ROM now appears in the handheld's Tools menu, with box art, a screenshot and a logo. They show up
  after memROMry has been opened once.

## 1.0.0-rc.2 (29 December 2026)

- Meet ROM, the resident memory administrator, with original pixel art, moods that follow how full
  the card is, and opinions.
- New look for every screen: midnight purple, lit panels, pastel bars, and pixel lettering for names
  and headings. Information stays in a plain, readable font.
- ROM's suggestions: forgotten, questionable, heavy, compressed and precious memories, based on the
  ratings, favourites and play history KNULLI has already recorded.
- Protect a game, or dismiss a suggestion, and memROMry remembers. This adds one small settings
  file, the only thing it ever writes.
- Now under the GNU General Public License, version 3, instead of MIT. Changed versions must share
  their source and keep the author credit.
- Options for reduced motion and for turning ROM's comments off.

## 1.0.0-rc.1 (29 December 2026)

First version, confirmed working on an RG35XX H with two cards. A few checks remain, listed in
[docs/PLATFORM.md](docs/PLATFORM.md).

- Storage overview: used, free and total space, with a segmented bar for games, art and video,
  BIOS, saves, themes and other data.
- Storage volumes: one or two cards, each listed once, including a card KNULLI is not using.
- Systems and files: sizes, game and file counts, nested folders, sorting by size, name or
  number of files. Discs and tracks that belong together are shown as one game.
- Native ports are listed as one game at their full size, in the section that launches them, even
  when the game itself is kept in another folder.
- The 100 largest files on the card.
- Health check: empty game files, missing CUE, GDI and M3U references, incomplete copies, and
  measured estimates of the space CHD compression could save.
- Read-only throughout, with no network use.
