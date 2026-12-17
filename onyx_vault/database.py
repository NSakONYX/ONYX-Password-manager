import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from onyx_vault.paths import ensure_private_dir, get_db_path


class StaleVaultSessionError(Exception):
    """Klucz sesji nie odpowiada aktualnym danym skarbca."""


_UNCHECKED = object()


class Database:
    def __init__(self, db_path: str | Path | None = None):
        """Inicjalizacja - tworzenie bazy danych vault i tabel."""
        self._memory_uri = None
        if db_path == ":memory:":
            self.db_path = ":memory:"
            self._memory_uri = f"file:onyx-{uuid4().hex}?mode=memory&cache=shared"
            self._memory_anchor = self._connect()
        else:
            target = Path(db_path) if db_path is not None else get_db_path()
            ensure_private_dir(target.parent)
            self.db_path = str(target)

        with self._connect() as conn:
            cursor = conn.cursor()

            vault_tab = """
                CREATE TABLE IF NOT EXISTS vault (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    login TEXT NOT NULL,
                    encrypted_password BLOB NOT NULL,
                    UNIQUE(service COLLATE NOCASE, login COLLATE NOCASE)
                )
            """
            cursor.execute(vault_tab)

            master_secrets_tab = """
                CREATE TABLE IF NOT EXISTS master_secrets (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    auth_salt BLOB NOT NULL,
                    auth_hash BLOB NOT NULL,
                    enc_salt BLOB NOT NULL
                )
            """
            cursor.execute(master_secrets_tab)

            settings_tab = """
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    auto_clear_timer INTEGER NOT NULL DEFAULT 0 CHECK (auto_clear_timer >= 0),
                    dead_man_switch INTEGER NOT NULL DEFAULT 0 CHECK (dead_man_switch IN (0, 1))
                )
            """
            cursor.execute(settings_tab)
            cursor.execute("INSERT OR IGNORE INTO settings (id) VALUES (1)")

        if self.db_path != ":memory:" and sys.platform != "win32":
            if Path(self.db_path).exists():
                os.chmod(self.db_path, 0o600)

        conn.close()

    def _connect(self) -> sqlite3.Connection:
        if self._memory_uri is not None:
            return sqlite3.connect(self._memory_uri, uri=True)
        return sqlite3.connect(self.db_path)

    def delete_vault(
        self,
        *,
        expected_credentials: tuple[bytes, bytes, bytes] | None | object = _UNCHECKED,
    ) -> None:
        """Metoda czyszcząca zawartość tabeli vault"""
        with closing(self._connect()) as conn, conn:
            self._check_write_session(conn, expected_credentials)
            conn.execute("DELETE FROM vault")

    def delete_master_secrets(self) -> None:
        """Metoda czyszcząca zawartość tabeli master_secrets"""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM master_secrets")

        conn.close()

    def save_master_credentials(
        self, auth_salt: bytes, auth_hash: bytes, enc_salt: bytes
    ) -> None:
        """Zapisuje (lub nadpisuje) dane uwierzytelniające Master Password."""
        with self._connect() as conn:
            cursor = conn.cursor()

            command = """
                INSERT OR REPLACE INTO master_secrets (id, auth_salt, auth_hash, enc_salt)
                VALUES (1, ?, ?, ?)
            """
            cursor.execute(command, (auth_salt, auth_hash, enc_salt))

        conn.close()

    def get_master_credentials(self) -> tuple[bytes, bytes, bytes] | None:
        """Zwraca (auth_salt, auth_hash, enc_salt) albo None, jeśli tabela jest pusta."""
        with self._connect() as conn:
            cursor = conn.cursor()

            command = (
                "SELECT auth_salt, auth_hash, enc_salt FROM master_secrets WHERE id = 1"
            )
            cursor.execute(command)
            output = cursor.fetchone()

        conn.close()

        if output:
            return (output[0], output[1], output[2])
        return None

    @staticmethod
    def _check_write_session(
        conn: sqlite3.Connection, credentials: tuple[bytes, bytes, bytes] | None | object
    ) -> None:
        if credentials is _UNCHECKED:
            return
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute(
            "SELECT auth_salt, auth_hash, enc_salt FROM master_secrets WHERE id = 1"
        ).fetchone()
        if credentials is None or credentials != current:
            raise StaleVaultSessionError

    def add_entry(
        self,
        service_name: str,
        login: str,
        passw: bytes,
        *,
        expected_credentials: tuple[bytes, bytes, bytes] | None | object = _UNCHECKED,
    ) -> bool:
        """Dodaje wpis do tabeli vault. Zwraca False, jeśli para (serwis, login) już istnieje."""
        conn = self._connect()
        try:
            with conn:
                self._check_write_session(conn, expected_credentials)
                conn.execute(
                    "INSERT INTO vault (service, login, encrypted_password) VALUES (?, ?, ?)",
                    (service_name, login, passw),
                )
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def get_all_full_entries(self) -> list[tuple[str, str, bytes]]:
        """Pobiera wszystkie wpisy (serwis, login, zaszyfrowane hasło) do eksportu."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT service, login, encrypted_password FROM vault ORDER BY id"
            )
            entries = cursor.fetchall()
        conn.close()
        return entries

    def get_all_services(self) -> list[tuple[int, str, str]]:
        """Zwraca wszystkie zapisane serwisy w tabeli vault wraz z ich id oraz loginem."""
        with self._connect() as conn:
            cursor = conn.cursor()

            command = "SELECT id, service, login FROM vault"
            cursor.execute(command)
            output = list(cursor.fetchall())

        conn.close()

        return output

    def get_entry_by_id(self, index: int) -> tuple | None:
        """Zwraca cały wiersz z vault o danym id."""
        with self._connect() as conn:
            cursor = conn.cursor()

            command = "SELECT * FROM vault WHERE id = ?"
            cursor.execute(command, (index,))
            output = cursor.fetchone()

        conn.close()

        return output

    def delete_entry(self, index: int) -> None:
        """Usuwa wiersz o danym id z tabeli vault."""
        with self._connect() as conn:
            cursor = conn.cursor()

            command = "DELETE FROM vault WHERE id = ?"
            cursor.execute(command, (index,))

        conn.close()

    def update_service_name(self, index: int, service_name: str) -> bool:
        """Nadpisuje nazwę serwisu dla wiersza o danym id. Zwraca False przy duplikacie."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "UPDATE vault SET service = ? WHERE id = ?",
                    (service_name, index),
                )
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def update_password(
        self,
        index: int,
        passw: bytes,
        *,
        expected_credentials: tuple[bytes, bytes, bytes] | None | object = _UNCHECKED,
    ) -> None:
        """Nadpisuje zaszyfrowane hasło w tabeli vault dla wiersza o danym id."""
        with closing(self._connect()) as conn, conn:
            self._check_write_session(conn, expected_credentials)
            conn.execute(
                "UPDATE vault SET encrypted_password = ? WHERE id = ?", (passw, index)
            )

    def update_login(self, index: int, new_login: str) -> bool:
        """Nadpisuje login dla wiersza o danym id. Zwraca False przy duplikacie."""
        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    "UPDATE vault SET login = ? WHERE id = ?",
                    (new_login, index),
                )
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def get_password(self, index: int) -> bytes:
        with self._connect() as conn:
            cursor = conn.cursor()

            command = "SELECT encrypted_password FROM vault where id=?"
            cursor.execute(command, (index,))
            passw = cursor.fetchone()

        conn.close()

        return passw[0] if passw else None

    def get_all_encrypted_entries(self) -> list[tuple[int, bytes]]:
        """Pobiera ID i zaszyfrowane hasła wszystkich wpisów do ponownego szyfrowania."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, encrypted_password FROM vault ORDER BY id")
            out = cursor.fetchall()
        conn.close()

        return out

    def get_all_entries_with_passwords(self) -> list[tuple[int, str, str, bytes]]:
        """Pobiera ID i zaszyfrowane hasła wszystkich wpisów do ponownego szyfrowania."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, service, login, encrypted_password FROM vault")
            out = cursor.fetchall()
        conn.close()

        return out

    def update_master_and_vault(
        self,
        auth_salt: bytes,
        auth_hash: bytes,
        enc_salt: bytes,
        reencrypted_entries: list[tuple[bytes, int]],
        *,
        expected_entries: list[tuple[int, bytes]],
        expected_credentials: tuple[bytes, bytes, bytes],
    ) -> bool:
        """Atomowo aktualizuje dane mastera i wszystkie przeliczone wpisy."""
        try:
            with closing(self._connect()) as conn, conn:
                cursor = conn.cursor()
                cursor.execute("BEGIN IMMEDIATE")
                credentials = cursor.execute(
                    "SELECT auth_salt, auth_hash, enc_salt FROM master_secrets WHERE id = 1"
                ).fetchone()
                entries = cursor.execute(
                    "SELECT id, encrypted_password FROM vault ORDER BY id"
                ).fetchall()
                if credentials != expected_credentials or entries != expected_entries:
                    return False

                cursor.execute(
                    """
                    UPDATE master_secrets
                    SET auth_salt = ?, auth_hash = ?, enc_salt = ?
                    WHERE id = 1
                    """,
                    (auth_salt, auth_hash, enc_salt),
                )
                cursor.executemany(
                    "UPDATE vault SET encrypted_password = ? WHERE id = ?",
                    reencrypted_entries,
                )
            return True
        except sqlite3.Error:
            return False

    def create_backup(self, backup_path: str | Path) -> bool:
        """Tworzy spójną kopię zapasową bazy przez natywne API SQLite."""
        try:
            target = Path(backup_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            with (
                closing(self._connect()) as src_conn,
                closing(sqlite3.connect(target)) as dst_conn,
            ):
                src_conn.backup(dst_conn)
            return True
        except (sqlite3.Error, OSError):
            return False

    def get_auto_clear_timer(self) -> int:
        """Zwraca czas (w sekundach) auto-czyszczenia schowka (0 = ręcznie)."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT auto_clear_timer FROM settings WHERE id = 1")
            row = cursor.fetchone()
        conn.close()
        return row[0] if row else 0

    def update_auto_clear_timer(self, seconds: int) -> None:
        """Aktualizuje czas automatycznego czyszczenia schowka."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE settings SET auto_clear_timer = ? WHERE id = 1",
                (seconds,),
            )
        conn.close()

    def if_valve_empty(self) -> bool:
        """Sprawdza czy tablica valve jest pusta"""
        with self._connect() as conn:
            cursor = conn.cursor()
            out = cursor.execute("SELECT 1 FROM vault LIMIT 1").fetchone()

        conn.close()
        return out is None

    def get_setting_dead_man_switch(self) -> bool:
        """Zwraca ustawienie dead_man_switch (jeśli włączone - True)"""
        with self._connect() as conn:
            cursor = conn.cursor()
            out = cursor.execute(
                "SELECT dead_man_switch FROM settings WHERE id=1"
            ).fetchone()

        conn.close()
        return bool(out[0])

    def get_setting_clipboard_timeout(self) -> bool:
        """Zwraca ustawienie clipboard_timeout (jeśli inne niz 0 - True)"""
        with self._connect() as conn:
            cursor = conn.cursor()
            out = cursor.execute(
                "SELECT auto_clear_timer FROM settings WHERE id=1"
            ).fetchone()

        conn.close()
        return bool(out[0])

    def update_setting_dead_man_switch(self, sett: bool) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()

            if sett:
                cursor.execute("UPDATE settings SET dead_man_switch=1")
            else:
                cursor.execute("UPDATE settings SET dead_man_switch=0")
        conn.close()

    @staticmethod
    def read_backup_credentials(
        backup_path: str | Path,
    ) -> tuple[bytes, bytes, bytes] | None:
        """Waliduje plik backupu SQLite i zwraca (auth_salt, auth_hash, enc_salt) z master_secrets."""
        path = Path(backup_path)
        if not path.is_file():
            return None

        try:
            with open(path, "rb") as f:
                if f.read(16) != b"SQLite format 3\x00":
                    return None
        except OSError:
            return None

        try:
            uri = f"{path.resolve().as_uri()}?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as src_conn:
                cursor = src_conn.cursor()

                cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
                tables = {row[0] for row in cursor.fetchall()}
                if not {"vault", "master_secrets", "settings"}.issubset(tables):
                    return None

                cursor.execute(
                    "SELECT auth_salt, auth_hash, enc_salt FROM master_secrets WHERE id = 1"
                )
                row = cursor.fetchone()
                if row is None or any(not isinstance(value, bytes) for value in row):
                    return None
                return row
        except (sqlite3.Error, OSError):
            return None

    def restore_from_backup(
        self,
        backup_path: str | Path,
        *,
        expected_credentials: tuple[bytes, bytes, bytes] | None = None,
    ) -> bool:
        """Przywraca spójny obraz bazy za pomocą API SQLite."""
        try:
            source = Path(backup_path).expanduser().resolve(strict=True)
            if self._memory_uri is None and source.samefile(self.db_path):
                return False
            uri = f"{source.as_uri()}?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as src_conn:
                src_conn.execute("BEGIN")
                credentials = src_conn.execute(
                    "SELECT auth_salt, auth_hash, enc_salt FROM master_secrets WHERE id = 1"
                ).fetchone()
                if credentials is None or any(not isinstance(value, bytes) for value in credentials):
                    return False
                if expected_credentials is not None and credentials != expected_credentials:
                    return False
                src_conn.execute(
                    "SELECT id, service, login, encrypted_password FROM vault LIMIT 0"
                )
                settings = src_conn.execute(
                    "SELECT auto_clear_timer, dead_man_switch FROM settings WHERE id = 1"
                ).fetchone()
                if settings is None or src_conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                    return False
                with closing(self._connect()) as dst_conn:
                    src_conn.backup(dst_conn)
            return True
        except (sqlite3.Error, OSError):
            return False
