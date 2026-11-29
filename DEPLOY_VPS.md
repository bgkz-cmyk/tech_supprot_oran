# 🚀 Деплой бота на VPS (Ubuntu 24.04)

Пошаговая инструкция: перенести бота с Windows-компьютера на VPS и запустить
его в режиме 24/7 через systemd. Без переписывания кода — бот уже кроссплатформенный.

> Все пути в коде уже кроссплатформенные (`pathlib`), Windows-слэшей нет,
> зависимости только от Python 3.8+ (Ubuntu 24.04 ставит 3.12 — подходит).

---

## ⚡ Способ A — одной командой через install.sh (быстро)

Если репозиторий уже залит на GitHub, всё ставится автоматически:

```bash
sudo bash <(curl -sL https://raw.githubusercontent.com/ТВОЙ_НИК/tg-deepseek-bot/main/install.sh)
```

Скрипт `install.sh` сам:
1. ставит `python3`, `python3-venv`, `git`, `curl`;
2. клонирует твой репозиторий в `/opt/tg-deepseek-bot`;
3. создаёт `venv/` и ставит `pip install -r requirements.txt`;
4. копирует `.env.example` → `.env` и открывает его в `nano` для заполнения;
5. (по желанию) делает тестовый запуск;
6. (по желанию) создаёт systemd-служу `tgbot` для работы 24/7.

После отработки скрипта бот уже работает как служба — `systemctl status tgbot`.

Если что-то пошло не так, или ты хочешь ставить вручную — ниже Способ B.

---

## 🛠️ Способ B — ручная установка по шагам

## 📋 Что у тебя в проекте

```
tg-deepseek-bot/
├── bot.py              ← точка входа (запускаем ЭТОТ файл, не main.py)
├── languages.py        ← список языков + UI-строки (нужен рядом с bot.py)
├── knowledge.md        ← база знаний (редактируешь ты)
├── faq/                ← ЧАВО на 29 языках (faq_ru.md, faq_en.md, ...)
├── requirements.txt    ← Python-зависимости
├── .env.example        ← шаблон конфига (нужно скопировать в .env и заполнить)
├── README.md, НАЧНИ_ОТСЮДА.md
├── debug.bat, start_bot.bat, start_bot.vbs  ← Windows-only, на VPS НЕ НУЖНЫ
```

**Главное:** на сервер грузим `bot.py`, `languages.py`, `knowledge.md`,
`faq/`, `requirements.txt`, `.env.example`. Файлы `.bat`/`.vbs` можно не тащить —
они под Windows.

---

## Шаг 1. Залить файлы на сервер (через Termius SFTP)

1. В Termius создай **New Host** → IP твоего VPS, login `root`, пароль.
2. Открой вкладку **SFTP** (два окна: слева твой ПК, справа сервер).
3. На сервере создай папку: правый клик → **New Folder** → `/root/tg-bot`.
4. Перетащи мышкой в `/root/tg-bot` слева направо эти файлы/папки:
   - `bot.py`
   - `languages.py`
   - `knowledge.md`
   - `faq/` (целиком, со всеми `faq_*.md`)
   - `requirements.txt`
   - `.env.example`
   
   ❌ НЕ перетаскивай: `__pycache__/`, `.bat`, `.vbs`, свой локальный `.env` (если есть).

> ⚠️ Если перетаскиваешь сам ZIP `tg-deepseek-bot.zip` — проще распаковать
> прямо на сервере одной командой (см. Шаг 2, вариант Б).

---

## Шаг 2. Установить окружение (вкладка Terminal в Termius)

Открой вкладку **Terminal** в Termius — ты в командной строке Ubuntu.

```bash
# 1) Обновить систему и поставить Python-инструменты
apt update && apt install -y python3-pip python3-venv

# 2) Перейти в папку с ботом
cd /root/tg-bot

# 3) Создать виртуальное окружение (изолирует зависимости бота от системы)
python3 -m venv venv
source venv/bin/activate
#   Теперь в строке появится (venv) — все pip-пакеты ставятся сюда.

# 4) Установить зависимости бота
pip install -r requirements.txt
```

### Вариант Б — если ты залил ZIP, а не файлы по одному

