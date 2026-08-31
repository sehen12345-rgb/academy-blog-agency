"""
database.py
SQLite DB 초기화 및 CRUD 헬퍼.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from config import DB_PATH


# ── 초기화 ────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT NOT NULL,
    academy_name     TEXT NOT NULL,
    academy_type     TEXT,
    location         TEXT,
    contact          TEXT,
    naver_place_url  TEXT,
    website_url      TEXT,
    style_notes      TEXT,
    created_at       TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS naver_accounts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    label        TEXT NOT NULL,
    naver_id     TEXT NOT NULL,
    cookie_path  TEXT,
    notes        TEXT,
    created_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id            INTEGER REFERENCES clients(id) ON DELETE SET NULL,
    account_id           INTEGER REFERENCES naver_accounts(id) ON DELETE SET NULL,
    campaign_name        TEXT NOT NULL,
    post_type            TEXT NOT NULL,
    primary_keyword      TEXT,
    secondary_keywords   TEXT,
    hashtags             TEXT,
    insert_url           TEXT,
    target_audience      TEXT,
    special_instructions TEXT,
    deadline             TEXT,
    status               TEXT DEFAULT 'pending',
    created_at           TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS posts (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER REFERENCES orders(id) ON DELETE CASCADE,
    generated_text TEXT,
    published_url  TEXT,
    published_at   TEXT,
    status         TEXT DEFAULT 'draft',
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS keyword_searches (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword         TEXT NOT NULL,
    pc_monthly      INTEGER DEFAULT 0,
    mobile_monthly  INTEGER DEFAULT 0,
    competition     TEXT,
    searched_at     TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db():
    with get_conn() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Clients ───────────────────────────────────────────────────────

def get_all_clients() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM clients ORDER BY academy_name"
        ).fetchall()
    return [dict(r) for r in rows]


def get_client(client_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM clients WHERE id=?", (client_id,)
        ).fetchone()
    return dict(row) if row else None


def save_client(data: dict) -> int:
    cols = ["name", "academy_name", "academy_type", "location",
            "contact", "naver_place_url", "website_url", "style_notes"]
    if "id" in data and data["id"]:
        sets = ", ".join(f"{c}=?" for c in cols)
        vals = [data.get(c, "") for c in cols] + [data["id"]]
        with get_conn() as conn:
            conn.execute(f"UPDATE clients SET {sets} WHERE id=?", vals)
        return data["id"]
    else:
        vals = [data.get(c, "") for c in cols]
        with get_conn() as conn:
            cur = conn.execute(
                f"INSERT INTO clients ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",
                vals
            )
        return cur.lastrowid


def delete_client(client_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM clients WHERE id=?", (client_id,))


# ── Naver Accounts ────────────────────────────────────────────────

def get_all_accounts() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM naver_accounts ORDER BY label").fetchall()
    return [dict(r) for r in rows]


def save_account(data: dict) -> int:
    cols = ["label", "naver_id", "cookie_path", "notes"]
    if "id" in data and data["id"]:
        sets = ", ".join(f"{c}=?" for c in cols)
        vals = [data.get(c, "") for c in cols] + [data["id"]]
        with get_conn() as conn:
            conn.execute(f"UPDATE naver_accounts SET {sets} WHERE id=?", vals)
        return data["id"]
    else:
        vals = [data.get(c, "") for c in cols]
        with get_conn() as conn:
            cur = conn.execute(
                f"INSERT INTO naver_accounts ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",
                vals
            )
        return cur.lastrowid


def delete_account(account_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM naver_accounts WHERE id=?", (account_id,))


# ── Orders ────────────────────────────────────────────────────────

def get_all_orders(status_filter: str = "") -> list[dict]:
    with get_conn() as conn:
        if status_filter:
            rows = conn.execute(
                """SELECT o.*, c.academy_name, c.academy_type, c.location,
                          a.label as account_label
                   FROM orders o
                   LEFT JOIN clients c ON o.client_id=c.id
                   LEFT JOIN naver_accounts a ON o.account_id=a.id
                   WHERE o.status=?
                   ORDER BY o.created_at DESC""",
                (status_filter,)
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT o.*, c.academy_name, c.academy_type, c.location,
                          a.label as account_label
                   FROM orders o
                   LEFT JOIN clients c ON o.client_id=c.id
                   LEFT JOIN naver_accounts a ON o.account_id=a.id
                   ORDER BY o.created_at DESC"""
            ).fetchall()
    return [dict(r) for r in rows]


def get_order(order_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            """SELECT o.*, c.academy_name, c.academy_type, c.location,
                      c.naver_place_url, c.website_url, c.style_notes,
                      a.label as account_label, a.naver_id, a.cookie_path
               FROM orders o
               LEFT JOIN clients c ON o.client_id=c.id
               LEFT JOIN naver_accounts a ON o.account_id=a.id
               WHERE o.id=?""",
            (order_id,)
        ).fetchone()
    return dict(row) if row else None


def save_order(data: dict) -> int:
    cols = ["client_id", "account_id", "campaign_name", "post_type",
            "primary_keyword", "secondary_keywords", "hashtags",
            "insert_url", "target_audience", "special_instructions",
            "deadline", "status"]
    if "id" in data and data["id"]:
        sets = ", ".join(f"{c}=?" for c in cols)
        vals = [data.get(c) for c in cols] + [data["id"]]
        with get_conn() as conn:
            conn.execute(f"UPDATE orders SET {sets} WHERE id=?", vals)
        return data["id"]
    else:
        if not data.get("status"):
            data["status"] = "pending"
        vals = [data.get(c) for c in cols]
        with get_conn() as conn:
            cur = conn.execute(
                f"INSERT INTO orders ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",
                vals
            )
        return cur.lastrowid


