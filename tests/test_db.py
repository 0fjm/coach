import sqlite3
from pathlib import Path

import pytest

from trainer.db import MIGRATIONS, SnapshotChanged, connect, connect_ro, ensure_database, migrate, write_database


def test_migrate_is_idempotent(tmp_path):
    conn = connect(tmp_path / "t.db")
    migrate(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS)


def test_connect_ro_rejects_writes(tmp_path):
    connect(tmp_path / "t.db").close()
    ro = connect_ro(tmp_path / "t.db")
    with pytest.raises(sqlite3.OperationalError):
        ro.execute("INSERT INTO ftp_history VALUES ('2026-01-01', 250)")


@pytest.fixture
def cloud_db(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return tmp_path / "Mobile Documents" / "com~apple~CloudDocs" / "Coach #1" / "trainer.db"


def test_icloud_publishes_only_a_complete_snapshot(cloud_db):
    ensure_database(cloud_db)
    with write_database(cloud_db) as conn:
        conn.execute("INSERT INTO ftp_history VALUES ('2026-01-01', 250)")
        conn.commit()
        with connect_ro(cloud_db) as reader:
            assert reader.execute("SELECT COUNT(*) FROM ftp_history").fetchone()[0] == 0

    with connect_ro(cloud_db) as reader:
        assert reader.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
        assert reader.execute("SELECT ftp_w FROM ftp_history").fetchone()[0] == 250
    assert list(cloud_db.parent.iterdir()) == [cloud_db]


def test_icloud_preserves_snapshot_if_replaced_during_update(cloud_db):
    ensure_database(cloud_db)
    with pytest.raises(SnapshotChanged):
        with write_database(cloud_db) as conn:
            conn.execute("INSERT INTO ftp_history VALUES ('2026-01-01', 250)")
            conn.commit()
            remote = cloud_db.with_name("new.db")
            with sqlite3.connect(remote) as synced:
                migrate(synced)
                synced.execute("INSERT INTO ftp_history VALUES ('2026-01-01', 300)")
            synced.close()
            remote.replace(cloud_db)
    with connect_ro(cloud_db) as reader:
        assert reader.execute("SELECT ftp_w FROM ftp_history").fetchone()[0] == 300
