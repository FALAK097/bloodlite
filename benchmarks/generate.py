"""Independent SQLite generator. Never reads user files."""

import json
import random
import sqlite3
import sys
import uuid
from pathlib import Path

from common import B, F, R, digest

seed = 140297
sizes = [1, 5, 10, 16, 17, 25, 50, 100, 128, 250, 500, 1024, 2048]
counts = [1000, 10000, 100000, 500000, 1000000, 5000000, 10000000]
names = (
    [f"mib{x}" for x in sizes]
    + [f"rows{x}" for x in counts]
    + [
        "wide50",
        "wide100",
        "wide500",
        "tables10",
        "tables100",
        "tables1000",
        "export1000",
        "export5000",
        "export10000",
        "export100000",
        "long",
        "blob",
        "empty",
        "emptytable",
        "generated",
    ]
)


def realistic(c):
    r = random.Random(seed)
    c.executescript("""
 CREATE TABLE customers(id INTEGER PRIMARY KEY, name TEXT, city TEXT, since TEXT, score REAL, uid TEXT, note TEXT);
 CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT UNIQUE);
 CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, price INTEGER);
 CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), product_id INTEGER REFERENCES products(id), user_id INTEGER REFERENCES users(id), cents INTEGER, stamp TEXT, status TEXT, note TEXT);
 CREATE TABLE transactions(id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id), cents INTEGER);
 CREATE TABLE events(id INTEGER PRIMARY KEY, payload TEXT, stamp TEXT);
 CREATE TABLE logs(id INTEGER PRIMARY KEY, message TEXT, content BLOB);
 CREATE TABLE analytics(event_id INTEGER,visitor INTEGER, PRIMARY KEY(event_id,visitor)) WITHOUT ROWID;
 CREATE VIEW recent AS SELECT id,stamp FROM orders WHERE stamp>'2025-09-01';
 CREATE INDEX by_customer ON orders(customer_id,stamp);
 CREATE INDEX by_status ON orders(status);
 CREATE INDEX by_day ON orders(stamp);
 CREATE INDEX by_name ON customers(name);
 CREATE INDEX by_order ON transactions(order_id);
 """)
    c.executemany(
        "insert into users values(?,?)",
        ((i, f"user{i}@example.invalid") for i in range(1, 101)),
    )
    c.executemany(
        "insert into products values(?,?,?)",
        ((i, "Item " + str(i), r.randrange(500, 9999)) for i in range(1, 101)),
    )
    c.executemany(
        "insert into customers values(?,?,?,?,?,?,?)",
        (
            (
                i,
                "Name%04d" % i,
                r.choice(["Pune", "京都", "München", "دبي", "Bali 🌏"]),
                "2024-01-%02d" % (i % 28 + 1),
                r.random(),
                str(uuid.UUID(int=r.getrandbits(128), version=4)),
                None if i % 4 else "repeat",
            )
            for i in range(1, 1001)
        ),
    )

    def orders():
        for i in range(1, 10001):
            yield (
                i,
                1 if r.random() < 0.7 else r.randint(1, 1000),
                r.randint(1, 100),
                r.randint(1, 100),
                r.randint(10, 50000),
                "2025-%02d-%02dT08:00:00Z" % (i % 12 + 1, i % 28 + 1),
                r.choice(["paid"] * 8 + ["open", "void"]),
                None if i % 6 == 0 else "line %05d" % i,
            )

    c.executemany("insert into orders values(?,?,?,?,?,?,?,?)", orders())
    c.executescript("""
 INSERT INTO transactions SELECT id,id,cents FROM orders;
 INSERT INTO events SELECT id,'{"seq":'||id||'}',stamp FROM orders WHERE id<=1000;
 INSERT INTO analytics SELECT id,id%30 FROM events;
 INSERT INTO logs VALUES(-9223372036854775808,'minimum',X''),(9223372036854775807,'maximum',X'ABCD');
 CREATE TRIGGER audit AFTER UPDATE ON orders BEGIN INSERT INTO logs(message) VALUES('changed'); END;
 """)
    c.executemany(
        "insert into logs values(?,?,?)",
        ((i, "長" * 600, r.randbytes(i % 4 * 500)) for i in range(1, 51)),
    )


def fill(c, n):
    for first in range(1, n + 1, 100000):
        c.execute(
            "WITH RECURSIVE seq(x) AS (VALUES(?) UNION ALL SELECT x+1 FROM seq WHERE x<?) INSERT INTO records SELECT x,x%97 FROM seq",
            (first, min(n, first + 99999)),
        )


