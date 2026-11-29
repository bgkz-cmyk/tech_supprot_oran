#!/usr/bin/env bash
# ============================================================
#  install.sh — автоустановщик Telegram-DeepSeek бота на VPS
#  Тестировалось на Ubuntu 20.04 / 22.04 / 24.04 и Debian 11/12.
#
#  СПОСОБ 1 (с GitHub, одной командой):
#    sudo bash <(curl -sL https://raw.githubusercontent.com/ТЫ/РЕПО/main/install.sh)
#
#  СПОСОБ 2 (локально, если уже скачал репозиторий):
#    cd tg-deepseek-bot && sudo bash install.sh
#
#  Скрипт сам:
#    • ставит системные пакеты (python3, venv, git, curl)
#    • клонирует твой репозиторий в /opt/tg-deepseek-bot
#    • создаёт виртуальное окружение и ставит зависимости
#    • копирует .env.example → .env и помогает заполнить
#    • (по желанию) делает тестовый запуск
#    • (по желанию) создаёт systemd-службу для работы 24/7
# ============================================================

# --- Конфигурация. Можешь поменять один раз перед `git push` ---
REPO_URL=""                          # если пусто — спросит интерактивно
INSTALL_DIR="/opt/tg-deepseek-bot"   # куда ставить бота
SERVICE_NAME="tgbot"                 # имя systemd-службы
PYTHON_BIN="python3"

# --- Не менять ниже, если не понимаешь, что делаешь ---
set -e

# Цвета
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; BLUE='\033[0;34m'; NC='\033[0m'
info() { echo -e "${BLUE}ℹ  $*${NC}"; }
ok()   { echo -e "${GREEN}✓  $*${NC}"; }
warn() { echo -e "${YELLOW}⚠  $*${NC}"; }
err()  { echo -e "${RED}✗  $*${NC}"; }
die()  { err "$*"; exit 1; }

echo -e "${BLUE}╔══════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Установка Telegram-DeepSeek бота на VPS        ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════╝${NC}"

# === 1. Проверка root ===
if [ "$(id -u)" -ne 0 ]; then
  die "Нужен root. Перезапусти с sudo:
       sudo bash <(curl -sL https://raw.githubusercontent.com/ТЫ/РЕПО/main/install.sh)
       или:  sudo bash install.sh"
fi

# === 2. Определение ОС ===
if [ -f /etc/os-release ]; then
  . /etc/os-release
  info "ОС: ${PRETTY_NAME:-неизвестна}"
  case "${ID:-}" in
    ubuntu|debian) ;;
    *) warn "Тестировалось только на Ubuntu/Debian. Продолжаю на свой риск..." ;;
  esac
fi

# === 3. Системные пакеты ===
info "Обновляю список пакетов и ставлю python3, venv, git, curl..."
apt-get update -y
DEBIAN_FRONTEND=noninteractive apt-get install -y python3 python3-pip python3-venv git curl
ok "Системные пакеты готовы."

# === 4. Скачать/обновить репозиторий ===
if [ -f "${INSTALL_DIR}/bot.py" ]; then
  warn "Папка ${INSTALL_DIR} уже существует."
  read -r -p "Обновить код из Git (git pull)? [y/N] " ans
  if [[ "${ans:-}" =~ ^[Yy]$ ]]; then
    cd "${INSTALL_DIR}"
    git pull || warn "git pull не удался — продолжаю с тем, что есть."
  fi
else
  if [ -z "${REPO_URL}" ]; then
    echo
    info "Вставь URL твоего GitHub-репозитория (HTTPS, .git в конце не обязателен)."
    info "Пример: https://github.com/ИМЯ/tg-deepseek-bot"
    read -r -p "URL: " REPO_URL
    [ -n "${REPO_URL}" ] || die "URL репозитория обязателен."
  fi
  info "Клонирую ${REPO_URL} → ${INSTALL_DIR} ..."
  git clone "${REPO_URL}" "${INSTALL_DIR}" || die "git clone не удался. Проверь URL и доступ к интернету."
fi

cd "${INSTALL_DIR}"
[ -f bot.py ] || die "В папке нет bot.py — это точно тот репозиторий?"
[ -f requirements.txt ] || die "В папке нет requirements.txt."
ok "Код бота в ${INSTALL_DIR}"

