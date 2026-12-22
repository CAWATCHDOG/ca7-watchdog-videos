// Exact Gurmukhi of a Hukamnama from the Shabad OS database (backup for api.gurbaninow.com).
// Setup:  mkdir -p /home/claude/sdb && cd /home/claude/sdb && npm init -y && npm i --ignore-scripts @shabados/database@4.8.7
// Usage:  node --no-warnings shabados_lines.js 7QR 109 2Q1                 prints Ang and every line
//         node --no-warnings shabados_lines.js 7QR 109 2Q1 --check day.json   compares the cards with the database
const fs = require('fs'), path = require('path')
const mods = path.join(process.env.SDB_DIR || '/home/claude/sdb', 'node_modules')
const { DatabaseSync } = require('node:sqlite')
const { toUnicode, stripVishraams } = require(path.join(mods, 'gurmukhi-utils'))
const args = process.argv.slice(2), c = args.indexOf('--check')
const ids = c < 0 ? args : args.slice(0, c)
const db = new DatabaseSync(path.join(mods, '@shabados/database/build/database.sqlite'), { readOnly: true })
const q = db.prepare('select gurmukhi, source_page from lines where shabad_id = ? order by order_id')
const rows = ids.flatMap(id => {
  const r = q.all(id)
  if (!r.length) { console.error('No shabad with ID', id); process.exit(1) }
  return r
})
const lines = rows.map(r => toUnicode(stripVishraams(r.gurmukhi)))
if (c < 0) rows.forEach((r, i) => console.log(`${r.source_page}\t${lines[i]}`))
else {
  const day = JSON.parse(fs.readFileSync(args[c + 1], 'utf8')), norm = s => s.normalize('NFC').trim()
  const known = lines.map(norm), cards = day.sections.flatMap(s => s.gurmukhi).map(norm)
  const bad = cards.filter(l => !known.includes(l))
  const missing = known.filter(l => !cards.includes(l))
  bad.forEach(l => console.log('NOT IN DATABASE:', l))
  missing.forEach(l => console.log('Not on a card (fine only for heading lines):', l))
  console.log(bad.length ? 'CHECK FAILED' : `OK: all ${cards.length} card lines match exactly`)
  process.exit(bad.length ? 1 : 0)
}
