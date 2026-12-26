#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# VaultGrid OS — Production 1-Command Self-Hosted Installer
# Použití:
#   curl -fsSL https://raw.githubusercontent.com/quadratto31/muj-python-server/main/install.sh | sudo bash
# Nebo bez interakce:
#   VG_DOMAIN=cloud.mojefirma.cz ENABLE_TURN=1 sudo -E bash install.sh
# ==============================================================================

REPO_URL="${REPO_URL:-https://github.com/quadratto31/muj-python-server.git}"
INSTALL_DIR="${INSTALL_DIR:-/opt/vaultgrid}"

echo "========================================================"
echo "   VaultGrid OS — Self-Hosted Production Installer"
echo "========================================================"

if [ "${EUID}" -ne 0 ]; then
  echo "[CHYBA] Spusť tento instalátor přes sudo (sudo bash install.sh)."
  exit 1
fi

# 1. Závislosti & Docker Engine
apt-get update -y
apt-get install -y --no-install-recommends ca-certificates curl git openssl

if ! command -v docker >/dev/null 2>&1; then
  echo "[1/4] Instaluji Docker Engine..."
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "[1/4] Instaluji Docker Compose plugin..."
  apt-get install -y docker-compose-plugin
fi

# 2. Stažení nebo aktualizace repozitáře
echo "[2/4] Připravuji soubory v ${INSTALL_DIR}..."
if [ -f "./docker-compose.yml" ] && [ -f "./Dockerfile" ]; then
  INSTALL_DIR="$(pwd)"
elif [ -d "${INSTALL_DIR}/.git" ]; then
  git -C "${INSTALL_DIR}" pull --ff-only
else
  git clone "${REPO_URL}" "${INSTALL_DIR}"
fi
cd "${INSTALL_DIR}"

# 3. Generování .env (existující .env se nikdy nepřepisuje)
if [ -f ".env" ]; then
  echo "[3/4] Nalezen existující .env — ponechávám beze změny."
else
  echo "[3/4] Konfigurace instance..."
  INPUT_DOMAIN="${VG_DOMAIN:-}"
  if [ -z "${INPUT_DOMAIN}" ] && [ -t 0 ]; then
    read -r -p "Zadej doménu pro automatické HTTPS (Enter = lokální LAN HTTP :80): " INPUT_DOMAIN
  fi

  if [ -n "${INPUT_DOMAIN}" ]; then
    VG_DOMAIN_VAL="${INPUT_DOMAIN}"
    PUBLIC_URL_VAL="https://${INPUT_DOMAIN}"
  else
    LOCAL_IP="$(hostname -I | awk '{print $1}' || echo '127.0.0.1')"
    VG_DOMAIN_VAL=":80"
    PUBLIC_URL_VAL="http://${LOCAL_IP}"
  fi

  INPUT_TURN="${ENABLE_TURN:-}"
  if [ -z "${INPUT_TURN}" ] && [ -t 0 ]; then
    read -r -p "Zapnout vlastní WebRTC TURN relay pro P2P přes firewally? [y/N]: " INPUT_TURN
  fi

  ADMIN_USER_VAL="${ADMIN_USER:-admin}"
  ADMIN_PASS_VAL="${ADMIN_PASS:-$(openssl rand -base64 14 | tr -dc 'A-Za-z0-9' | head -c 16)}"
  PG_PASS_VAL="$(openssl rand -hex 20)"
  FLEET_TOK_VAL="$(openssl rand -hex 24)"
  TURN_PASS_VAL="$(openssl rand -hex 16)"

  TURN_URL_VAL=""
  if [[ "${INPUT_TURN}" =~ ^([yY]|1|yes|true)$ ]]; then
    TURN_HOST="${INPUT_DOMAIN:-$(hostname -I | awk '{print $1}' || echo '127.0.0.1')}"
    TURN_URL_VAL="turn:${TURN_HOST}:3478?transport=udp,turn:${TURN_HOST}:3478?transport=tcp"
    USE_TURN_PROFILE="1"
  else
    USE_TURN_PROFILE="0"
  fi

  cat > .env <<EOF
NODE_ID=master
INSTANCE_NAME=VaultGrid OS
VG_DOMAIN=${VG_DOMAIN_VAL}
PUBLIC_URL=${PUBLIC_URL_VAL}
ADMIN_USER=${ADMIN_USER_VAL}
ADMIN_PASS=${ADMIN_PASS_VAL}
FLEET_SYNC_TOKEN=${FLEET_TOK_VAL}
POSTGRES_DB=vaultgrid
POSTGRES_USER=vaultgrid
POSTGRES_PASSWORD=${PG_PASS_VAL}
TURN_URL=${TURN_URL_VAL}
TURN_USER=vaultgrid
TURN_PASS=${TURN_PASS_VAL}
SUPABASE_URL=
SUPABASE_KEY=
HF_TOKEN=
HF_REPO_ID=
EOF
  chmod 600 .env
  echo "USE_TURN=${USE_TURN_PROFILE}" > .install_meta
fi

# 4. Sestavení a spuštění stacku
echo "[4/4] Sestavuji a spouštím VaultGrid stack..."
COMPOSE_ARGS=(up -d --build)
if [ -f ".install_meta" ] && grep -q "USE_TURN=1" .install_meta; then
  docker compose --profile turn "${COMPOSE_ARGS[@]}"
elif grep -q "^TURN_URL=turn:" .env; then
  docker compose --profile turn "${COMPOSE_ARGS[@]}"
else
  docker compose "${COMPOSE_ARGS[@]}"
fi

echo ""
echo "========================================================"
echo "  VaultGrid OS je ONLINE!"
echo "========================================================"
echo "  URL:       $(grep '^PUBLIC_URL=' .env | cut -d= -f2-)"
echo "  Uživatel:  $(grep '^ADMIN_USER=' .env | cut -d= -f2-)"
echo "  Heslo:     $(grep '^ADMIN_PASS=' .env | cut -d= -f2-)"
echo "  Konfig:    ${INSTALL_DIR}/.env"
echo ""
echo "  Logy:      cd ${INSTALL_DIR} && docker compose logs -f vaultgrid"
echo "  Upgrade:   cd ${INSTALL_DIR} && git pull && docker compose up -d --build"
echo "========================================================"
