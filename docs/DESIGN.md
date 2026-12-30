# Design notes

memROMry should feel like the inventory screen of a small, well-made game that happens to be about
storage. It is designed for 640 × 480, and other screens get the same design with more room.

## The look

- **Backdrop.** Midnight purple in stepped bands, with a few dim pixel stars.
- **Panels.** Softly lit from above, with stepped pixel corners. Glows are kept for the selected
  item, the logo and ROM.
- **Type.** Information is set in DejaVu Sans at 16 and 18 pixels, and nothing is smaller than 16.
  memROMry's own pixel lettering is for the logo, titles, button names and the big number. Titles it
  cannot spell use DejaVu Sans Bold.
- **Contrast.** Every text pairing has at least 7:1 (WCAG AAA), enforced by a test.
- **Selection.** A lighter panel, pink border, glow, arrow and bold text, so it never depends on colour.
- **Categories.** Each has a fixed colour *and* its own texture, and its size is always written out.
  In bar order: `#7ddcb4 #ffb27a #7cbcff #ff8fbe #ead26c #a98fff`. Neighbours were checked for
  colour-vision separation. They are paler than chart colours usually are, which is why the textures
  and labels matter.
- **Long names.** Shortened in the middle, because the end holds the region, disc and type. The
  details screen shows the full name. Nothing scrolls by itself.
- **Units.** Decimal, so a card sold as 128 GB reads as about 128 GB.

## Other screens

The picture always has as many pixels as the screen, so nothing is left black and nothing is enlarged
afterwards. Layouts are measured in larger units where the pixels are small, and `ui.enlargement` chooses
how much larger:

| Screen | Measured as | Each unit | |
|---|---|---|---|
| 640 × 480 | 640 × 480 | 1 pixel | The original |
| 720 × 480 | 720 × 480 | 1 pixel | A little wider |
| 720 × 720 | 720 × 720 | 1 pixel | Taller: 11 rows in a list instead of 7 |
| 1024 × 768 | 683 × 512 | 1.5 pixels | Its pixels are very small |
| 1280 × 720 | 853 × 480 | 1.5 pixels | Wider. Also what KNULLI gives us on a television |

It goes up in halves because everything is drawn in squares of two pixels. At 1.5 they are exactly three,
so the pixel art stays square, and text is set at the larger size rather than stretched. eManuAL does the
same. A screen smaller than 640 × 480 gets a reduced picture.

It is never measured as less than 640 × 480, so there is always at least that much room. Two things change
on a taller screen: ROM grows on the overview, in whole steps, and the six slots under him become tiles
with larger pictures.

| 720 × 720 | 1280 × 720 |
|---|---|
| ![The overview on a square screen](screenshots/overview-720x720.png) | ![The overview on a wide screen](screenshots/overview-1280x720.png) |

## ROM

A squat pink brain with stubby limbs and mint boots. His eyes are plain dark shapes, with no whites
or highlights, and his brows, mouth and arms do the acting. He is drawn in code by `dev/art/rom.py`
from shared parts, so he looks the same in every pose, and is always scaled in whole steps.

| When | ROM |
|---|---|
| Under 80% full | Happy |
| 80% full | Worried |
| 95% full, or under 1 GB free | Panicking |
| Scanning | Glasses and a clipboard |
| Scan finished | One jump |
| Empty or missing files | Magnifying glass |
| Card not found | Scratching his head |

He stands large on the overview and while working. Everywhere else he sits small on a shelf in the
corner, where he covers nothing.

**Motion.** Breathing, blinking and swinging his legs. Only the area around him is redrawn, and
nothing waits for him. Reduced motion holds one picture and skips the jump.

## Words

Information comes first and stays plain. Say what was found and what to do about it. Use "possibly"
where the evidence allows doubt, and call estimates estimates.

ROM is the only one who jokes. He is dry, slightly neurotic, and fond of the card.

- He says one line when a screen opens, and another only if you protect or dismiss something.
- He never repeats a line until he has used every other one for that situation.
- He never carries information that is not also written elsewhere, so his comments can be turned off.
- He jokes about himself and the storage. He is never unkind about someone's games or habits.
