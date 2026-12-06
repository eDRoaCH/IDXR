import sqlite3
from pathlib import Path
import time

class Db:
    def __init__(self, db_path="db/indexer.db"):
        self.db_path = db_path
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)

        #sqllite disables fk by default
        self.conn.execute("PRAGMA foreign_keys = ON;")

        self.create_tables()
    
    def create_tables(self):
        with self.conn:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS collections (
                    uuid TEXT NOT NULL,
                    path TEXT NOT NULL,
                    last_scan INTEGER,
                    PRIMARY KEY (uuid, path)
                );

                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    collection_uuid TEXT NOT NULL,
                    relative_path TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    modified_at INTEGER NOT NULL,
                    last_seen INTEGER NOT NULL
                );
                """
            ) 
    fs
    def close(self):
        self.conn.close()

    def add_scan(self, uuid, path):
        #TODO: not currently catching duplicates, which will fail. i can either try/except or use INSERT OR IGNORE
        cursor = self.conn.cursor()
        query = "INSERT INTO collections (uuid, path) VALUES (?, ?)"
        cursor.execute(query, (str(uuid), str(path)))
        self.conn.commit()

    
    def update_scan_time(self, uuid, path, scan_time):
        cursor = self.conn.cursor()
        query = "UPDATE collections SET last_scan = ? WHERE uuid = ? AND path = ?"
        cursor.execute(query, (int(scan_time), str(uuid), str(path)))
        self.conn.commit()
    
    def check_file(self, file):
        cursor = self.conn.cursor()
        query = "SELECT * FROM files WHERE sha256 = ? AND modified_at = ? AND relative_path = ? AND collection_uuid = ?"
        cursor.execute(query, (str(file.sha256), int(file.last_modification_time), str(file.relative_posix), str(file.collection_uuid)))
        result = cursor.fetchone()
        return result is not None

    def add_file(self, file):
        # TODO: move duplicate prevention inline or make this private and give a new interface
        last_seen = time.time()
        cursor = self.conn.cursor()
        query = """INSERT INTO files (
            collection_uuid, relative_path, extension, sha256, size_bytes, modified_at, last_seen) 
            VALUES (?, ?, ?, ?, ?, ?, ?)"""
        cursor.execute(query, (
            str(file.collection_uuid), 
            str(file.relative_posix), 
            str(file.extension), 
            str(file.sha256), 
            int(file.size_bytes), 
            int(file.last_modification_time), 
            int(last_seen)))
        self.conn.commit()

    def update_file(self, file):
        last_seen = time.time()
        cursor = self.conn.cursor()
        query = "UPDATE files SET last_seen = ? WHERE sha256 = ? AND modified_at = ? AND relative_path = ? AND collection_uuid = ?"
        cursor.execute(query, (int(last_seen), str(file.sha256), int(file.last_modification_time), str(file.relative_posix), str(file.collection_uuid)))
        self.conn.commit()