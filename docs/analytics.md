# Analytics

`GameAnalytics.log(name, props)` (lib/core/analytics/game_analytics.dart) writes
to `analytics_events` (migration 0076). Only own rows can be inserted.

Events in use: `app_open`, `battle_won`, `battle_lost`.
Planned core set (~25): tutorial_step, tutorial_done, building_built,
monster_caught, monster_evolved, level_up, hatch, expedition_start,
pvp_battle, guild_join, purchase.

Funnel query example:
`select name, count(distinct user_id) from analytics_events group by 1 order by 2 desc;`