def update_order_status(order_id: int, status: str):
    with get_conn() as conn:
        conn.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))


def delete_order(order_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM orders WHERE id=?", (order_id,))


# ── Posts ─────────────────────────────────────────────────────────

def get_post_by_order(order_id: int) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM posts WHERE order_id=? ORDER BY id DESC LIMIT 1",
            (order_id,)
        ).fetchone()
    return dict(row) if row else None


def save_post(order_id: int, text: str) -> int:
    with get_conn() as conn:
        # 기존 draft 있으면 업데이트
        existing = conn.execute(
            "SELECT id FROM posts WHERE order_id=? AND status='draft'",
            (order_id,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE posts SET generated_text=?, created_at=? WHERE id=?",
                (text, datetime.now().isoformat(), existing["id"])
            )
            return existing["id"]
        else:
            cur = conn.execute(
                "INSERT INTO posts (order_id, generated_text, status) VALUES (?,?,'draft')",
                (order_id, text)
            )
            return cur.lastrowid


def mark_post_published(post_id: int, url: str):
    with get_conn() as conn:
        conn.execute(
            "UPDATE posts SET status='published', published_url=?, published_at=? WHERE id=?",
            (url, datetime.now().isoformat(), post_id)
        )


# ── Dashboard Stats ───────────────────────────────────────────────

def get_stats() -> dict:
    with get_conn() as conn:
        total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        published = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE status='published'"
        ).fetchone()[0]
        pending = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE status='pending'"
        ).fetchone()[0]
        generated = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE status='generated'"
        ).fetchone()[0]
        total_clients = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]

        # 이번 달 발행
        this_month = datetime.now().strftime("%Y-%m")
        monthly = conn.execute(
            "SELECT COUNT(*) FROM orders WHERE status='published' AND created_at LIKE ?",
            (f"{this_month}%",)
        ).fetchone()[0]

    return {
        "total_orders": total_orders,
        "published": published,
        "pending": pending,
        "generated": generated,
        "total_clients": total_clients,
        "monthly_published": monthly,
    }


# ── Keyword Searches ──────────────────────────────────────────────

def save_keyword_stats(stats: list) -> None:
    """KeywordStat 리스트를 DB에 저장."""
    with get_conn() as conn:
        for s in stats:
            conn.execute(
                """INSERT INTO keyword_searches
                   (keyword, pc_monthly, mobile_monthly, competition)
                   VALUES (?,?,?,?)""",
                (s.keyword, s.pc_monthly, s.mobile_monthly, s.competition),
            )


def get_recent_keywords(limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT * FROM keyword_searches
               ORDER BY searched_at DESC LIMIT ?""",
            (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def delete_keyword(keyword_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM keyword_searches WHERE id=?", (keyword_id,))


# ── Monthly Report ────────────────────────────────────────────────

def get_monthly_report_data(year: int, month: int) -> dict:
    """연/월 기준 클라이언트별 발행 현황 집계."""
    period = f"{year:04d}-{month:02d}"

    with get_conn() as conn:
        # 해당 월 발행 완료된 주문 전체
        rows = conn.execute(
            """SELECT o.id, o.campaign_name, o.post_type, o.primary_keyword,
                      o.client_id, o.created_at,
                      c.academy_name, c.academy_type, c.location, c.contact,
                      p.published_url, p.published_at
               FROM orders o
               LEFT JOIN clients c ON o.client_id = c.id
               LEFT JOIN posts p   ON p.order_id  = o.id AND p.status = 'published'
               WHERE o.status = 'published'
                 AND o.created_at LIKE ?
               ORDER BY c.academy_name, p.published_at""",
            (f"{period}%",)
        ).fetchall()

        total_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE created_at LIKE ?",
                                    (f"{period}%",)).fetchone()[0]
        total_clients = conn.execute("SELECT COUNT(*) FROM clients").fetchone()[0]

    # 클라이언트별 집계
    client_map: dict[int, dict] = {}
    for r in rows:
        cid = r["client_id"] or 0
        if cid not in client_map:
            client_map[cid] = {
                "academy_name":    r["academy_name"] or "(미지정)",
                "academy_type":    r["academy_type"] or "",
                "location":        r["location"] or "",
                "contact":         r["contact"] or "",
                "published_count": 0,
                "post_type_stats": {},
                "posts":           [],
            }
        cl = client_map[cid]
        cl["published_count"] += 1
        pt = r["post_type"] or "기타"
        cl["post_type_stats"][pt] = cl["post_type_stats"].get(pt, 0) + 1
        cl["posts"].append({
            "campaign_name":   r["campaign_name"] or "",
            "post_type":       r["post_type"] or "",
            "primary_keyword": r["primary_keyword"] or "",
            "published_url":   r["published_url"] or "",
            "published_at":    r["published_at"] or "",
        })

    return {
        "summary": {
            "total_published": len(rows),
            "total_clients":   total_clients,
            "total_orders":    total_orders,
        },
        "clients": list(client_map.values()),
    }
