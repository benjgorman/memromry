# Design notes

memROMry should feel like the inventory screen of a small, well-made game that happens to be about
storage. One screen size, 640 × 480, drawn at native resolution and scaled to fit other displays.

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
