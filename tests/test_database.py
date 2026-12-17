import sqlite3

import pytest

from onyx_vault.database import Database, StaleVaultSessionError


@pytest.fixture
def db(tmp_path):

    db_file = tmp_path / "test_vault.db"
    return Database(str(db_file))


def test_empty_database_on_init(db):

    assert db.get_master_hash() is None
    assert db.get_master_salt() is None
    assert db.get_all_services() == []


def test_save_hash_salt_blocks_overwrite(db):
    fake_hash = b"1234567890"
    fake_salt = b"abcdefghij"

    db.save_hash_salt(fake_hash, fake_salt)

    assert db.get_master_hash() == fake_hash
    assert db.get_master_salt() == fake_salt

    with pytest.raises(sqlite3.IntegrityError):
        db.save_hash_salt(b"nowy_hash", b"nowa_sol")


def test_update_hash_salt(db):
    db.save_hash_salt(b"stary_hash", b"stara_sol")
    db.update_hash_salt(b"nowy_hash", b"nowa_sol")

    assert db.get_master_hash() == b"nowy_hash"
    assert db.get_master_salt() == b"nowa_sol"


def test_add_and_get_entry(db):
    db.add_entry("Netflix", "jan@kowalski.pl", b"zaszyfrowane_haslo_123")

    services = db.get_all_services()
    assert services == [(1, "Netflix")]

    entry = db.get_entry_by_id(1)
    assert entry == (1, "Netflix", "jan@kowalski.pl", b"zaszyfrowane_haslo_123")


def test_get_nonexistent_entry_returns_none(db):
    assert db.get_entry_by_id(999) is None


def test_update_entry_fields(db):
    db.add_entry("Netflix", "stary@mail.pl", b"stare_haslo")

    db.update_service_name(1, "HBO Max")
    db.update_login(1, "nowy@mail.pl")
    db.update_password(1, b"nowe_haslo")

    entry = db.get_entry_by_id(1)
    assert entry == (1, "HBO Max", "nowy@mail.pl", b"nowe_haslo")


def test_delete_entry(db):
    db.add_entry("Spotify", "user1", b"pass1")
    db.delete_entry(1)

    assert db.get_entry_by_id(1) is None
    assert db.get_all_services() == []


def test_export_reads_entries_from_isolated_memory_database():
    db = Database(":memory:")
    assert db.if_valve_empty() is True
    assert db.add_entry("Serwis", "Login", b"encrypted")
    assert db.get_all_full_entries() == [("Serwis", "Login", b"encrypted")]
    assert db.if_valve_empty() is False
    assert Database(":memory:").get_all_full_entries() == []


def test_master_rotation_rejects_changes_after_snapshot(db):
    old_credentials = (b"old-auth", b"old-hash", b"old-enc")
    new_credentials = (b"new-auth", b"new-hash", b"new-enc")
    db.save_master_credentials(*old_credentials)
    assert db.add_entry("Serwis", "Login", b"old-password")
    snapshot = db.get_all_encrypted_entries()

    other_session = Database(db.db_path)
    assert other_session.add_entry("Serwis", "Inny login", b"other-password")

    assert not db.update_master_and_vault(
        *new_credentials,
        [(b"new-password", 1)],
        expected_entries=snapshot,
        expected_credentials=old_credentials,
    )
    assert db.get_master_credentials() == old_credentials
    assert db.get_all_encrypted_entries() == [
        (1, b"old-password"),
        (2, b"other-password"),
    ]


def test_stale_session_cannot_add_or_update_password_after_rotation(db):
    old_credentials = (b"old-auth", b"old-hash", b"old-enc")
    new_credentials = (b"new-auth", b"new-hash", b"new-enc")
    db.save_master_credentials(*old_credentials)
    assert db.add_entry("Serwis", "Login", b"old-password")
    stale_session = Database(db.db_path)
    assert db.update_master_and_vault(
        *new_credentials,
        [(b"new-password", 1)],
        expected_entries=[(1, b"old-password")],
        expected_credentials=old_credentials,
    )

    with pytest.raises(StaleVaultSessionError):
        stale_session.add_entry(
            "Inny serwis", "Login", b"stale", expected_credentials=old_credentials
        )
    with pytest.raises(StaleVaultSessionError):
        stale_session.update_password(1, b"stale", expected_credentials=old_credentials)

    assert db.get_all_encrypted_entries() == [(1, b"new-password")]
    db.update_password(1, b"current", expected_credentials=new_credentials)
    assert db.get_password(1) == b"current"


def test_restore_checks_credentials_before_replacing_database(db, tmp_path):
    backup_path = tmp_path / "backup.db"
    credentials = (b"auth", b"hash", b"enc")
    db.save_master_credentials(*credentials)
    assert db.add_entry("Serwis", "Login", b"backup-password")
    assert db.create_backup(backup_path)
    db.update_password(1, b"current-password")

    assert not db.restore_from_backup(
        backup_path, expected_credentials=(b"other", b"hash", b"enc")
    )
    assert db.get_password(1) == b"current-password"
    assert db.restore_from_backup(backup_path, expected_credentials=credentials)
    assert db.get_password(1) == b"backup-password"
