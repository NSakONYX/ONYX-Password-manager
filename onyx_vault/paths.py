import os
import sys
from pathlib import Path

APP_DIR_NAME = Path("onyx") / "vault"


def get_data_dir() -> Path:
    """Zwraca katalog danych aplikacji (bez tworzenia go na dysku przy imporcie)."""
    override = os.environ.get("ONYX_VAULT_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()

    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        base = (
            Path(xdg)
            if xdg and Path(xdg).is_absolute()
            else Path.home() / ".local" / "share"
        )

    return base / APP_DIR_NAME


def ensure_private_dir(path: Path) -> Path:
    """Tworzy katalog i na systemach uniksowych ogranicza dostęp tylko do właściciela (0700)."""
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32":
        os.chmod(path, 0o700)
    return path


def get_db_path() -> Path:
    return get_data_dir() / "vault.db"


def get_backups_dir() -> Path:
    return get_data_dir() / "backups"


def get_exports_dir() -> Path:
    return get_data_dir() / "exports"
