#!/bin/sh
# usage: dump.sh table outfile  — read-only dump of a live table as JSON array
cd /c/Users/hirschi/Documents/GitHub/boddy_game
timeout 120 supabase db query --linked "select coalesce(json_agg(t),'[]'::json)::text j from $1 t" 2>/dev/null > "$2.raw.json"
node -e "const d=JSON.parse(require('fs').readFileSync('$2.raw.json','utf8'));require('fs').writeFileSync('$2',d.rows[0].j);console.log('$1',JSON.parse(d.rows[0].j).length)"
rm "$2.raw.json"
