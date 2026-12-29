"""Static SQL only, against our deterministic synthetic schema."""

from random import Random

r = Random(140297)


def suite():
    q = {}
    for n in (100, 1000, 10000):
        q[f"limit{n}"] = (
            f"SELECT id,customer_id,cents FROM orders ORDER BY id LIMIT {n}"
        )
    for name, where in {
        "primary": "id=1042",
        "random_index": f"id={r.randint(1, 10000)}",
        "random_scan": "note='line %05d'" % r.randint(1, 10000),
        "exact": "status='open'",
        "prefix": "note LIKE 'line 000%'",
        "contains": "instr(note,'042')>0",
        "nocase": "note='LINE 01043' COLLATE NOCASE",
        "and": "customer_id=1 AND cents>49000 AND status='paid'",
        "or": "cents<500 OR user_id=95 OR product_id=12",
        "date": "stamp BETWEEN '2025-03-01' AND '2025-05-01'",
        "range": "cents BETWEEN 100 AND 499",
        "null": "note IS NULL",
    }.items():
        q[name] = "SELECT id FROM orders WHERE " + where + " ORDER BY id"
    for n in (10, 100, 1000, 10000):
        q["in" + str(n)] = (
            "SELECT id FROM orders WHERE id IN ("
            + ",".join(map(str, r.sample(range(1, 10001), n)))
            + ") ORDER BY id"
        )
    for name, order in {
        "asc": "id",
        "desc": "id DESC",
        "unindexed": "cents,id",
        "multi": "status,cents DESC,id",
    }.items():
        q[name] = "SELECT id,cents FROM orders ORDER BY " + order + " LIMIT 100"
    for key, off in [
        ("first", 0),
        ("deep", 9500),
        ("random_page", r.randrange(0, 9900)),
    ]:
        q[key] = f"SELECT id FROM orders ORDER BY id LIMIT 100 OFFSET {off}"
    q["keyset"] = "SELECT id FROM orders WHERE id>9500 ORDER BY id LIMIT 100"
    for name, expr in {
        "count": "COUNT(*)",
        "sum": "SUM(cents)",
        "avg": "AVG(cents)",
        "minmax": "MIN(cents),MAX(cents)",
        "many": "COUNT(*),SUM(cents),AVG(cents),MIN(cents),MAX(cents)",
    }.items():
        q[name] = "SELECT " + expr + " FROM orders"
    q["group"] = "SELECT status,COUNT(*) FROM orders GROUP BY status ORDER BY status"
    q["having"] = (
        "SELECT customer_id,COUNT(*) FROM orders GROUP BY customer_id HAVING COUNT(*)>3 ORDER BY customer_id"
    )
    q["distinct"] = "SELECT DISTINCT status FROM orders ORDER BY status"
    for name, columns, joins in [
        ("join2", "c.name", ""),
        ("join3", "c.name,p.price", " JOIN products p ON p.id=o.product_id"),
        (
            "join5",
            "c.name,p.price,u.email,t.cents",
            " JOIN products p ON p.id=o.product_id JOIN users u ON u.id=o.user_id JOIN transactions t ON t.order_id=o.id",
        ),
    ]:
        q[name] = (
            f"SELECT o.id,{columns} FROM orders o JOIN customers c ON o.customer_id=c.id{joins} ORDER BY o.id LIMIT 100"
        )
    q.update(
        left_join="SELECT p.id AS product,o.id AS order_id FROM products p LEFT JOIN orders o ON p.id=o.product_id ORDER BY p.id,o.id LIMIT 100",
        subquery="SELECT id FROM orders WHERE cents>(SELECT AVG(cents) FROM orders) ORDER BY id LIMIT 100",
        correlated="SELECT c.id,(SELECT count(*) FROM orders o WHERE o.customer_id=c.id) FROM customers c ORDER BY c.id LIMIT 100",
        cte="WITH a AS (SELECT status,SUM(cents) AS total FROM orders GROUP BY status) SELECT * FROM a ORDER BY status",
        window="SELECT id,ROW_NUMBER() OVER (PARTITION BY status ORDER BY id) FROM orders ORDER BY id LIMIT 100",
        json="SELECT id,json_extract(payload,'$.seq') FROM events ORDER BY id LIMIT 100",
    )
    return q
