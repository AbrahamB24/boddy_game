// Builds docs/Monster_Prompts_Gemini.docx: ready-to-paste Gemini prompts for all 30 monsters.
// Run: node tool/monster_prompts/make_docx.js
const fs = require('fs');
const path = require('path');

// [nr, rarity, german animal, names, english animal, body note, colours, S1 element, S2 change, S3 change]
const TYPES = [
  ['Feuer', 'Fire', [
    [1, 'Starter', 'Roter Panda', 'Kindlet/Blazepaw/Pyrelord', 'red panda', 'four short legs with paws', 'warm orange-red, dark brown legs, cream face', 'a flame-shaped hair tuft, a collar of flame-shaped fur tufts and a flame-shaped tail tip, all in yellow and orange', 'the flame collar becomes two layers and flames spread to the paws; small flame tufts on the ears hint at the final mane', 'a huge blazing mane, a very long thick ringed tail ending in a large flame shape, flame armour on the shoulders'],
    [2, 'Common', 'Salamander', 'Cindle/Ashscale/Lavazard', 'salamander', 'four short legs, long tail', 'charcoal black skin, orange belly', 'a row of small ember-coloured crest plates from head to tail', 'taller crest, orange lava cracks across the back', 'a massive crest of molten-looking rock plates, lava cracks over the whole body, a heavy club tail'],
    [3, 'Uncommon', 'Phönix', 'Emberchick/Pyrewing/Solphoenix', 'phoenix chick', 'two legs, two small wings', 'scarlet and orange with a golden belly', 'a flame-shaped head crest and three short flame-shaped tail feathers', 'larger wings with flame-shaped tips, longer tail feathers', 'a magnificent phoenix with wide raised flame wings, a tall crown crest and very long trailing tail feathers resting on the ground'],
    [4, 'Rare', 'Stier', 'Embull/Forgehorn/Volcanox', 'bull calf', 'four sturdy legs with hooves', 'dark reddish brown, cream muzzle', 'two small horns coloured like hot metal and a little volcano-shaped hump with an orange top', 'longer curved horns, a bigger volcano hump with lava streaks running down', 'enormous forged horns, a volcano on the back, rock armour with lava seams, huge shoulders'],
  ]],
  ['Wasser', 'Water', [
    [5, 'Starter', 'Axolotl', 'Bubbli/Ripplotl/Abyssotl', 'axolotl', 'four short legs, flat tail', 'soft aqua blue with a white belly', 'six coral-pink frilly gills around the head and a wave-shaped crest', 'longer branching gills, a tall wave crest running down the back, a fin on the tail', 'a majestic crown of huge coral gills, a great wave-shaped sail on the back, a long powerful finned tail, deep ocean blue'],
    [6, 'Common', 'Ente', 'Puddlo/Wavebill/Maelmallard', 'duckling', 'two legs with webbed feet, small wings', 'pale blue with white cheeks, orange bill', 'a curling wave-shaped hair tuft and a small fin tail', 'a bigger wave crest, fin-shaped wing tips', 'a proud large water bird with a sweeping wave crest, broad fin-like wings and a tail shaped like a breaking wave'],
    [7, 'Uncommon', 'Hai', 'Finnip/Reefang/Tsunagor', 'baby shark', 'stands on two strong front fins and a curled tail, clearly able to walk on land', 'slate blue with a white belly', 'an oversized dorsal fin and a tiny shell on the nose', 'a larger notched dorsal fin, shell plates on the shoulders, visible small teeth', 'a huge armoured shark with a towering dorsal fin, thick shell and coral armour, massive front fins'],
    [8, 'Rare', 'Schildkröte', 'Shellip/Coralback/Atollon', 'sea turtle hatchling', 'four flipper-like legs', 'teal skin, sand-coloured shell', 'a small pink coral branch and a starfish on the shell', 'several corals and shells growing on a larger shell', 'a giant turtle carrying a whole coral reef with rocks, palm sprout and shells on its shell'],
  ]],
  ['Pflanze', 'Plant', [
    [9, 'Starter', 'Katze', 'Sprigli/Blossar/Floraleon', 'kitten', 'four short legs with paws', 'leaf green with a cream face', 'a leaf sprout on the head, a collar of yellow petals and a tail ending in leaves', 'a fuller two-layer petal collar, a longer vine tail with more leaves, leaf tufts on the legs', 'a great lion-like blossom mane of large petals, a thick vine tail with big leaves, flowers along the back'],
    [10, 'Common', 'Igel', 'Burrlet/Bramblespike/Thicketor', 'hedgehog', 'four tiny legs', 'light brown face and belly, moss green back', 'short leaf-shaped spines with a few red berries', 'longer thorny spines, more berry clusters, bramble vines around the legs', 'a large bear-sized hedgehog with a dense thicket of thorn branches, berries and blossoms on its back'],
    [11, 'Uncommon', 'Frosch', 'Padpip/Lilyhop/Bogbloom', 'frog', 'squatting on four limbs with round toes', 'bright green with a pale yellow belly', 'a lily pad hat with a small closed pink bud', 'the bud opens into a water lily, lily pads on the back', 'a huge sturdy frog with a giant open lotus on its back, reed stalks and hanging moss'],
    [12, 'Rare', 'Hirsch', 'Fawnleaf/Grovestag/Eldergrove', 'fawn', 'four slender legs with hooves', 'warm tan fur with cream spots, green accents', 'two tiny antler buds with fresh leaves', 'branching antlers with leaves and small pink blossoms, a leaf ruff on the chest', 'an ancient stag whose antlers are a wide blossoming tree crown, bark armour on the legs, moss cape'],
  ]],
  ['Eis', 'Ice', [
    [13, 'Common', 'Wolf', 'Frosnip/Rimefang/Glaciwolf', 'wolf puppy', 'four short legs with paws', 'white and pale blue fur', 'a small ice crystal tuft on the head and a frosty neck ruff', 'a mane of ice crystals, crystal spikes on the tail', 'a huge wolf with a full mane of large ice crystals, crystal armour on the forelegs'],
    [14, 'Common', 'Eule', 'Flurrix/Sleetwing/Blizzowl', 'owlet', 'two legs, two wings', 'snow white with light blue patches', 'a ring of snowflake-shaped feathers attached around the face', 'larger wings with icicle tips, two feather horns', 'a grand snow owl with wide raised wings edged in ice blades and a large snowflake crest'],
    [15, 'Uncommon', 'Pinguin', 'Waddlit/Crystwaddle/Icemperor', 'penguin chick', 'two legs, two flippers', 'navy blue back, white belly, orange beak and feet', 'a tiny ice crystal crown', 'a taller crown, a short cape of crystal plates', 'an emperor penguin with a towering ice crown, a long cape of large crystals reaching the ground'],
    [16, 'Epic', 'Mammut', 'Mammini/Frosttusk/Everfrost', 'baby mammoth', 'four thick legs, short trunk', 'blue-grey shaggy fur', 'two tiny ice tusks and a snowy hair tuft', 'longer curved ice tusks, ice plates on the back', 'a colossal mammoth with enormous curved ice tusks and a glacier with sharp peaks on its back'],
  ]],
  ['Blitz', 'Lightning', [
    [17, 'Common', 'Eichhörnchen', 'Zipnut/Voltail/Stormsquirl', 'squirrel', 'four limbs, sitting upright', 'golden yellow with a cream belly', 'a big zigzag lightning-shaped tail in yellow and violet', 'a larger double zigzag tail, pointed violet ear tufts', 'a large agile squirrel with a gigantic multi-forked lightning tail arching over its head, violet markings'],
    [18, 'Common', 'Corgi', 'Joltpup/Arcbark/Voltbark', 'corgi puppy', 'four very short legs', 'yellow-orange and white', 'oversized ears with zigzag tips and a lightning-shaped chest tuft', 'a jagged lightning collar, forked tail', 'a powerful hound with a spiky storm mane, huge forked ears and lightning-shaped armour on the legs'],
    [19, 'Rare', 'Falke', 'Sparrik/Voltalon/Tempestor', 'falcon chick', 'two legs with talons, two wings', 'deep violet with yellow chest', 'a zigzag crest and small jagged wing tips', 'longer jagged wings, lightning-shaped tail feathers', 'a fierce storm falcon with huge raised wings shaped like lightning bolts and a tall forked crest'],
    [20, 'Epic', 'Nashorn', 'Boltino/Amperhorn/Stormrhino', 'baby rhino', 'four thick short legs', 'slate violet with a light belly', 'a short yellow coil-shaped horn and two small yellow crystals on the back', 'a longer spiral horn, a row of crystal batteries along the spine', 'a massive armoured rhino with a giant forked lightning horn and tall crystal pylons on its back'],
  ]],
  ['Stein', 'Stone', [
    [21, 'Common', 'Gürteltier', 'Pebbdillo/Rollrock/Bastillo', 'armadillo', 'four short legs', 'sandstone brown with a pink-beige face', 'a shell of smooth rounded stone plates and a pebble tail tip', 'thicker layered rock plates, a rock club on the tail', 'a walking fortress with heavy stone bastion plates, small battlement-like peaks and a huge tail club'],
    [22, 'Uncommon', 'Maulwurf', 'Digrit/Oreclaw/Geodrill', 'mole', 'two big front paws, two small hind feet', 'dark grey-brown with a pink nose', 'oversized stone claws and one small crystal on the back', 'larger crystal claws, a cracked geode opening on the back', 'a huge burrowing beast with massive drill-like crystal claws and a large open geode full of crystals on its back'],
    [23, 'Epic', 'Gorilla', 'Cobblet/Boulderfist/Monolord', 'baby gorilla', 'walks on knuckles', 'grey stone skin with mossy patches', 'round pebble fists and a flat rune stone on the chest in a brighter colour', 'big boulder fists, rock shoulder pads with carved runes', 'a titan gorilla with enormous carved monolith fists, standing stones rising from its shoulders and back'],
    [24, 'Legendary', 'Drache', 'Gravelo/Terradrake/Worldwyrm', 'baby dragon', 'four legs, tiny wings', 'earth brown and ochre with green moss', 'a few small rock spikes with a tiny tree on the back and stubby horns', 'larger rocky wings, a mountain ridge along the back with several little trees', 'an immense world dragon carrying a whole mountain landscape on its back with peaks, trees and cliffs, huge stone horns and wings'],
  ]],
  ['Licht', 'Light', [
    [25, 'Common', 'Hase', 'Glimhop/Lumihare/Solhare', 'bunny', 'four legs, sitting', 'ivory white with soft gold', 'long ears ending in bright golden crystals', 'longer ears with larger crystals, a crystal tail', 'a tall elegant hare with very long crystal ears, a golden chest ruff and crystal blades on the legs'],
    [26, 'Rare', 'Pferd', 'Shimmerfoal/Aurasteed/Celestallion', 'foal', 'four slender legs with hooves', 'pearl white with pastel rainbow accents', 'a small prism crystal horn and a short pastel mane', 'a longer horn, small wings, a flowing mane', 'a celestial winged unicorn with a long prism horn, wide layered wings and a long flowing mane and tail'],
    [27, 'Legendary', 'Löwe', 'Sunling/Radiamane/Solarex', 'lion cub', 'four short legs with paws', 'warm cream and gold', 'a small mane shaped like sun rays attached around the face and a sun-shaped tail tip', 'a larger double ring of sun-ray mane, golden paw guards', 'a sovereign lion with an enormous sunburst mane, golden armour plates and a crown of attached sun rays'],
  ]],
  ['Schatten', 'Shadow', [
    [28, 'Common', 'Maus', 'Gloomsqueak/Duskrat/Nightnibbler', 'mouse', 'four tiny legs, long tail', 'dusky purple with pale lavender belly', 'large round ears with crescent moon markings and a tail ending in a crescent blade', 'longer tail with a bigger crescent, a small ragged cape of fur', 'a lean shadow rat with huge notched moon ears, a hooded fur mantle and a large scythe-like tail'],
    [29, 'Uncommon', 'Oktopus', 'Inklet/Umbrapus/Noctkraken', 'octopus', 'resting on thick short tentacles, clearly able to walk on land', 'deep indigo with violet suckers', 'two tiny horns and a single eye-shaped marking on the forehead', 'a horn crown, longer curled tentacles with eye-shaped patterns', 'a towering kraken with a large horn crown, thick coiled tentacles covered in eye patterns'],
    [30, 'Rare', 'Rabe', 'Dusklet/Gloomraven/Nocturnox', 'raven chick', 'two legs, two wings', 'black with indigo and violet sheen', 'a hooked crest and a small bone-white forehead mask', 'sickle-shaped wing tips, a larger half mask', 'a huge raven lord with broad raised sickle wings, a full bone mask with horns and long blade tail feathers'],
  ]],
];
const RARITY_DE = { Legendary: 'Legendär' };

