# Fähigkeiten-Inventar — Kampf-Design 2026-12-05

Quelle: `design.js` → `ability_defs_after.json` (= `supabase/balance_kampf_2026-12-05.sql`).
Spalte „vorher" = Live-Stand 2026-12-05 (`live/ability_defs.json`; dort stand JEDE
Fähigkeit auf Stufe 1, darum zahlte ein Spieler höchstens 4 AP).
Stufe 1/2/3 = `unlock_stage` 0/1/2. Z = Züge. Rollen: docs/balancing.md §4e.
Nutzung aus `usage_after4.txt`: wie oft die Fähigkeit in den optimierten Builds steckt
(1v1-Panel / Team-3v3, je von 90 Art×Level) und ihr Zugsanteil bei diesen Besitzern.

## neutral

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Attack (`attack`) | damage · enemy | 40 | 2 | 1 |  |  |  |  |  |  | basis | 40P 2AP S1 | alle 30 Arten | 0/0 | 21%/30% |
| Tackle (`rempler`) | damage · enemy | 24 | 2 | 1 | 1 |  |  |  |  |  | opener | 40P 3AP S1 | alle 30 Arten | 5/11 | 50%/23% |
| Bite (`biss`) | damage · enemy | 45 | 3 | 1 |  |  |  | fear 50 % · 3 Z · Wert 35 % |  |  | status | 76P 6AP S1 | alle 30 Arten | 16/16 | 8%/10% |
| Focus Strike (`fokus_schlag`) | damage · enemy | 50 | 4 | 1 |  |  |  |  | defenseDown 100 % · 2 Z · −40 % |  | debuff | 77P 6AP S1 | alle 30 Arten | 5/6 | 0%/7% |
| Intimidate (`einschuechterung`) | damage · allEnemies | 0 | 2 | 1 |  |  |  |  | attackDown 100 % · 3 Z · −30 % |  | debuff | 0P auto AP S1 | alle 30 Arten | 8/33 | 22%/20% |
| Trip (`stolperfalle`) | damage · enemy | 0 | 1 | 1 |  |  |  |  | speedDown 90 % · 2 Z · −35 % |  | filler | 0P auto AP S1 | alle 30 Arten | 10/5 | 24%/24% |
| Battle Rage (`kampfrausch`) | buff · self | 0 | 2 | 1 |  |  |  |  |  | rage +35 % · 3 Z | buff | 10P 2AP S1 | alle 30 Arten | 20/13 | 20%/12% |
| Armor Up (`panzerung`) | buff · self | 0 | 2 | 1 |  |  |  |  |  | armor +50 % · 3 Z | buff | 37P 2AP S1 | alle 30 Arten | 4/7 | 5%/1% |
| Haste (`zeitdruck`) | buff · self | 0 | 2 | 1 |  |  |  |  |  | haste +50 % · 3 Z | buff | 10P 2AP S1 | alle 30 Arten | 12/7 | 13%/6% |
| Quick Sprint (`spurt`) | buff · self | 0 | 1 | 1 |  |  |  |  |  | haste +25 % · 2 Z | filler | 10P auto AP S1 | alle 30 Arten | 19/10 | 15%/16% |
| Guard (`deckung`) | buff · ally | 0 | 1 | 1 |  |  |  |  |  | armor +80 % · 2 Z | filler | 10P auto AP S1 | alle 30 Arten | 21/9 | 18%/32% |
| Regeneration (`regeneration`) | heal · self | 0 | 4 | 1 |  | 10 % |  |  |  | Regen 7 %/Z · 3 Z | regen | 0P 5AP S1 | alle 30 Arten | 6/11 | 22%/7% |
| Power Surge (`kraftakt`) | damage · enemy | 110 | 5 | 2 |  |  |  |  |  | eigene defense −30 % · 2 Z | nuke | 89P 7AP S1 | alle 30 Arten | 3/3 | 11%/14% |
| Bloodletting (`aderlass`) | damage · enemy | 60 | 4 | 2 |  |  | 60 % |  |  |  | drain | 80P 8AP S1 | alle 30 Arten | 13/12 | 10%/11% |
| War Cry (`anheizen`) | buff · allAllies | 0 | 3 | 2 |  |  |  |  |  | rage +30 % · 3 Z | team-buff | 10P auto AP S1 | alle 30 Arten | 4/12 | 11%/18% |
| Lullaby (`schlaflied`) | damage · enemy | 0 | 3 | 2 |  |  |  | sleep 65 % · 2 Z · Wert 85 % |  |  | status | NEU | alle 30 Arten | 12/12 | 16%/10% |
| Confuse Ray (`verwirrung`) | damage · enemy | 0 | 3 | 2 |  |  |  | confusion 70 % · 3 Z · Wert 40 % |  |  | status | NEU | alle 30 Arten | 8/4 | 23%/14% |

