// Before/after over all styles, 5 seeds each. node compare2.js > summary.json
const { execFileSync } = require('child_process'); const fs = require('fs');
const out = {};
for (const model of ['live', 'before', 'after']) for (const style of ['active', 'passive', 'pause', 'steps3000', 'skip']) {
  const rs = [1, 2, 3, 4, 5].map(seed => JSON.parse(execFileSync('node', [__dirname + '/sim2.js', model, style, String(seed), '14'], { encoding: 'utf8' })));
  const avg = (f) => +(rs.reduce((a, r) => a + (f(r) ?? 15), 0) / rs.length).toFixed(2);
  out[model + '/' + style] = { fullDay: avg(r => r.fullDay), affordDay: avg(r => r.affordDay), passiveAll: avg(r => r.passiveShareAll), passiveTrips: avg(r => r.passiveShareTrips),
    passivePerDay: avg(r => r.passivePerDay), tripsPerDay: avg(r => r.tripsPerDay), lostPerDay: avg(r => r.lostPerDay), fullHperDay: avg(r => r.fullHperDay), idleDays: avg(r => r.idleDays),
    goldSkip: avg(r => r.goldSkip), skipH: avg(r => r.skipH), goldEnd: avg(r => r.goldEnd), fishBasePerDay: avg(r => r.fishBasePerDay), targetCost: rs[0].target };
}
console.log(JSON.stringify(out, null, 1));