const STYLE_RULES = 'VOXELS: Perfect cubes, all exactly the same size, aligned to one single grid. No tilted or rotated blocks, no smooth surfaces. Every voxel has exactly ONE colour on all of its faces; only light and shadow change its tone.';
const SOLID = 'Everything is physically attached to the body, nothing floats. No particles, no glow, no smoke, no transparent parts.';
const LAYOUT = 'IMAGE: 16:9. The same creature twice: left a three-quarter front view facing left, right a three-quarter back view, seen slightly from above. Plain flat dark charcoal background. No text, no floor, no shadow on the ground.';

function s1(el, m) {
  return [
    `Create an ORIGINAL voxel creature for a monster-collecting game: stage 1 of 3, a baby creature inspired by a ${m[4]}, element ${el}. It must not resemble any existing franchise character.`,
    'STYLE: Use the attached image ONLY as a style reference (voxel size relative to the creature, soft studio lighting, smooth stepped curves, colour shading in patches, camera angle). Do not copy the creature in it.',
    `${STYLE_RULES} The creature is about 48 voxels tall.`,
    `PROPORTIONS: really cute and baby-like. Huge round head (about half of the total height), tiny round body. Body: ${m[5]}.`,
    'FACE: two large glossy dark eyes, each with exactly one small white highlight voxel, small nose or beak, tiny happy closed mouth, soft blush cheeks.',
    `COLOURS: ${m[6]}.`,
    `FANTASY ELEMENT (solid voxels): ${m[7]}.`,
    `RULES: ${SOLID} Neutral resting pose, all limbs clearly separated from each other and fully visible.`,
    LAYOUT,
  ];
}
const IDENTITY = 'IMPORTANT: Use the attached image ONLY for identity (colour palette, markings, eye colour, element) and for the voxel art style. Do NOT copy its body shape, proportions, face or pose. Draw a completely new body.';
function s2(m) {
  return [
    `Create STAGE 2 of 3 of the creature in the attached image: it has evolved from a baby into a TEENAGER, a young ${m[4]}-like creature.`,
    IDENTITY,
    'BODY (must look completely different from the baby):',
    '- head much smaller: only about 30% of the total height (the baby had 50%), with a visible neck and a longer snout or beak',
    '- long, slim, athletic body, clearly stretched; limbs about twice as long in relation to the body',
    '- dynamic, lively pose with chest up, a bit lanky and cheeky, like a young fighter',
    '- FACE: smaller almond-shaped eyes with slanted brows, confident smirk, NO blush cheeks, no round baby face',
    `- ELEMENT: at least three times as large as on the baby. ${m[8]}`,
    'SIZE: about 72 voxels tall with small voxels, so it shows far more detail than the baby.',
    `TEST: the silhouette alone must be recognisably different from the baby. If it looks like a bigger baby, it is wrong.`,
    `${STYLE_RULES} ${SOLID} All limbs clearly separated.`,
    LAYOUT,
  ];
}
function s3(m) {
  const extra = m[1] === 'Legendary' ? 'It is a LEGENDARY creature: the most imposing and ornate design possible.'
    : m[1] === 'Epic' || m[1] === 'Starter' ? 'It is an elite creature: very imposing and richly detailed.' : '';
  return [
    `Create STAGE 3 of 3 of the creature in the attached image: the fully grown, MIGHTY ADULT, a final boss version. ${extra}`,
    IDENTITY,
    'BODY (must look completely different from the teenager):',
    '- tiny head in relation to the body: only about 20% of the total height, strong jaw or beak',
    '- massive, heavy, wide body: huge chest and shoulders, thick powerful limbs, large claws, about three times as bulky as the teenager',
    '- majestic, dominant pose, head held high, wide stance, firmly on one ground line',
    '- FACE: small narrow fierce eyes under a heavy brow, serious, nothing cute at all',
    `- ELEMENT: gigantic, making up about half of the whole silhouette. ${m[9]}`,
    '- armour-like plates or layered tufts, a second richer colour and bright accent voxels',
    'SIZE: about 100 voxels tall and very wide, with small voxels and rich detail.',
    'TEST: it must look like an adult legendary beast, not like a bigger teenager.',
    `${STYLE_RULES} ${SOLID} All limbs clearly separated.`,
    LAYOUT,
  ];
}
const TURN = [
  'Make a technical model sheet of EXACTLY the creature in the attached image. Do not redesign anything: same shape, same colours, same voxel count, same details.',
  'IMAGE: square 1:1, a 2x2 grid with four views:',
  'top left: exact FRONT view',
  'top right: exact LEFT SIDE view (creature facing left)',
  'bottom left: exact BACK view',
  'bottom right: exact TOP view (head pointing down)',
  'CAMERA: strictly orthographic, zero perspective. In front, side and back views no top faces or side faces are visible: every voxel appears as a flat square. All views use the identical scale and the identical voxel size in pixels. Front, side and back stand on the same ground height within their row.',
  'LIGHTING: completely flat, even colours, no shadows, no ambient occlusion, no gradients, no highlights.',
  'BACKGROUND: solid pure magenta #FF00FF everywhere. No grid lines, no labels, no text, no floor.',
  'Neutral symmetrical standing pose, identical in all four views.',
];

