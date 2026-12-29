# Looking up ratings online

**Recommendation, 29 December 2026: not now.** memROMry stays fully offline. KNULLI's own scraper already
fills in missing ratings, asks permission in its own menu and stores the result on the card, where
memROMry reads it. No outside service we looked at is clearly better for an open-source project with
no accounts, keys or hosting.

## What the card already has

On the test handheld, 61 of 69 games had a rating without memROMry doing anything. For the rest,
scraping in KNULLI is the simplest answer, and it brings artwork as well.

## What we looked at

| Source | Useful? | What stands in the way |
|---|---|---|
| [ScreenScraper](https://www.screenscraper.fr/webapi2.php) | Yes, this is where KNULLI's ratings come from | Needs developer credentials, which an open-source app cannot keep secret, and has limits per user |
| [TheGamesDB](https://api.thegamesdb.net/) | No | Its `rating` is the age rating, not a score. Needs a key with a monthly allowance |
| [IGDB](https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/) | Yes | Needs a Twitch client secret, so it would need a server we would have to run and pay for |
| [Hasheous](https://github.com/gaseous-project/hasheous) | Most promising | Open source and needs no key, but it is one small community service, and matching sends file hashes |
| [libretro-database](https://github.com/libretro/libretro-database) | Barely | Works offline and is CC BY-SA 4.0, but has only a handful of magazine scores |
| [Wikidata](https://query.wikidata.org/) | Partly | Free to use, but about one game in seven has a review score: 205 of 1,431 for SNES, 65 of 412 for N64 |
| LaunchBox metadata | Unknown | We found no published licence |

## If we look again

Hasheous is the one to ask. All of this would have to be true first:

1. Its maintainers are happy for memROMry to use it, and the terms of the ratings allow it.
2. It is off until someone turns it on, and the screen says what will be sent and to whom.
3. It never sends ROM files, save data or play history. File hashes reveal which games someone has,
   so that has to be said plainly.
4. Results are kept on the card, so each game is looked up once.
5. Everything still works without it, and a missing answer is still "unknown".
