import pytest
from db import Db
from file import File
import uuid
import os
import time

TEST_UUID = uuid.UUID("12345678-1234-5678-1234-567812345678")

# TODO: additonal tests
# add duplicate file (once prevention is in place)
# test deeper paths

@pytest.fixture
def collection_uuid():
    return TEST_UUID

@pytest.fixture
def db():
    d = Db(":memory:")
    yield d
    d.close()

@pytest.fixture
def db_with_collection(db, collection_uuid):
    db.add_scan(collection_uuid, "/known/path")
    return db

@pytest.fixture
def make_file(tmp_path, collection_uuid):
    def _make(name="a.txt", content="hello", mtime=1_700_000_000):
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        os.utime(p, (mtime, mtime))
        return File(p, tmp_path, collection_uuid)
    return _make

def test_add_scan(db, collection_uuid):
    db.add_scan(collection_uuid, "/some/path")
    rows = db.conn.execute("SELECT uuid, path, last_scan FROM collections").fetchall()

    assert rows == [(str(collection_uuid), "/some/path", None)]

def test_update_scan_time(db_with_collection, collection_uuid):
    known = 1_700_000_000
    db_with_collection.update_scan_time(collection_uuid, "/known/path", known)
    rows = db_with_collection.conn.execute("SELECT uuid, path, last_scan FROM collections").fetchall()

    assert rows == [(str(collection_uuid), "/known/path", known)]

def test_add_file(db, make_file, collection_uuid):
    new = make_file(mtime=1_700_000_001)
    before = int(time.time())
    db.add_file(new)
    after = int(time.time())
    query = """SELECT 
    collection_uuid, relative_path, extension, sha256, size_bytes, modified_at, last_seen 
    FROM files
    """
    rows = db.conn.execute(query).fetchall()

    assert rows[0][0] == str(collection_uuid)
    assert rows[0][1] == "a.txt"
    assert rows[0][2] == "txt" 
    assert rows[0][3] == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"    
    assert rows[0][4] == 5
    assert rows[0][5] == 1700000001
    assert before <= rows[0][6] <= after

def test_check_file(make_file, db):
    static = make_file()
    db.add_file(static)

    assert db.check_file(static) is True

def test_check_non_existant_file(make_file, db):
    static = make_file()

    assert db.check_file(static) is False

def test_check_file_false_when_content_changes(db, make_file):
    db.add_file(make_file(content="hello"))
    changed = make_file(content="different")

    assert db.check_file(changed) is False

def test_check_file_false_when_mtime_changes(db, make_file):
    db.add_file(make_file(mtime=1_700_000_000))

    assert db.check_file(make_file(mtime=1_700_000_500)) is False

def test_update_file(db, make_file, collection_uuid):
    # TODO: this test is rather bad at testing the time because of 1s resolution.
    # time.sleep is a lazy and wasteful fix, may need to investigate monkeypatch
    db.add_file(make_file(content="hello"))
    changed = make_file(content="different")
    before = int(time.time())
    db.update_file(changed)
    after = int(time.time())
    query = """SELECT 
    collection_uuid, relative_path, extension, sha256, size_bytes, modified_at, last_seen 
    FROM files
    """
    rows = db.conn.execute(query).fetchall()

    assert before <= rows[0][6] <= after

