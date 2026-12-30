const fs = require('node:fs'),
  assert = require('node:assert/strict')
const api = engine(new WebAssembly.Module(fs.readFileSync('engine.wasm')))
api.open(fs.readFileSync('bookshop.db'))
const catalog = api.query({ action: 3 }).rows
const run = (sql, skip = 0) =>
  api.query({ compiled: readSelect(sql, catalog, skip) }).rows
for (const sql of [
  'DROP TABLE orders',
  'SELECT 1; DELETE FROM orders',
  'SELECT 1 -- test',
  'SELECT "load_extension"(1)',
  'SELECT readfile(1)',
  'SELECT * FROM sqlite_master',
  'SELECT count(*) FROM orders JOIN sqlite_schema ON 1',
  'SELECT * FROM pragma_table_info(1)',
  'SELECT sum(writefile(1))',
  'SELECT 1 WHERE 1 IN (DELETE FROM orders)',
  'ATTACH DATABASE 1',
  'PRAGMA journal_mode',
  'SELECT 1 LIMIT 10001',
  'SELECT 1 WHERE 1=1; VACUUM',
  'SELECT 1 FROM orders UNION SELECT 2',
  'SELECT 1\0; DROP TABLE orders',
])
  assert.throws(() => run(sql), SyntaxError, sql)
assert.deepEqual(run("SELECT 'A; DELETE ''x''' AS safe"), [["A; DELETE 'x'"]])
assert.deepEqual(
  run('select id from orders where id > 1041 and note is null'),
  [[1042n]],
)
assert.deepEqual(run('SELECT id FROM orders ORDER BY id LIMIT 2', 1), [[1042n]])
assert.deepEqual(run('SELECT COUNT(*) FROM orders'), [[3n]])
assert.deepEqual(
  run('SELECT row_number() OVER (ORDER BY id) AS n FROM orders'),
  [[1n], [2n], [3n]],
)
assert.deepEqual(
  run(
    'SELECT customer_id, SUM(total_cents) AS amount FROM orders GROUP BY customer_id ORDER BY amount DESC',
  ),
  [
    [17n, 3749n],
    [18n, 750n],
  ],
)
assert.deepEqual(
  run(
    'WITH totals AS (SELECT customer_id FROM orders) SELECT count(*) FROM totals',
  ),
  [[3n]],
)
assert.deepEqual(
  run(
    'SELECT id FROM customers WHERE id IN (SELECT customer_id FROM orders) ORDER BY id',
  ),
  [[17n], [18n]],
)
console.log('Read-only SELECT grammar and engine checks passed')