def generate(name):
    assert name in names
    f = F / (name + ".db")
    if f.exists():
        raise FileExistsError(f)
    c = sqlite3.connect(f)
    c.executescript(
        "pragma page_size=4096;pragma journal_mode=DELETE;pragma foreign_keys=ON;pragma synchronous=OFF;pragma cache_size=-8192;vacuum;"
    )
    if name.startswith("mib"):
        size = int(name[3:])
        if size >= 5:
            realistic(c)
        else:
            c.execute("create table customers(id INTEGER PRIMARY KEY,name TEXT)")
            c.executemany(
                "insert into customers values(?,?)",
                ((i, "Name" + str(i)) for i in range(1, 1001)),
            )
            c.execute(
                "create table logs(id INTEGER PRIMARY KEY,message TEXT,content BLOB)"
            )
        target = size * 256
        count = 0
        while (remain := target - c.execute("pragma page_count").fetchone()[0]) > 0:
            n = min(5000, max(1, int(remain * 0.98)))
            c.execute(
                "WITH RECURSIVE s(n) AS (VALUES(1) UNION ALL SELECT n+1 FROM s WHERE n<?) INSERT INTO logs SELECT n+?,'log',zeroblob(3456+n%100) FROM s",
                (n, count + 100),
            )
            count += n
    elif name.startswith("rows"):
        c.execute("create table records(id INTEGER PRIMARY KEY,value INTEGER)")
        fill(c, int(name[4:]))
    elif name.startswith("wide"):
        n = int(name[4:])
        c.execute(
            "create table wide(" + ",".join("c%d INT" % i for i in range(n)) + ")"
        )
        c.executemany(
            "insert into wide values(" + ",".join("?" * n) + ")",
            ([j] * n for j in range(100)),
        )
    elif name.startswith("tables"):
        for j in range(int(name[6:])):
            c.execute(f"CREATE TABLE t{j:04}(id INTEGER PRIMARY KEY)")
        c.execute("insert into t0000 values(1)")
    elif name.startswith("export"):
        n = int(name[6:])
        c.execute("create table records(id INTEGER PRIMARY KEY,value TEXT,n INTEGER)")
        c.executemany(
            "insert into records values(?,?,?)",
            (
                (
                    i,
                    [None, "", "こんにちは", '"comma,\n', "@test", "line", "é", "𐐀"][
                        i % 8
                    ],
                    2**63 - 1 - i,
                )
                for i in range(n)
            ),
        )
    elif name == "emptytable":
        c.execute("create table records(x)")
    elif name == "generated":
        c.execute("create table records(x,y AS (x*2))")
    elif name in ["long", "blob"]:
        c.execute("create table records(x)")
        c.execute(
            "insert into records values(?)",
            ("x" * 500000 if name == "long" else bytes(500000),),
        )
    c.commit()
    c.close()
    c = (
        sqlite3.connect(f.as_uri() + "?mode=ro", uri=True)
        if f.is_absolute()
        else sqlite3.connect("file:" + str(f) + "?mode=ro", uri=True)
    )
    assert (
        c.execute("pragma integrity_check").fetchall() == [("ok",)]
        and not c.execute("pragma foreign_key_check").fetchall()
    )
    tables = {
        t: c.execute(f'select count(*) from "{t}"').fetchone()[0]
        for (t,) in c.execute("select name from sqlite_master where type='table'")
    }
    c.close()
    assert not Path(str(f) + "-wal").exists()
    return dict(
        bytes=f.stat().st_size,
        rows=tables,
        seed=seed,
        sha256=digest(f),
        sqlite=sqlite3.sqlite_version,
    )


if __name__ == "__main__":
    m = (
        json.loads((R / "fixtures.json").read_text())
        if (R / "fixtures.json").exists()
        else {}
    )
    for name in sys.argv[1:] or ["mib1", "mib5", "export1000", "export5000", "wide50"]:
        f = F / (name + ".db")
        if f.exists():
            known = m.get(name) or json.load(open(B / "results/fixtures.json")).get(
                name
            )
            if not known or digest(f) != known["sha256"]:
                raise FileExistsError(
                    "Unexpected fixture. Move it to a safe location first: " + str(f)
                )
            m[name] = known
        else:
            m[name] = generate(name)
        print(name, m[name]["bytes"])
    (R / "fixtures.json").write_text(json.dumps(m, indent=1))