## fire

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Spark (`funke`) | damage · enemy | 32 | 2 | 1 |  |  |  | burn 35 % · 3 Z · Wert 6 % |  |  | spam | 22P 2AP S1 | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 11/8 | 61%/64% |
| Kindle (`glutherz`) | buff · self | 0 | 1 | 1 |  |  |  |  |  | rage +40 % · 2 Z; eigene defense −20 % · 2 Z | buff | NEU | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 6/4 | 26%/29% |
| Flame Burst (`flammenstoss`) | damage · enemy | 60 | 4 | 1 |  |  |  | burn 60 % · 3 Z · Wert 6 % |  |  | mid | 51P 4AP S1 | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 1/1 | 31%/4% |
| Flame Lash (`flammenpeitsche`) | damage · enemy | 55 | 4 | 2 |  |  |  |  |  | Cleave 60 % | multi | 55P auto AP S2 | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 0/1 | 0%/22% |
| Ember Wave (`glutwelle`) | damage · allEnemies | 50 | 5 | 2 |  |  |  | burn 30 % · 3 Z · Wert 5 % |  |  | aoe | 95P 8AP S1 | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 0/0 | 0%/0% |
| Inferno (`inferno`) | damage · enemy | 120 | 6 | 3 |  |  |  | burn 50 % · 3 Z · Wert 5 % |  | Rückstoss 10 % | nuke | 95P 8AP S1 | emberkit (C), blazeling (U), cinderhawk (R), infernoclaw (E) | 0/2 | 0%/9% |

## ice

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ice Shard (`eisspitze`) | damage · enemy | 18 | 2 | 1 | 1 |  |  | frost 20 % · 2 Z · Wert 50 % |  |  | opener | 24P 2AP S1 | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 2/5 | 88%/73% |
| Frost Strike (`frostschlag`) | damage · enemy | 42 | 3 | 1 |  |  |  | frost 70 % · 2 Z · Wert 50 % |  |  | status | 52P 4AP S1 | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 5/4 | 52%/42% |
| Freezing Fog (`frostnebel`) | damage · allEnemies | 0 | 2 | 1 |  |  |  |  | speedDown 80 % · 3 Z · −40 % |  | debuff | NEU | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 0/1 | 0%/23% |
| Glacier Storm (`gletschersturm`) | damage · allEnemies | 50 | 5 | 2 |  |  |  | frost 35 % · 2 Z · Wert 50 % |  |  | aoe | 95P 8AP S1 | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 0/4 | 0%/23% |
| Rime Shell (`raureif`) | buff · allAllies | 0 | 2 | 2 |  |  |  |  |  | armor +60 % · 3 Z | team-buff | NEU | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 1/0 | 3%/0% |
| Eternal Frost (`ewiger_frost`) | damage · enemy | 105 | 6 | 3 |  |  |  | freeze 50 % · 2 Z · Wert 70 % |  |  | nuke | 98P 8AP S1 | snowmote (C), frostpup (C), glacielle (U), permafrost (E) | 3/1 | 18%/12% |

## plant

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Vine Strike (`rankenhieb`) | damage · enemy | 30 | 2 | 1 |  |  | 50 % |  |  |  | spam | 100P 8AP S1 | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 12/8 | 55%/61% |
| Poison Spores (`giftsporen`) | damage · enemy | 0 | 2 | 1 |  |  |  | poison 100 % · 4 Z · Wert 8 % |  |  | status | NEU | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 4/0 | 37%/0% |
| Root Grip (`wurzelgriff`) | damage · enemy | 52 | 4 | 1 |  |  | 40 % |  | speedDown 50 % · 2 Z · −30 % |  | drain | 85P 8AP S1 | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 0/1 | 0%/35% |
| Leaf Storm (`blattsturm`) | damage · allEnemies | 50 | 5 | 2 |  |  |  | poison 35 % · 4 Z · Wert 6 % |  |  | aoe | 100P 8AP S1 | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 0/2 | 0%/21% |
| Bloom (`bluete`) | heal · allAllies | 0 | 4 | 2 |  | 15 % |  |  |  | Regen 7 %/Z · 3 Z | team-heal | NEU | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 1/0 | 7%/0% |
| Gaia's Wrath (`gaia_zorn`) | damage · enemy | 125 | 6 | 3 |  |  |  |  |  | eigene speed −30 % · 1 Z | nuke | 115P 8AP S1 | sprout (C), mossgator (U), thornwood (R), vineguard (E) | 1/0 | 2%/0% |

