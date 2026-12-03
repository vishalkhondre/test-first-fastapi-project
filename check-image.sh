#!/bin/sh
set -eu
: "${1:?Pass the release image name and tag}"

docker run --rm -i --network none "$1" python - <<'PY'
import os
import shutil
from pathlib import Path

assert Path("app/main.py").is_file()
assert os.getuid() == 10001
assert Path("alembic.ini").is_file()
assert Path("migrations/versions").is_dir()
assert shutil.which("alembic")
assert shutil.which("uvicorn")
for tool in ("pytest", "ruff", "uv", "uvx"):
    if shutil.which(tool):
        raise SystemExit(f"Unexpected release tool: {tool}")
print("Release image checks passed")
PY
