# Bøddy – Hinweise für Chats und Agenten

- **Monster** (Modell, Animation, Bake, Einbau, neue Monster, Überarbeitung alter):
  zuerst `docs/monster_standard.md` lesen und befolgen. Der Feuer-Tiger ist der
  Standard. Jedes Monster hat ein fantastisches Element; ein Live-Element (Flammen,
  Rauch, Leuchten, Pulsieren …) ist optional und wird dann in Flutter gezeichnet,
  nicht ins Sheet gebacken.
- **Licht:** Alle Monster immer mit demselben Licht aus `tool/blender/kindlet.py`
  (`docs/monster_standard.md` 8.3). Kein Skript setzt eigene Werte; Farben anpassen,
  nie das Licht. Vor der Abgabe eines Renders prüfen, dass kein Import es verstellt hat.
- Stufen nennt der User 1–3 (Code: s0–s2). Antworten auf Deutsch.
- Commit/Deploy nur auf ausdrücklichen Befehl.
