from dataclasses import dataclass
import os
import re
from pathlib import Path

from dotenv import load_dotenv


def _load_env_file(path: Path) -> None:
    """Load .env file, handling both standard and commented (# KEY=val) formats."""
    if not path.exists():
        return
    # First try standard dotenv loading
    if load_dotenv(path):
        return
    # Fallback: parse lines where variables are commented out as "# KEY=value"
    commented_pattern = re.compile(r"^#\s*([A-Z_][A-Z0-9_]*)=(.+)$")
    for line in path.read_text(encoding="utf-8").splitlines():
        match = commented_pattern.match(line.strip())
        if match:
            key, value = match.group(1), match.group(2).strip()
            os.environ.setdefault(key, value)


# Load .env from the project root (two levels up from this file),
# so the server works regardless of the working directory.
_env_path = Path(__file__).parent.parent / ".env"
_load_env_file(_env_path)


@dataclass
class WfirmaConfig:
    access_key: str
    secret_key: str
    app_key: str
    company_id: str | None = None
    base_url: str = "https://api2.wfirma.pl"


def load_config() -> WfirmaConfig:
    return WfirmaConfig(
        access_key=os.environ["WFIRMA_ACCESS_KEY"],
        secret_key=os.environ["WFIRMA_SECRET_KEY"],
        app_key=os.environ["WFIRMA_APP_KEY"],
        company_id=os.environ.get("WFIRMA_COMPANY_ID") or None,
    )
