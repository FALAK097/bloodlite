"""Generate Bookshop from the implementation contract, outside the product."""

from pathlib import Path
import sqlite3

setup, query = [
    part.split("```")[0] for part in Path("SPEC.md").read_text().split("```sql\n")[1:]
]


def sample():
    db = sqlite3.connect(":memory:")
    db.executescript(setup)
    assert db.execute(query).fetchall() == [
        ("Mira Shah", 2, 3749),
        ("Alex Chen", 1, 750),
    ]
    assert db.execute(
        "select customer_id,note from orders where id=?", (1042,)
    ).fetchone() == (17, None)
    return db.serialize()


if __name__ == "__main__":
    Path("bookshop.db").write_bytes(sample())