// ── Word XML ──
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const run = (t) => `<w:r><w:t xml:space="preserve">${esc(t)}</w:t></w:r>`;
const p = (t, style, brk) =>
  `<w:p><w:pPr>${style ? `<w:pStyle w:val="${style}"/>` : ''}${brk ? '<w:pageBreakBefore/>' : ''}</w:pPr>${t ? run(t) : ''}</w:p>`;
const prompt = (lines) => lines.map((l) => p(l, 'Prompt')).join('');
function table(rows, widths) {
  const b = ['top', 'left', 'bottom', 'right', 'insideH', 'insideV'].map((s) => `<w:${s} w:val="single" w:sz="4" w:space="0" w:color="999999"/>`).join('');
  return `<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>${b}</w:tblBorders></w:tblPr><w:tblGrid>${widths.map((w) => `<w:gridCol w:w="${w}"/>`).join('')}</w:tblGrid>` +
    rows.map((r) => `<w:tr>${r.map((c, i) => `<w:tc><w:tcPr><w:tcW w:w="${widths[i]}" w:type="dxa"/></w:tcPr>${p(c, 'Cell')}</w:tc>`).join('')}</w:tr>`).join('') +
    '</w:tbl>';
}

let body = p('Monster-Prompts für Gemini', 'Title');
body += p('So gehst du pro Monster vor', 'Heading1');
body += table([
  ['Schritt', 'In Gemini anhängen', 'Prompt kopieren', 'Speichern als'],
  ['1', 'Stilbild (grüne Katze)', 'A – Stufe 1', 's1_stil.png'],
  ['2', 'Bild aus Schritt 1', 'B – Bauplan', 's1_plan.png'],
  ['3', 'Bild aus Schritt 1', 'C – Stufe 2', 's2_stil.png'],
  ['4', 'Bild aus Schritt 3', 'B – Bauplan', 's2_plan.png'],
  ['5', 'NUR Bild aus Schritt 3', 'D – Stufe 3', 's3_stil.png'],
  ['6', 'Bild aus Schritt 5', 'B – Bauplan', 's3_plan.png'],
], [900, 3000, 2600, 2000]);
body += p('Für C und D jeweils einen neuen Gemini-Chat öffnen (sonst bleibt Gemini bei der alten Form) und die höchste Auflösung wählen. Erst wenn dir das Stilbild gefällt, den Bauplan erzeugen.');
body += p('Übersicht', 'Heading1');
body += table([['Nr', 'Typ', 'Seltenheit', 'Tier', 'Stufe 1 → 2 → 3']].concat(
  TYPES.flatMap(([de, , list]) => list.map((m) => [String(m[0]), de, RARITY_DE[m[1]] || m[1], m[2], m[3].split('/').join(' → ')]))),
  [600, 1100, 1300, 1600, 4200]);

