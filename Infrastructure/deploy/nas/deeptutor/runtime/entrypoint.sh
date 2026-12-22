#!/bin/bash
set -e
export DEEPTUTOR_HOME=/app/DeepTutor
export PYTHONPATH=/app/DeepTutor
export HOME=/tmp
export TZ=Asia/Shanghai
export DEEPTUTOR_API_BASE_URL=http://127.0.0.1:18010
export BACKEND_HOST=0.0.0.0
export BACKEND_PORT="${BACKEND_PORT:-18010}"
export FRONTEND_HOST=0.0.0.0
export FRONTEND_PORT="${FRONTEND_PORT:-3782}"

python - <<'PY' || true
from pathlib import Path
from deeptutor.services.setup import init_user_directories
init_user_directories(Path('/app/DeepTutor'))
PY

exec supervisord -c /etc/supervisor/conf.d/aitutor.conf
