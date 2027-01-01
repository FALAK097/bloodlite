"""Generate deterministic synthetic fixtures outside the product."""

from pathlib import Path
import sqlite3

setup, query = [
    part.split("```")[0] for part in Path("docs/SPEC.md").read_text().split("```sql\n")[1:]
]


def sample():
    """Small Bookshop database used by unit tests and diff fixtures."""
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


def demo():
    """Bundled Bookshop demo with a deterministic 1,000,000-row records table."""
    db = sqlite3.connect(":memory:")
    db.executescript("PRAGMA page_size=4096; PRAGMA journal_mode=DELETE;")
    db.executescript(setup)
    db.execute("CREATE TABLE records (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
    db.executemany(
        "INSERT INTO records VALUES (?, ?)",
        ((i, i % 2) for i in range(1, 1_000_001)),
    )
    assert db.execute("select count(*) from records").fetchone() == (1_000_000,)
    assert db.execute(query).fetchall() == [
        ("Mira Shah", 2, 3749),
        ("Alex Chen", 1, 750),
    ]
    return db.serialize()


if __name__ == "__main__":
    Path("bookshop.db").write_bytes(sample())