# === 5. Виртуальное окружение + зависимости ===
if [ ! -d venv ]; then
  info "Создаю виртуальное окружение venv/ ..."
  "${PYTHON_BIN}" -m venv venv || die "Не удалось создать venv. Проверь: apt-get install -y python3-venv"
fi
# shellcheck disable=SC1091
source venv/bin/activate
info "Устанавливаю Python-зависимости из requirements.txt ..."
pip install --upgrade pip
pip install -r requirements.txt
ok "Зависимости установлены."

# === 6. Конфиг .env ===
if [ ! -f .env ]; then
  info "Копирую .env.example → .env"
  cp .env.example .env
  ok ".env создан из шаблона."
fi

# Проверяем, что критичные поля ещё не заполнены
need_edit=0
if grep -q '^TELEGRAM_TOKEN=123456:ABC-DEF' .env 2>/dev/null; then
  warn "TELEGRAM_TOKEN ещё содержит пример — надо заменить на настоящий."
  need_edit=1
fi
if grep -q '^DEEPSEEK_API_KEY=sk-xxx' .env 2>/dev/null; then
  warn "DEEPSEEK_API_KEY ещё содержит пример — надо заменить на настоящий."
  need_edit=1
fi
if grep -q '^OPERATOR_CHAT_ID=$' .env 2>/dev/null; then
  warn "OPERATOR_CHAT_ID пустой — без него эскалация к оператору работать не будет."
  need_edit=1
fi

if [ "${need_edit}" -eq 1 ]; then
  echo
  info "Минимум для запуска: TELEGRAM_TOKEN, DEEPSEEK_API_KEY, OPERATOR_CHAT_ID."
  info "Узнать OPERATOR_CHAT_ID: напиши боту /myid в Telegram (после запуска)."
  read -r -p "Открыть .env в nano прямо сейчас? [Y/n] " ans
  if [[ ! "${ans:-}" =~ ^[Nn]$ ]]; then
    nano .env
  else
    warn "Ок, потом отредактируй .env вручную: nano ${INSTALL_DIR}/.env"
  fi
fi

# === 7. Тестовый запуск ===
echo
read -r -p "Сделать тестовый запуск сейчас (python3 bot.py)? Остановить — Ctrl+C. [y/N] " ans
if [[ "${ans:-}" =~ ^[Yy]$ ]]; then
  info "Тестовый запуск. Если бот стартовал нормально — останови его Ctrl+C и иди дальше."
  "${PYTHON_BIN}" bot.py || warn "Тестовый запуск прерван или упал — смотри вывод выше."
fi

# === 8. systemd-служба (24/7) ===
echo
read -r -p "Создать systemd-служу '${SERVICE_NAME}' для автозапуска 24/7? [Y/n] " ans
if [[ ! "${ans:-}" =~ ^[Nn]$ ]]; then
  SERVICE_PATH="/etc/systemd/system/${SERVICE_NAME}.service"
  info "Создаю ${SERVICE_PATH} ..."
  cat > "${SERVICE_PATH}" <<EOF
[Unit]
Description=Telegram DeepSeek Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${INSTALL_DIR}
ExecStart=${INSTALL_DIR}/venv/bin/python3 ${INSTALL_DIR}/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable "${SERVICE_NAME}"
  systemctl restart "${SERVICE_NAME}"
  ok "Служба создана, включена и запущена."
  echo
  info "Статус службы:"
  systemctl status "${SERVICE_NAME}" --no-pager || true
  echo
  ok "══════════════════════════════════════════════════════"
  ok "  Бот работает 24/7. Termius можно закрывать."
  ok "══════════════════════════════════════════════════════"
  echo
  info "Логи в реальном времени:   journalctl -u ${SERVICE_NAME} -f"
  info "Перезапустить:             systemctl restart ${SERVICE_NAME}"
  info "Остановить:                systemctl stop ${SERVICE_NAME}"
  info "Поменять .env:             nano ${INSTALL_DIR}/.env  &&  systemctl restart ${SERVICE_NAME}"
else
  warn "systemd не настроен."
  info "Ручной запуск:  cd ${INSTALL_DIR} && source venv/bin/activate && python3 bot.py"
fi

echo
ok "Установка завершена."
