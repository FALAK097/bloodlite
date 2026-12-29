"""Cross-check the pinned WASM against host SQLite with synthetic cases only."""

import json
import sqlite3
import subprocess
import base64
from pathlib import Path

db = sqlite3.connect(":memory:")
db.executescript("""
  create table "we""ird"(id integer primary key, txt text);
  create table payload(id integer primary key, bytes blob, real_value real);
  insert into payload values(1,x'',3.5),(2,x'cafebabe',-0.25);
  create table pair(x integer, y text, primary key(x,y)) without rowid;
  insert into pair values(1,'two'),(1,'one');
  create view never_run as select * from payload;
""")
texts = [
    None,
    "",
    " ",
    "0",
    "%",
    "_",
    "<script>alert(1)</script>",
    'x,"y"\nΩ',
    "\t=1",
    "＋SUM(A1)",
    "🎨",
    "a\x00b",
]
data = [(i - 107, texts[i % len(texts)]) for i in range(215)]
data.extend([(-(2**63), "min"), (2**63 - 1, "max")])
db.executemany('insert into "we""ird" values(?,?)', data)
db.commit()
image = db.serialize()
rows = [[str(i), s] for i, s in db.execute('select * from "we""ird" order by id')]
cases = {"image": base64.b64encode(image).decode(), "rows": rows}
subprocess.run(
    ["node", "-e", Path("bridge.js").read_text() + Path("compare.cjs").read_text()],
    input=json.dumps(cases),
    text=True,
    check=True,
)
