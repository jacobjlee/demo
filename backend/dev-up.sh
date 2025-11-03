set -euo pipefail

APP_DIR="$HOME/ELEC5620-AIoutfit/backend"
DB_CNAME="elec5620-db"
DB_HOST_PORT="5433"
DB_NAME="aioutfit"
DB_USER="postgres"
DB_PASS="postgres"
open -ga Docker
until docker info >/dev/null 2>&1; do
  sleep 1
done
if ! docker ps -a --format '{{.Names}}' | grep -q "^${DB_CNAME}$"; then
  docker run -d --name "${DB_CNAME}" \
    -e POSTGRES_USER="${DB_USER}" \
    -e POSTGRES_PASSWORD="${DB_PASS}" \
    -e POSTGRES_DB="${DB_NAME}" \
    -p "${DB_HOST_PORT}:5432" \
    -v elec5620-data:/var/lib/postgresql/data \
    --restart unless-stopped \
    postgres:16
else
  docker update --restart unless-stopped "${DB_CNAME}" >/dev/null
  docker start "${DB_CNAME}" >/dev/null
fi

mkdir -p "${APP_DIR}"
if [ ! -f "${APP_DIR}/.env" ]; then
  cat > "${APP_DIR}/.env" <<ENV
DB_HOST=127.0.0.1
DB_PORT=${DB_HOST_PORT}
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASS=${DB_PASS}
ENV
fi

cd "${APP_DIR}"
command -v pdm >/dev/null 2>&1 || python3 -m pip install -U pdm
pdm config venv.in_project true >/dev/null
[ -x ".venv/bin/python" ] || pdm install -G :all
exec pdm run flask --app wsgi:app run --debug --host 127.0.0.1 --port 8000
