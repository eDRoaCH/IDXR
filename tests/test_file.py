import pytest
from file import File
import uuid 
import os
from datetime import datetime

TEST_UUID = uuid.UUID("12345678-1234-5678-1234-567812345678")

@pytest.fixture
def collection_uuid(scope="module"):
    return TEST_UUID


def test_file_metadata(tmp_path):
    f = tmp_path / "hello.txt"
    f.write_text("hello")

    result = File(f, tmp_path, collection_uuid)

    assert result.relative_posix == "hello.txt"
    assert result.extension == "txt"
    assert result.size_bytes == 5
    assert result.sha256 == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    assert result.collection_uuid == collection_uuid


@pytest.mark.parametrize("content,expected_size", [(b"", 0), (b"hello", 5)])
def test_size(tmp_path, collection_uuid, content, expected_size):
    f = tmp_path / "a.bin"
    f.write_bytes(content)
    assert File(f, tmp_path, collection_uuid).size_bytes == expected_size


def test_modification_time(tmp_path, collection_uuid):
    f = tmp_path / "a.txt"
    f.write_text("hello")

    known = 1_700_000_000  # fixed epoch 
    os.utime(f, (known, known))  # (atime, mtime)
    known_dt = datetime.fromtimestamp(known)

    result = File(f, tmp_path, collection_uuid)

    assert result.last_modification_time == known
    assert result.get_h_datetime() == known_dt


def test_directory_not_scanned(tmp_path, collection_uuid):
    with pytest.raises(ValueError, match="Path must be file"):
        File(tmp_path, tmp_path, collection_uuid)


@pytest.mark.parametrize("size,expected", [
    (0, "0.0 B"),
    (1023, "1023.0 B"),
    (1024, "1.0 KiB"),
    (1536, "1.5 KiB"),
    (1024**2, "1.0 MiB"),
    (1024**4, "1.0 TiB"),
    (1024**5, "1024.0 TiB"),  # remains TiB
])
def test_human_size(size, expected):
    assert File.human_size(size) == expected    