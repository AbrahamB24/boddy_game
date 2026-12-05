// Player-facing ability descriptions (2026-12-05, user: "professionell und
// verständlich, was die Fähigkeit genau macht").
//
// RULES (keep when editing):
//  - The game shows only the FIRST sentence (shortAbilityDescription, 64 chars),
//    so sentence 1 says what the move does, with its numbers. Sentence 2 is the
//    detail (duration, side effects) for the move editor and the Combat School.
//  - Effect first, numbers exact, no flavour: "Hit; 35 % chance to Burn ...".
//  - Words: "Hit" = damage. "Ultimate hit" = Stage-3 move. "all enemies / all
//    allies" for area targets; "most wounded ally" for single-ally moves.
//  - Numbers must match design.js; design.js fails on a first sentence > 64.
module.exports = {
  // ── Neutral ────────────────────────────────────────────────────────────
  attack: 'A plain, typeless hit with no side effect.',
  rempler: 'Weak hit; the user\'s next turn comes sooner.',
  biss: 'Hit; 50 % chance to Fear (35 % to skip each turn). Lasts 3 turns.',
  fokus_schlag: 'Hit that cuts the target\'s defense by 40 % for 2 turns.',
  einschuechterung: 'No damage; cuts all enemies\' attack by 30 % for 3 turns.',
  stolperfalle: 'No damage; 90 % chance to cut target speed by 35 %. Lasts 2 turns.',
  kampfrausch: 'Raises the user\'s attack by 35 % for 3 turns.',
  panzerung: 'Raises the user\'s defense by 50 % for 3 turns.',
  zeitdruck: 'Raises the user\'s speed by 50 % for 3 turns.',
  spurt: 'Raises the user\'s speed by 25 % for 2 turns. Costs only 1 AP.',
  deckung: 'Raises an ally\'s defense by 80 % for 2 turns. Costs only 1 AP.',
  regeneration: 'Heals the user 10 % max HP, then 7 % per turn for 3 turns.',
  kraftakt: 'Huge hit; the user loses 30 % defense for 2 turns.',
  aderlass: 'Hit that heals the user for 60 % of the damage dealt.',
  anheizen: 'Raises all allies\' attack by 30 % for 3 turns.',
  schlaflied: 'No damage; 65 % chance to Sleep (85 % to skip each turn). Lasts 2 turns.',
  verwirrung: 'No damage; 70 % chance to Confuse (40 % to hit itself). Lasts 3 turns.',

  // ── Fire ───────────────────────────────────────────────────────────────
  funke: 'Hit; 35 % chance to Burn (6 % max HP per turn, 3 turns).',
  glutherz: 'Attack +40 %, defense −20 % for the user, for 2 turns.',
  flammenstoss: 'Strong hit; 60 % chance to Burn (6 % max HP per turn).',
  flammenpeitsche: 'Hit that may chain to another enemy (60 % per extra hit).',
  glutwelle: 'Hits all enemies; 30 % chance each to Burn (5 % per turn).',
  inferno: 'Ultimate hit; 50 % chance to Burn. The user takes 10 % recoil.',

  // ── Ice ────────────────────────────────────────────────────────────────
  eisspitze: 'Quick hit: next turn comes sooner. 20 % chance to Frost.',
  frostschlag: 'Hit; 70 % chance to Frost (speed −50 % for 2 turns).',
  frostnebel: 'No damage; 80 % chance to slow all enemies by 40 %. Lasts 3 turns.',
  gletschersturm: 'Hits all enemies; 35 % chance each to Frost (speed −50 %).',
  raureif: 'Raises all allies\' defense by 60 % for 3 turns.',
  ewiger_frost: 'Ultimate hit; 50 % chance to Freeze (70 % to skip each turn).',

  // ── Plant ──────────────────────────────────────────────────────────────
  rankenhieb: 'Hit that heals the user for 50 % of the damage dealt.',
  giftsporen: 'No damage; Poisons the target (8 % max HP, rising). Lasts 4 turns.',
  wurzelgriff: 'Hit that heals the user for 40 % of the damage dealt. 50 % chance to cut the target\'s speed by 30 % for 2 turns.',
  blattsturm: 'Hits all enemies; 35 % chance each to Poison (6 % per turn).',
  bluete: 'Heals all allies 15 % max HP, then 7 % per turn for 3 turns.',
  gaia_zorn: 'Ultimate hit; the user loses 30 % speed for 1 turn.',

  // ── Lightning ──────────────────────────────────────────────────────────
  funkenschlag: 'Hit; 30 % chance to Paralyse (35 % to skip each turn).',
  aufladen: 'Raises the user\'s speed by 70 % for 2 turns.',
  donnerkeil: 'Strong hit; 45 % chance to Paralyse (35 % to skip a turn).',
  blitzserie: 'Hit that may repeat on the same target (60 % per extra hit).',
  gewittersturm: 'No damage; 60 % chance to Paralyse all enemies (35 % to skip).',
  blitzschlag_final: 'Ultimate hit; the user\'s next turn comes sooner.',

  // ── Water ──────────────────────────────────────────────────────────────
  spritzer: 'Hit; 35 % chance to Soak (target attack −35 %, 3 turns).',
  aquastrahl: 'Hit; the user\'s next turn comes sooner.',
  quellwasser: 'Heals an ally 35 % max HP and cures all ailments.',
  flutwelle: 'Hits all enemies; 40 % chance each to Soak (attack −35 %).',
  gezeitenheil: 'Heals all allies 20 % max HP and cures all ailments.',
  tsunami: 'Ultimate hit; 70 % chance to cut target defense by 50 %. Lasts 3 turns.',

  // ── Stone ──────────────────────────────────────────────────────────────
  steinwurf: 'A plain, cheap rock hit with no side effect.',
  erdstoss: 'Hit that cuts the target\'s defense by 50 % for 3 turns.',
  felsschlag: 'Strong hit; 35 % chance to Petrify (65 % to skip a turn).',
  felssturm: 'Hit that may chain to another enemy (60 % per extra hit).',
  steinwall: 'Raises all allies\' defense by 80 % for 3 turns.',
  gebirgszorn: 'Ultimate hit; 40 % chance to Petrify (65 % to skip a turn).',

  // ── Light ──────────────────────────────────────────────────────────────
  lichtblitz: 'Hit; 50 % chance to cut target accuracy by 40 % for 2 turns.',
  laeuterung: 'Cures all ailments of an ally and heals it 20 % max HP. Then heals 5 % per turn for 2 turns.',
  strahlenstoss: 'Strong hit; 35 % chance to Dazzle (accuracy −45 %, 3 turns).',
  prisma_strahl: 'Hit that may chain to another enemy (60 % per extra hit).',
  lichtaura: 'Raises all allies\' speed by 35 % for 3 turns.',
  sonnenzorn: 'Ultimate hit; 40 % chance to Dazzle (accuracy −45 %).',

  // ── Shadow ─────────────────────────────────────────────────────────────
  schattenkralle: 'Hit; 35 % chance to cut target attack by 25 % for 2 turns.',
  dunkelpuls: 'Hit; 40 % chance to Fear (35 % to skip each turn). Lasts 3 turns.',
  krallenserie: 'Hit that may repeat on the same target (60 % per extra hit).',
  finsternis: 'No damage; 80 % chance to cut all enemies\' accuracy by 40 %.',
  fluch: 'No damage; cuts target attack, defense and speed by 25 %. Lasts 3 turns.',
  nachtschwinge: 'Ultimate hit that heals the user for 35 % of the damage dealt.',

  // ── Signature (one species each) ───────────────────────────────────────
  sonnenkrone: 'Raises all allies\' attack by 20 % for 3 turns; cures ailments. Solarion only.',
  lichtgericht: 'Hits all enemies; 40 % chance each to Dazzle (accuracy −45 %). Solarion only.',
  titanenwall: 'Raises all allies\' defense by 80 % and heals 5 % per turn. Lasts 3 turns. Terraking only.',
  urgewalt: 'Hits all enemies; 60 % chance each to cut their stats by 20 %. Terraking only.',
};
