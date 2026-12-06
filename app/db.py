"""SQLite 连接与建表。

文章以 Markdown 文件为唯一事实来源，数据库只做索引与渲染缓存，
随时可以删掉 data/blog.db 后重新入库。
"""

import sqlite3

from .config import DB_PATH

SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS post (
    id           INTEGER PRIMARY KEY,
    slug         TEXT    NOT NULL UNIQUE,   -- 由文件相对路径推导，如 2026/03-arkts-state
    title        TEXT    NOT NULL,
    summary      TEXT    NOT NULL DEFAULT '',
    author       TEXT    NOT NULL DEFAULT '',
    series       TEXT,
    level        TEXT,
    status       TEXT    NOT NULL DEFAULT 'published',  -- published | draft | deleted
    pub_date     TEXT    NOT NULL,
    updated_at   TEXT    NOT NULL,
    source_path  TEXT    NOT NULL UNIQUE,   -- 相对 content/posts 的 posix 路径
    content_hash TEXT    NOT NULL,
    raw_md       TEXT    NOT NULL,
    html         TEXT    NOT NULL,
    toc_json     TEXT    NOT NULL DEFAULT '[]',
    body_plain   TEXT    NOT NULL DEFAULT '',
    word_count   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_post_feed ON post(status, pub_date DESC);

CREATE TABLE IF NOT EXISTS tag (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS post_tag (
    post_id INTEGER NOT NULL REFERENCES post(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tag(id) ON DELETE CASCADE,
    PRIMARY KEY (post_id, tag_id)
);
CREATE INDEX IF NOT EXISTS idx_post_tag_tag ON post_tag(tag_id);

CREATE TABLE IF NOT EXISTS person (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    role      TEXT NOT NULL DEFAULT '',   -- 职务 / 分组
    expertise TEXT NOT NULL DEFAULT '',   -- 擅长内容
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ingest_log (
    id           INTEGER PRIMARY KEY,
    source_path  TEXT NOT NULL,
    status       TEXT NOT NULL,           -- ok | skipped | error | deleted
    message      TEXT,
    content_hash TEXT,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ingest_created ON ingest_log(created_at DESC);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def init_db() -> None:
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