## lightning

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Spark Strike (`funkenschlag`) | damage · enemy | 32 | 2 | 1 |  |  |  | paralysis 30 % · 3 Z · Wert 35 % |  |  | spam | 24P 2AP S1 | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 7/5 | 61%/59% |
| Overcharge (`aufladen`) | buff · self | 0 | 2 | 1 |  |  |  |  |  | haste +70 % · 2 Z | buff | NEU | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 1/1 | 21%/7% |
| Thunderbolt (`donnerkeil`) | damage · enemy | 62 | 4 | 1 |  |  |  | paralysis 45 % · 3 Z · Wert 35 % |  |  | mid | 55P 4AP S1 | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 2/1 | 4%/35% |
| Lightning Barrage (`blitzserie`) | damage · enemy | 36 | 4 | 2 |  |  |  |  |  | Serie 60 % | multi | 35P auto AP S2 | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 2/0 | 7%/0% |
| Storm Surge (`gewittersturm`) | damage · allEnemies | 0 | 3 | 2 |  |  |  | paralysis 60 % · 3 Z · Wert 35 % |  |  | status | 95P 8AP S1 | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 0/0 | 0%/0% |
| Judgement Bolt (`blitzschlag_final`) | damage · enemy | 105 | 6 | 3 | 1 |  |  |  |  |  | nuke | 100P 8AP S1 | sparkit (C), zappuppy (C), voltglider (R), thunderwake (E) | 0/1 | 0%/16% |

## water

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Splash (`spritzer`) | damage · enemy | 30 | 2 | 1 |  |  |  | soaked 35 % · 3 Z · Wert 35 % |  |  | spam | 100P 8AP S1 | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 5/5 | 57%/52% |
| Aqua Beam (`aquastrahl`) | damage · enemy | 36 | 3 | 1 | 1 |  |  |  |  |  | opener | 85P 8AP S1 | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 7/3 | 14%/16% |
| Spring Water (`quellwasser`) | heal · ally | 0 | 3 | 1 |  | 35 % |  |  |  | Cleanse | heal | NEU | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 2/2 | 44%/37% |
| Tidal Wave (`flutwelle`) | damage · allEnemies | 50 | 5 | 2 |  |  |  | soaked 40 % · 3 Z · Wert 35 % |  |  | aoe | 77P 6AP S1 | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 0/4 | 0%/22% |
| Healing Tide (`gezeitenheil`) | heal · allAllies | 0 | 3 | 2 |  | 20 % |  |  |  | Cleanse | team-heal | NEU | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 0/0 | 0%/0% |
| Tsunami (`tsunami`) | damage · enemy | 110 | 6 | 3 |  |  |  |  | defenseDown 70 % · 3 Z · −50 % |  | nuke | 80P 8AP S1 | droplet (C), waveshark (U), tidewhisker (R), tidelord (E) | 0/0 | 0%/0% |

## stone

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Rock Throw (`steinwurf`) | damage · enemy | 32 | 2 | 1 |  |  |  |  |  |  | spam | 24P 2AP S1 | pebblet (C), cragmole (U), monolith (E), terraking (L) | 5/5 | 25%/38% |
| Earth Shock (`erdstoss`) | damage · enemy | 40 | 3 | 1 |  |  |  |  | defenseDown 100 % · 3 Z · −50 % |  | debuff | 95P 8AP S1 | pebblet (C), cragmole (U), monolith (E), terraking (L) | 6/3 | 35%/43% |
| Boulder Strike (`felsschlag`) | damage · enemy | 60 | 4 | 1 |  |  |  | petrify 35 % · 2 Z · Wert 65 % |  |  | mid | 55P 4AP S1 | pebblet (C), cragmole (U), monolith (E), terraking (L) | 2/2 | 19%/32% |
| Rockslide (`felssturm`) | damage · enemy | 55 | 4 | 2 |  |  |  |  |  | Cleave 60 % | multi | 55P auto AP S2 | pebblet (C), cragmole (U), monolith (E), terraking (L) | 0/3 | 0%/18% |
| Stone Wall (`steinwall`) | buff · allAllies | 0 | 3 | 2 |  |  |  |  |  | armor +80 % · 3 Z | team-buff | NEU | pebblet (C), cragmole (U), monolith (E), terraking (L) | 0/0 | 0%/0% |
| Mountain's Wrath (`gebirgszorn`) | damage · enemy | 110 | 6 | 3 |  |  |  | petrify 40 % · 2 Z · Wert 65 % |  |  | nuke | 100P 8AP S1 | pebblet (C), cragmole (U), monolith (E), terraking (L) | 1/1 | 21%/11% |

