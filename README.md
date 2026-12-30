# memROMry

**More room for ROMs.** See what is filling the card in your retro handheld, on the handheld itself.
Made for the **Anbernic RG35XX H** running **KNULLI Scarab**.

![Overview: ROM, a small pink brain, beside the space used and a breakdown by category](docs/screenshots/overview.png)

Your guide is **ROM** (it rhymes with Ron), a small brain with big feelings about storage.

- See your space by category, system and file.
- Find empty, incomplete and missing game files.
- Get suggestions for what you could live without, with the reasons.

It never changes your games and never goes online.

| | |
|---|---|
| ![Systems sorted by size](docs/screenshots/systems.png) | ![The five kinds of suggestion](docs/screenshots/suggestions.png) |

## Install

1. Download the zip from [Releases](https://github.com/benjgorman/memromry/releases).
2. Unzip it, and copy everything in its `roms/tools` folder into `roms/tools` on your card. That is in
   the `share` folder over the network, or on your second card.
3. On the handheld, press **Start**, then **Game settings** and **Update gamelists**.
4. Open **Tools** and choose **memROMry**. Its box art appears once you have opened it.

It should also run on KNULLI's other handhelds and fill their screens, such as the RG CubeXX, the RG34XX and the
TrimUI Brick. Nobody has tried it on one yet, so please [say how it goes](https://github.com/benjgorman/memromry/issues).

The buttons are shown on every screen. The [guide](docs/GUIDE.md) explains the numbers, the
suggestions and how to remove it.

## Develop

With Python 3.12, this opens a pretend card full of invented games:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python dev/desktop.py
```

[AGENTS.md](AGENTS.md) covers the code and the other commands.

## Licence

[GPL-3.0](LICENSE), code and artwork. If you share a changed version, share its source and
[keep the credit](NOTICE) to Benjamin Gorman. Please tag [@benjgorman](https://github.com/benjgorman)
too, because it would be lovely to see it. The DejaVu fonts have
[their own licence](memromry/fonts/LICENSE_DEJAVU.txt).

Not affiliated with KNULLI or Anbernic. Includes no games or BIOS files.
