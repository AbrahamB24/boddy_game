# Release-Checkliste (Stand 2026-12-10)

## Gebaut
- CI: `.github/workflows/ci.yml` (analyze, test, Web-Build) bei Push/PR.
- Analytics: `GameAnalytics.log` + Tabelle `analytics_events` (0076), siehe docs/analytics.md.
- Konto löschen: Profil → Account → "Delete account" (RPC `delete_my_account`, 0076).

## Migrationen (statt loser SQL im Root)
`supabase link --project-ref <ref>` einmalig, dann `supabase db push` spielt
alles aus `supabase/migrations/` der Reihe nach ein. Lose Root-*.sql sind
einmalige Daten-Patches: danach nach `supabase/patches/` verschieben.

## Offen — braucht dich (Entscheidung / externes Konto)
1. Geschäftsmodell (Battle Pass, Beschleuniger, Kosmetik?) -> dann Shop + Receipt-Prüfung.
2. Datenschutzerklärung + Impressum (rechtlich, selbst/Anwalt) und Link im Profil + Store.
3. Firebase: google-services.json, FCM-Key für Server-Push (docs/crashlytics_setup.md).
4. Store-Konten (Play Console, Apple Developer), Altersfreigabe, Closed-Beta.
5. Server-Autorität: PvP-/Kampf-RPCs auditieren (eigener Auftrag).
6. Lokalisierung (ARB, Englisch zuerst) und Semantics — grosser Umbau, eigener Auftrag.
7. Riesendateien aufteilen (battle_screen 7.5k Zeilen) — eigener Auftrag.
