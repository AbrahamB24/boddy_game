# Monster-Prompts für Gemini (Nano Banana)

> Veraltet. Aktuelle Prompts: `Monster_Prompts_Gemini.docx` (aus `tool/monster_prompts/make_docx.js`).

## Ablauf pro Monster

| Schritt | Anhängen | Prompt | Ergebnis |
|---|---|---|---|
| 1 | Stilbild (grüne Katze) | Prompt S1 (**nur hier etwas ändern**) | S1 schräg vorne + hinten |
| 2 | Bild aus 1 | Turnaround | S1 Bauplan |
| 3 | Bild aus 1 | Prompt S2 | S2 schräg vorne + hinten |
| 4 | Bild aus 3 | Turnaround | S2 Bauplan |
| 5 | Bilder aus 1 und 3 | Prompt S3 | S3 schräg vorne + hinten |
| 6 | Bild aus 5 | Turnaround | S3 Bauplan |

- Alles im selben Gemini-Chat, höchste verfügbare Auflösung (2K/4K).
- Erst wenn dir das Stilbild gefällt, den Turnaround machen.
- Bilder als PNG speichern, z. B. `docs/refs/<tier>/s1_stil.png`, `s1_plan.png` usw.

## Starter zuerst

Es ändert sich nur das Aussehen; Name, Typ und Werte bleiben.

**Pflanze (Vineguard)** – deine grüne Katze ist bereits das S1-Stilbild. Direkt mit dem
Turnaround (Schritt 2) und Prompt S2 weitermachen.

**Feuer (Emberkit, heute ein Tiger)**

```text
TYPE: Fire
ANIMAL: tiger
EXTRA IDEA: a flame-shaped hair tuft, a collar of flame-shaped fur tufts, a tail tip shaped like a flame, dark tiger stripes
```

**Wasser (Tidelord, heute eine Robbe)**

```text
TYPE: Water
ANIMAL: seal pup
EXTRA IDEA: a wave-shaped crest, a collar of shell and fin shapes, a fish-like tail fin
```

## Prompt S1

Nur die drei Zeilen unter SETTINGS ändern.

```text
SETTINGS
TYPE: Plant        (Fire, Ice, Plant, Lightning, Water, Stone, Light, Shadow)
ANIMAL: cat
EXTRA IDEA: auto   (or describe your own fantasy element)

Create an ORIGINAL voxel creature for a monster-collecting game: stage 1 of 3, a baby creature inspired by the ANIMAL above, with the elemental TYPE above. It must not resemble any existing franchise character.

STYLE: Use the attached image ONLY as a style reference (voxel size relative to the creature, soft studio lighting, smooth stepped curves, colour shading in patches, camera angle). Do not copy the creature in it.

VOXELS: Perfect cubes, all exactly the same size, aligned to one single grid. No tilted or rotated blocks, no smooth surfaces. The creature is about 48 voxels tall.

STAGE 1 PROPORTIONS: really cute and baby-like. Huge round head (about half of the total height), tiny round body, short stubby limbs that fit the animal (legs with small paws, or flippers), small tail.

FACE: two large glossy dark eyes, each with exactly one small white highlight voxel, small nose, tiny smiling mouth (closed), soft pink blush cheeks, light face mask.

FANTASY ELEMENT: exactly one clear, solid voxel feature on the head, neck and/or tail that shows the TYPE. If EXTRA IDEA is "auto", pick from:
Fire: flame-shaped tuft and tail tip, orange/red/yellow, warm cream belly
Ice: crystal shards and a frost ruff, pale blue/white/teal
Plant: leaf sprout and petal collar, leaf green/yellow/cream
Lightning: zigzag crest and tail, yellow/violet
Water: fins and wave-shaped crest, blue/aqua/white
Stone: rock plates and pebble horns, sandstone brown/grey/moss
Light: halo-like sun rays attached to the head, ivory/gold
Shadow: hooked crescent tufts, deep purple/indigo with pale accents

RULES: Everything is physically attached to the body, nothing floats. No particles, no glow, no smoke, no transparent parts. Neutral resting pose, all limbs clearly separated from each other and fully visible. Tail held away from the body.

IMAGE: 16:9. The same creature twice: left a three-quarter front view facing left, right a three-quarter back view, seen slightly from above. Plain flat dark charcoal background. No text, no floor, no shadow on the ground.
```

## Prompt S2

```text
Create STAGE 2 of 3 of the creature in the attached image: its evolution, a young adult.

It must be clearly recognisable as the same creature (same colour palette, face colours, eye colour, fantasy element) but the evolution must be obvious at a glance:
- clearly bigger: about 72 voxels tall (stage 1 was 48), with the SAME voxel size, so it shows much more detail
- head smaller in relation to the body (about one third of the total height), longer body, longer and stronger limbs with visible claws or fin edges
- eyes still friendly but narrower and more confident, mouth closed
- the fantasy element has grown: larger, more layers, and spreads to one new body part
- one new feature that hints at stage 3

Same style, voxel rules, camera angles, layout and background as the attached image. Everything is attached, nothing floats, no particles, no glow. Neutral resting pose, limbs clearly separated.
```

## Prompt S3

```text
Create STAGE 3 of 3, the final evolution of the creature in the attached images (stage 1 and stage 2).

It must feel truly powerful and majestic, a legendary final form, while staying recognisably the same creature (same colour palette, eye colour, fantasy element):
- much bigger: about 100 voxels tall (stage 2 was 72), with the SAME voxel size
- small head in relation to the body (about one quarter of the total height), broad chest, muscular limbs, large claws or fins
- fierce, focused eyes, strong brow, mouth closed
- the fantasy element is now huge and dominant: a mane, wings, armour or a multi-part tail made of solid voxels
- richer secondary colour and a few bright accent voxels

Same style, voxel rules, camera angles, layout and background as before. Everything is attached, nothing floats, no particles, no glow. Proud pose, resting firmly on one ground line, limbs clearly separated.
```

## Turnaround (für jede Stufe gleich)

```text
Make a technical model sheet of EXACTLY the creature in the attached image. Do not redesign anything: same shape, same colours, same voxel count, same details.

IMAGE: square 1:1, a 2x2 grid with four views:
top left: exact FRONT view
top right: exact LEFT SIDE view (creature facing left)
bottom left: exact BACK view
bottom right: exact TOP view (head pointing down)

CAMERA: strictly orthographic, zero perspective. In front, side and back views no top faces or side faces are visible: every voxel appears as a flat square. All views use the identical scale and the identical voxel size in pixels. Front, side and back stand on the same ground height within their row, and the same body parts line up.

LIGHTING: completely flat, even colours, no shadows, no ambient occlusion, no gradients, no highlights.

BACKGROUND: solid pure magenta #FF00FF everywhere. No grid lines, no labels, no text, no floor.

Neutral symmetrical standing pose, identical in all four views.
```
