import ctypes as ct
import json
import os
import sqlite3
import subprocess
import sys
import time

from common import F, digest, env, save, sh
from workloads import suite

n = int(os.getenv("N", 30))
f = F / "mib5.db"
cases = suite()
d = env()
d.update(
    fixture=digest(f), size=f.stat().st_size, network="none", queries=cases, counts={}
)
oracle = sqlite3.connect("file:" + str(f) + "?mode=ro", uri=True)
expected = {k: list(map(list, oracle.execute(sql))) for k, sql in cases.items()}
d["counts"] = {k: len(v) for k, v in expected.items()}
save("engine-env", d)
if "wasm" in sys.argv or len(sys.argv) == 1:
    subprocess.run(
        ["node", "--max-old-space-size=512", "benchmarks/engines.mjs"],
        input=json.dumps(
            dict(path=str(f), cases=cases, iterations=n, expected=expected)
        ),
        text=True,
        timeout=300,
        check=True,
    )
if len(sys.argv) > 1 and "native" not in sys.argv:
    sys.exit()
cli = os.getenv("SQLITE_CLI", "/tmp/apps/usr/bin/sqlite3")
lib = os.getenv("BSQLITE_LIB", "/tmp/libbsqlite.so")
C = ct.CDLL(lib)
U, U32, A = ct.c_uint64, ct.c_uint32, ct.byref
db = U()
image = f.read_bytes()


def check(code):
    if code != 1:
        raise ValueError("ABI " + str(code))


check(C.bsqlite_open_image(image, len(image), 1, A(db)))


def timer():
    return time.perf_counter_ns() / 1e6


def native(sql):
    s = U()
    size = U32()
    val = ct.c_int64()
    real = ct.c_double()
    buf = ct.create_string_buffer(4096)
    needed = U()
    typ = U32()
    rows = []
    first = None
    data = sql.encode()
    t = timer()
    check(C.bsqlite_prepare(db, data, len(data), A(s)))
    prepared = timer()
    try:
        check(C.bsqlite_column_count(s, A(size)))
        while True:
            code = C.bsqlite_step(s)
            if code == 101:
                break
            if code != 100:
                raise ValueError("step " + str(code))
            row = []
            for j in range(size.value):
                check(C.bsqlite_column_type(s, j, A(typ)))
                if typ.value == 1:
                    check(C.bsqlite_column_int64(s, j, A(val)))
                    row.append(val.value)
                elif typ.value == 2:
                    check(C.bsqlite_column_double(s, j, A(real)))
                    row.append(real.value)
                elif typ.value == 3:
                    check(C.bsqlite_column_text(s, j, buf, 4096, A(needed)))
                    row.append(buf.raw[: needed.value].decode())
                elif typ.value == 5:
                    row.append(None)
                else:
                    raise ValueError("type")
            rows.append(row)
            if first is None:
                first = timer() - t
    finally:
        check(C.bsqlite_finalize(s))
    end = timer()
    return rows, dict(
        prepare=prepared - t, first=first, retrieve=end - prepared, total=end - t
    )


def command(sql):
    t = timer()
    out = subprocess.run(
        [cli, "-readonly", "-json", str(f), sql],
        capture_output=True,
        timeout=5,
        check=True,
    )
    end = timer()
    return [
        [v for _, v in x]
        for x in json.loads(out.stdout or b"[]", object_pairs_hook=list)
    ], dict(total=end - t)


d.update(cli=sh(cli + " --version"), native=digest(lib), data={})
for k, sql in cases.items():
    entries = d["data"][k] = {name: dict(samples=[]) for name in ["cli", "bsqlite"]}
    for i in range(-1, n):
        for name, fn in [("cli", command), ("bsqlite", native)][:: 1 if i % 2 else -1]:
            entry = entries[name]
            if "error" in entry:
                continue
            try:
                rows, values = fn(sql)
                if rows != expected[k]:
                    raise ValueError("incorrect result")
                values["rows_s"] = len(rows) * 1000 / values["total"]
                if i < 0:
                    entry["warmup"] = values
                else:
                    entry["samples"].append(values)
            except Exception as err:
                entry["error"] = str(err)[:180]
    save("native", d)
check(C.bsqlite_close(db))