let count = 0;
for (const [de, el, list] of TYPES) {
  list.forEach((m, i) => {
    count++;
    if (i === 0) body += p(`Typ ${de}`, 'Heading1', true);
    body += p(`${m[0]}. ${m[3].split('/').join(' → ')} (${m[2]}, ${RARITY_DE[m[1]] || m[1]})`, 'Heading2', i > 0);
    if (m[0] === 9) body += p('Deine grüne Katze ist schon Stufe 1: Du kannst A überspringen und direkt mit B und C weitermachen.');
    body += p('A – Stufe 1 (Stilbild der grünen Katze anhängen)', 'Heading3') + prompt(s1(el, m));
    body += p('B – Bauplan (nach jeder Stufe, mit dem jeweils neuen Bild)', 'Heading3') + prompt(TURN);
    body += p('C – Stufe 2 (Bild von Stufe 1 anhängen)', 'Heading3') + prompt(s2(m));
    body += p('D – Stufe 3 (nur das Bild von Stufe 2 anhängen)', 'Heading3') + prompt(s3(m));
  });
}

const NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"';
const HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
const style = (id, name, pPr, rPr) =>
  `<w:style w:type="paragraph" w:styleId="${id}"><w:name w:val="${name}"/><w:qFormat/><w:pPr>${pPr}</w:pPr><w:rPr>${rPr}</w:rPr></w:style>`;