## light

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Light Flash (`lichtblitz`) | damage · enemy | 30 | 2 | 1 |  |  |  |  | blind 50 % · 2 Z · −40 % |  | spam | 51P 4AP S1 | glimmergnaw (C), prismalynx (R), solarion (L) | 6/2 | 61%/63% |
| Purify (`laeuterung`) | heal · ally | 0 | 2 | 1 |  | 20 % |  |  |  | Regen 5 %/Z · 2 Z; Cleanse | cleanse | NEU | glimmergnaw (C), prismalynx (R), solarion (L) | 2/6 | 2%/5% |
| Ray Burst (`strahlenstoss`) | damage · enemy | 60 | 4 | 1 |  |  |  | dazzled 35 % · 3 Z · Wert 45 % |  |  | mid | 61P 5AP S1 | glimmergnaw (C), prismalynx (R), solarion (L) | 0/0 | 0%/0% |
| Prism Beam (`prisma_strahl`) | damage · enemy | 55 | 4 | 2 |  |  |  |  |  | Cleave 60 % | multi | 100P 8AP S1 | glimmergnaw (C), prismalynx (R), solarion (L) | 0/1 | 0%/27% |
| Radiant Aura (`lichtaura`) | buff · allAllies | 0 | 2 | 2 |  |  |  |  |  | haste +35 % · 3 Z | team-buff | NEU | glimmergnaw (C), prismalynx (R), solarion (L) | 1/0 | 3%/0% |
| Sun's Wrath (`sonnenzorn`) | damage · enemy | 115 | 6 | 3 |  |  |  | dazzled 40 % · 3 Z · Wert 45 % |  |  | nuke | 100P 8AP S1 | glimmergnaw (C), prismalynx (R), solarion (L) | 0/0 | 0%/0% |

## shadow

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Shadow Claw (`schattenkralle`) | damage · enemy | 24 | 2 | 1 |  |  |  |  | attackDown 35 % · 2 Z · −25 % |  | spam | 85P 7AP S1 | shadowmouse (C), umbros (U), nightblade (R) | 2/1 | 40%/35% |
| Dark Pulse (`dunkelpuls`) | damage · enemy | 36 | 3 | 1 |  |  |  | fear 40 % · 3 Z · Wert 35 % |  |  | status | 95P 8AP S1 | shadowmouse (C), umbros (U), nightblade (R) | 1/2 | 19%/24% |
| Claw Flurry (`krallenserie`) | damage · enemy | 32 | 4 | 2 |  |  |  |  |  | Serie 60 % | multi | 35P auto AP S2 | shadowmouse (C), umbros (U), nightblade (R) | 1/0 | 27%/0% |
| Darkness (`finsternis`) | damage · allEnemies | 0 | 3 | 2 |  |  |  |  | blind 80 % · 3 Z · −40 % |  | debuff | 100P 8AP S1 | shadowmouse (C), umbros (U), nightblade (R) | 0/5 | 0%/17% |
| Curse (`fluch`) | damage · enemy | 0 | 3 | 2 |  |  |  |  | regression 100 % · 3 Z · −25 % |  | debuff | NEU | shadowmouse (C), umbros (U), nightblade (R) | 0/0 | 0%/0% |
| Night Wing (`nachtschwinge`) | damage · enemy | 105 | 6 | 3 |  |  | 35 % |  |  |  | nuke | 100P 8AP S1 | shadowmouse (C), umbros (U), nightblade (R) | 3/1 | 15%/11% |

## Legendäre Signaturen

| Name (id) | Art · Ziel | Power | AP | Stufe | Prio | Heal | Lifesteal | Status | Debuff | Buff / Extra | Rolle | vorher | Besitzer | Builds 1v1/Team | Zugsanteil 1v1/Team |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Solar Crown (`sonnenkrone`) | buff · allAllies | 0 | 2 | 1 |  |  |  |  |  | rage +20 % · 3 Z; Cleanse | signature | NEU | nur solarion (Signatur) | 0/0 | 0%/0% |
| Judgement Light (`lichtgericht`) | damage · allEnemies | 40 | 4 | 1 |  |  |  | dazzled 40 % · 3 Z · Wert 45 % |  |  | signature | NEU | nur solarion (Signatur) | 0/0 | 0%/0% |
| Titan Bulwark (`titanenwall`) | buff · allAllies | 0 | 3 | 1 |  |  |  |  |  | armor +80 % · 3 Z; Regen 5 %/Z · 3 Z | signature | NEU | nur terraking (Signatur) | 1/1 | 3%/5% |
| Primal Quake (`urgewalt`) | damage · allEnemies | 45 | 4 | 1 |  |  |  |  | regression 60 % · 2 Z · −20 % |  | signature | NEU | nur terraking (Signatur) | 0/2 | 0%/30% |

## Rollen-Zählung

- nuke: 9
- status: 7
- spam: 7
- debuff: 6
- buff: 5
- multi: 5
- team-buff: 4
- mid: 4
- aoe: 4
- signature: 4
- opener: 3
- filler: 3
- drain: 2
- team-heal: 2
- basis: 1
- regen: 1
- heal: 1
- cleanse: 1
