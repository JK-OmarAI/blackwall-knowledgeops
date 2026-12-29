"""Generate new local credentials once."""

import os
import secrets
from pathlib import Path

with os.fdopen(
    os.open(
        Path(__file__).resolve().parents[1] / ".env", os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600
    ),
    "w",
) as stream:
    for name in ["TEAM_A_KEY", "TEAM_B_KEY"]:
        print(name + "=" + secrets.token_hex(32), file=stream)
print("Created .env. Keep private and restrict file access.")