```bash
cd /root
apt update && apt install -y python3-pip python3-venv unzip
unzip tg-deepseek-bot.zip          # создаст папку tg-deepseek-bot/
mv tg-deepseek-bot tg-bot          # переименовать в короткое имя
cd tg-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Шаг 3. Создать `.env` с секретами

```bash
cp .env.example .env
nano .env
```

Минимум, что нужно заполнить:
- `TELEGRAM_TOKEN=...` — токен от @BotFather
- `DEEPSEEK_API_KEY=...` — ключ с platform.deepseek.com
- `OPERATOR_CHAT_ID=...` — твой chat_id (узнать: напиши боту `/myid`)

Остальные переменные можно оставить по умолчанию — в `.env.example` есть
комментарии по каждой. Сохрани: `Ctrl+O` → `Enter` → `Ctrl+X`.

---

## Шаг 4. Тестовый запуск (проверить, что вообще работает)

```bash
cd /root/tg-bot
source venv/bin/activate
python3 bot.py
```

Бот напишет в лог, что запустился, и будет слушать Telegram. Напиши ему `/start`
со своего телефона — должно прийти меню с кнопками. Если всё ок — `Ctrl+C`
и переходим к 24/7.

---

## Шаг 5. systemd-служба — бот работает 24/7 и сам перезапускается

### 5.1. Создать файл службы

```bash
nano /etc/systemd/system/tgbot.service
```

Вставь **ровно этот текст** (пути уже подставлены под твою папку `/root/tg-bot`):

```ini
[Unit]
Description=Telegram DeepSeek Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/tg-bot
ExecStart=/root/tg-bot/venv/bin/python3 /root/tg-bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Сохрани: `Ctrl+O` → `Enter` → `Ctrl+X`.

> ⚠️ Важно: `ExecStart` указывает на Python **из виртуального окружения**
> (`venv/bin/python3`), а не на системный. Иначе бот не найдёт `python-telegram-bot`.
> `WorkingDirectory` = папка с `bot.py` — там бот ищет `knowledge.md`, `faq/`, `.env`.

### 5.2. Включить автозапуск

```bash
systemctl daemon-reload          # перечитать новые службы
systemctl enable tgbot           # стартовать при загрузке сервера
systemctl start tgbot            # запустить прямо сейчас
```

### 5.3. Проверить, что запустился

```bash
systemctl status tgbot
```

Должно быть `active (running)`. Если `failed` — смотри логи:

```bash
journalctl -u tgbot -n 50 --no-pager
```

---

## Шаг 6. Полезные команды на будущее

```bash
# Посмотреть логи в реальном времени (Ctrl+C — выйти)
journalctl -u tgbot -f

# Перезапустить бота (например, после правки knowledge.md не нужно —
# бот подхватит на след. сообщении; но после правки кода bot.py — нужно)
systemctl restart tgbot

# Остановить / запустить
systemctl stop tgbot
systemctl start tgbot

# Отключить автозапуск при загрузке сервера
systemctl disable tgbot

# Текущий статус
systemctl status tgbot
```

---

## 🔧 Частые проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `ModuleNotFoundError: telegram` | Запустил системным python, а не из venv | `source venv/bin/activate` и `pip install -r requirements.txt` |
| `FileNotFoundError: knowledge.md` | Запуск не из папки бота | Проверь `WorkingDirectory=/root/tg-bot` в службе |
| `Unauthorized` при старте | Неверный `TELEGRAM_TOKEN` в `.env` | Перевыпусти токен у @BotFather |
| `AuthenticationError` от DeepSeek | Неверный `DEEPSEEK_API_KEY` | Проверь на platform.deepseek.com |
| Бот молчит, оператору не приходят | Не заполнен `OPERATOR_CHAT_ID` или оператор не писал боту `/start` | См. `.env.example` секцию про эскалацию |
| Статус `failed`, в логах `Address already in use` | Уже запущен второй экземпляр бота | `systemctl stop tgbot`, проверь `ps aux \| grep bot.py`, убей лишний |

---

## ✅ Чек-лист перед закрытием Termius

- [ ] Файлы на сервере в `/root/tg-bot`
- [ ] `venv` создан, зависимости установлены
- [ ] `.env` заполнен (токен, ключ, OPERATOR_CHAT_ID)
- [ ] Тестовый запуск `python3 bot.py` прошёл успешно
- [ ] `tgbot.service` создан и включён
- [ ] `systemctl status tgbot` → `active (running)`
- [ ] Написал боту `/start` с телефона → меню пришло

После этого Termius можно закрывать — бот работает на сервере самостоятельно.