const head = (lvl, size) => style(`Heading${lvl}`, `heading ${lvl}`,
  `<w:keepNext/><w:spacing w:before="200" w:after="120"/><w:outlineLvl w:val="${lvl - 1}"/>`,
  `<w:b/><w:color w:val="1F4E2F"/><w:sz w:val="${size}"/>`);
const styles = `${HEAD}<w:styles ${NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100"/></w:pPr></w:pPrDefault></w:docDefaults>` +
  style('Title', 'Title', '', '<w:b/><w:color w:val="1F4E2F"/><w:sz w:val="44"/>') + head(1, 32) + head(2, 27) + head(3, 22) +
  style('Cell', 'Cell', '<w:spacing w:after="0"/>', '<w:sz w:val="18"/>') +
  style('Prompt', 'Prompt', '<w:shd w:val="clear" w:color="auto" w:fill="F0F0F0"/><w:spacing w:after="0"/><w:ind w:left="170" w:right="170"/>', '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="17"/>') +
  '</w:styles>';
const document = `${HEAD}<w:document ${NS}><w:body>${body}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>`;
const rels = (type, target) => `${HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/${type}" Target="${target}"/></Relationships>`;
const types = `${HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>`;

// ── ZIP (stored, no dependencies) ──
function crc32(buf) {
  let c = 0xffffffff;
  for (const b of buf) { c ^= b; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); }
  return (c ^ 0xffffffff) >>> 0;
}
function zip(files) {
  const local = [], central = [];
  let off = 0;
  for (const [name, text] of files) {
    const n = Buffer.from(name), d = Buffer.from(text, 'utf8'), crc = crc32(d);
    const h = Buffer.alloc(30);
    h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(20, 4); h.writeUInt16LE(0x21, 12);
    h.writeUInt32LE(crc, 14); h.writeUInt32LE(d.length, 18); h.writeUInt32LE(d.length, 22); h.writeUInt16LE(n.length, 26);
    const c = Buffer.alloc(46);
    c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(20, 4); c.writeUInt16LE(20, 6); c.writeUInt16LE(0x21, 14);
    c.writeUInt32LE(crc, 16); c.writeUInt32LE(d.length, 20); c.writeUInt32LE(d.length, 24); c.writeUInt16LE(n.length, 28);
    c.writeUInt32LE(off, 42);
    local.push(h, n, d); central.push(c, n);
    off += 30 + n.length + d.length;
  }
  const cd = Buffer.concat(central), end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(files.length, 8); end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(cd.length, 12); end.writeUInt32LE(off, 16);
  return Buffer.concat([...local, cd, end]);
}

const out = path.resolve(__dirname, '../../docs/Monster_Prompts_Gemini.docx');
fs.writeFileSync(out, zip([
  ['[Content_Types].xml', types],
  ['_rels/.rels', rels('officeDocument', 'word/document.xml')],
  ['word/document.xml', document],
  ['word/styles.xml', styles],
  ['word/_rels/document.xml.rels', rels('styles', 'styles.xml')],
]));
console.log(`${count} monsters -> ${out} (${fs.statSync(out).size} bytes)`);
