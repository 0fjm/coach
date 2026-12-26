import os
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
HOME_POINTER = PROJECT_ROOT / ".trainer-home"


def is_icloud_path(path: Path) -> bool:
    parts = path.absolute().parts
    return any(
        pair == ("Mobile Documents", "com~apple~CloudDocs")
        for pair in zip(parts, parts[1:])
    )


def local_state_dir(path: Path) -> Path:
    key = sha256(os.fsencode(path.resolve())).hexdigest()
    return Path.home() / "Library" / "Caches" / "coach" / key


@dataclass(frozen=True)
class Paths:
    root: Path
    db: Path
    plans: Path
    secrets: Path
    token_file: Path
    lock: Path

    @property
    def routes(self) -> Path:
        return self.db.parent / "routes"


@dataclass(frozen=True)
class Settings:
    request_interval_s: float = 1.0
    overlap_days: int = 7
    gap_threshold_days: int = 14
    sql_default_rows: int = 200
    sql_max_rows: int = 500
    sql_timeout_s: float = 5.0
    rate_limit_backoff_s: tuple[float, ...] = (60.0, 120.0, 240.0)
    backfill_default_days: int = 365
    plan_max_bytes: int = 262144


def load_paths(root: Path | None = None) -> Paths:
    if root is None:
        env = os.environ.get("TRAINER_HOME")
        if env:
            root = Path(env).expanduser()
        elif HOME_POINTER.exists():
            root = Path(HOME_POINTER.read_text(encoding="utf-8").strip())
        else:
            root = PROJECT_ROOT
    root = root.resolve()
    db = root / "data" / "trainer.db"
    cloud = is_icloud_path(root)
    secrets = root / ("credentials" if cloud else ".secrets")
    return Paths(
        root=root,
        db=db,
        plans=root / "plans",
        secrets=secrets,
        token_file=secrets / "garmin.token",
        lock=(local_state_dir(db) if cloud else db.parent) / "sync.lock",
    )


def load_settings() -> Settings:
    interval = os.environ.get("TRAINER_REQUEST_INTERVAL")
    if interval is not None:
        return Settings(request_interval_s=float(interval))
    return Settings()
