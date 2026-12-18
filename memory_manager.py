import sqlite3
from datetime import datetime

class MemoryManager:
    def __init__(self, db_path="pet_memory.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT,
                    content TEXT,
                    timestamp TEXT
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS long_term_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT UNIQUE,
                    timestamp TEXT
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS pet_stats (
                    key TEXT PRIMARY KEY,
                    value INTEGER
                )
            """)
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS clipboard_hoard (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snippet TEXT UNIQUE,
                    timestamp TEXT
                )
            """)
            self.conn.execute("INSERT OR IGNORE INTO pet_stats (key, value) VALUES ('xp', 0)")

    def add_xp(self, amount=10):
        with self.conn:
            self.conn.execute("UPDATE pet_stats SET value = value + ? WHERE key = 'xp'", (amount,))
        return self.get_stats()

    def get_stats(self):
        cur = self.conn.execute("SELECT value FROM pet_stats WHERE key = 'xp'")
        row = cur.fetchone()
        xp = row[0] if row else 0
        if xp >= 200:
            return xp, "Celestial Elder", "purple"
        elif xp >= 80:
            return xp, "Sky Drake", "blue"
        return xp, "Hatchling", "default"

    def add_clipboard_item(self, text):
        clean = text.strip()
        if not clean or len(clean) > 2000:
            return
        with self.conn:
            self.conn.execute("DELETE FROM clipboard_hoard WHERE snippet = ?", (clean,))
            self.conn.execute(
                "INSERT INTO clipboard_hoard (snippet, timestamp) VALUES (?, ?)",
                (clean, datetime.now().isoformat())
            )
            self.conn.execute("""
                DELETE FROM clipboard_hoard WHERE id NOT IN (
                    SELECT id FROM clipboard_hoard ORDER BY id DESC LIMIT 10
                )
            """)

    def get_clipboard_hoard(self):
        cur = self.conn.execute("SELECT snippet FROM clipboard_hoard ORDER BY id DESC LIMIT 10")
        return [r[0] for r in cur.fetchall()]

    def add_message(self, role, content):
        with self.conn:
            self.conn.execute(
                "INSERT INTO chat_history (role, content, timestamp) VALUES (?, ?, ?)",
                (role, content, datetime.now().isoformat())
            )

    def get_recent_messages(self, limit=8):
        cursor = self.conn.execute(
            "SELECT role, content FROM chat_history ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return list(reversed(cursor.fetchall()))

    def save_fact(self, fact):
        fact = fact.strip()
        if not fact or fact.upper() == "NONE":
            return
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO long_term_facts (fact, timestamp) VALUES (?, ?)",
                (fact, datetime.now().isoformat())
            )

    def get_all_facts(self):
        cursor = self.conn.execute("SELECT fact FROM long_term_facts")
        return [row[0] for row in cursor.fetchall()]
