"""Telegram-бот на DeepSeek с эскалацией к оператору, live-chat,
многоязычным меню, ЧАВО и загружаемой базой знаний.

Два режима операторской части (автовыбор по типу OPERATOR_CHAT_ID при старте):

1. Одиночный оператор (OPERATOR_CHAT_ID — личный chat_id оператора):
   - оператору в личку приходит уведомление с историей диалога
   - оператор Reply-ает на это уведомление → бот пересылает ответ пользователю от своего имени
   - пользователь пишет боту → бот пересылает оператору (с threading)
   - /close (Reply или единственный активный) — завершить диалог

2. Несколько операторов (OPERATOR_CHAT_ID — id закрытой группы с включёнными Темами/Forum):
   - бот должен быть админом группы с правом управления темами
   - на каждого пользователя автоматически создаётся отдельная тема «Имя · chat_id»
   - оператор пишет в тему конкретного пользователя → бот пересылает ему от своего имени
   - /close в теме закрывает диалог (и саму тему в Telegram)
   - при повторной эскалации того же пользователя тема переоткрывается

Меню бота (для пользователей):
  /start → inline-кнопки: 🧑‍💻 Написать в поддержку | 🌐 Язык | ЧАВО
  ЧАВО → показывает faq/faq_<lang>.md на выбранном языке + кнопка «Назад»
  Язык → 29 кнопок с флагами, выбор сохраняется на пользователя
  Написать в поддержку → начинает диалог с ИИ (далее — эскалация к оператору)

База знаний:
  knowledge.md — загружается в системный промпт DeepSeek при старте.
  faq/faq_<lang>.md — текст ЧАВО на каждом из 29 языков.

Никаких внешних БД — всё в памяти процесса. Перезапуск бота сбрасывает состояние.
Выбранный язык пользователя хранится в user_langs: dict[int, str] в памяти.
"""

import logging
import os
import time
from collections import defaultdict, deque
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest, RetryAfter, TimedOut
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import languages
from languages import LANGUAGES, LANG_BY_CODE, DEFAULT_LANG, ui, lang_button_label, lang_name, lang_flag, is_supported

# --- Конфигурация из .env ---
load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "Ты дружелюбный помощник службы поддержки Орангутанго VPN. "
    "Отвечай кратко и по делу, на языке пользователя.",
)
MAX_HISTORY_TURNS = int(os.getenv("MAX_HISTORY_TURNS", "10"))
EDIT_INTERVAL_SEC = float(os.getenv("EDIT_INTERVAL_SEC", "1.0"))
REQUEST_TIMEOUT_SEC = float(os.getenv("REQUEST_TIMEOUT_SEC", "120"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))

# --- База знаний / ЧАВО ---
BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_FILE = Path(os.getenv("KNOWLEDGE_FILE", str(BASE_DIR / "knowledge.md")))
FAQ_DIR = Path(os.getenv("FAQ_DIR", str(BASE_DIR / "faq")))

# --- Эскалация / live-chat ---
OPERATOR_CHAT_ID = os.getenv("OPERATOR_CHAT_ID")
ESCALATE_AFTER_MESSAGES = int(os.getenv("ESCALATE_AFTER_MESSAGES", "2"))
ESCALATION_USER_TEXT = os.getenv(
    "ESCALATION_USER_TEXT",
    "📞 Ваш вопрос передан оператору поддержки. Ожидайте ответа.\n\n"
    "Чтобы начать новый диалог с ИИ, отправьте /new.",
)
OPERATOR_CLOSED_TEXT = os.getenv(
    "OPERATOR_CLOSED_TEXT",
    "✅ Оператор завершил диалог. Теперь вы снова общаетесь с ИИ — отправьте новое сообщение.",
)
USER_CLOSED_TEXT = os.getenv(
    "USER_CLOSED_TEXT",
    "✅ Пользователь завершил диалог (/new).",
)
# Forum-mode (несколько операторов)
FORUM_NEW_DIALOG_DIVIDER = os.getenv(
    "FORUM_NEW_DIALOG_DIVIDER",
    "🔔 🔔 🔔\nНовое обращение от пользователя",
)

# --- Логирование ---
logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("bot")

# --- OPERATOR_CHAT_ID_INT: парсим один раз при импорте ---
OPERATOR_CHAT_ID_INT: int | None = None
if OPERATOR_CHAT_ID:
    try:
        OPERATOR_CHAT_ID_INT = int(OPERATOR_CHAT_ID)
    except ValueError:
        logger.error("OPERATOR_CHAT_ID должен быть числом, получено: %r", OPERATOR_CHAT_ID)

# Устанавливается в post_init при старте (после get_chat):
OPERATOR_IS_FORUM: bool = False

# --- Хранилище состояния (в памяти процесса) ---
# AI-состояние:
contexts: dict[int, deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY_TURNS * 2))
message_counts: dict[int, int] = defaultdict(int)
escalated_users: set[int] = set()

# Выбранный язык пользователя (chat_id -> lang_code)
user_langs: dict[int, str] = {}

# Reply-режим (одиночный оператор, DM):
operator_thread_msg: dict[int, int] = {}
msg_to_user: dict[int, int] = {}

# Forum-режим (несколько операторов, группа с Темами):
user_to_topic: dict[int, int] = {}
topic_to_user: dict[int, int] = {}

# --- Клиент DeepSeek ---
client = AsyncOpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    timeout=REQUEST_TIMEOUT_SEC,
)

# --- Загрузка базы знаний и ЧАВО (кэш в памяти, при старте) ---
KNOWLEDGE_TEXT: str = ""
FAQ_CACHE: dict[str, str] = {}


def load_knowledge_and_faq() -> None:
    """Загружает knowledge.md и все faq/faq_<lang>.md в память при старте.
    Если файлы отсутствуют — логирует предупреждение, бот продолжает работать
    (без базы знаний AI будет отвечать «вслепую», без ЧАВО — кнопка скажет об отсутствии)."""
    global KNOWLEDGE_TEXT
    try:
        if KNOWLEDGE_FILE.exists():
            KNOWLEDGE_TEXT = KNOWLEDGE_FILE.read_text(encoding="utf-8").strip()
            logger.info("База знаний загружена: %s (%d символов)", KNOWLEDGE_FILE, len(KNOWLEDGE_TEXT))
        else:
            logger.warning("Файл базы знаний не найден: %s", KNOWLEDGE_FILE)
    except Exception:
        logger.exception("Не удалось загрузить базу знаний %s", KNOWLEDGE_FILE)

    if not FAQ_DIR.exists():
        logger.warning("Папка FAQ не найдена: %s", FAQ_DIR)
        return
    for code, _, _, _ in LANGUAGES:
        faq_path = FAQ_DIR / f"faq_{code}.md"
        try:
            if faq_path.exists():
                FAQ_CACHE[code] = faq_path.read_text(encoding="utf-8").strip()
                logger.info("FAQ [%s] загружен: %d символов", code, len(FAQ_CACHE[code]))
            else:
                logger.warning("FAQ [%s] не найден: %s", code, faq_path)
        except Exception:
            logger.exception("Не удалось загрузить FAQ [%s]: %s", code, faq_path)


def get_user_lang(chat_id: int) -> str:
    return user_langs.get(chat_id, DEFAULT_LANG)


def set_user_lang(chat_id: int, code: str) -> None:
    user_langs[chat_id] = code


def get_faq(code: str) -> str | None:
    """Возвращает текст FAQ для языка или None, если файла нет."""
    return FAQ_CACHE.get(code)


# --- Вспомогательные функции ---

def _full_name(user) -> str:
    first = user.first_name or ""
    last = user.last_name or ""
    return " ".join(p for p in (first, last) if p) or "(без имени)"


def build_messages(chat_id: int) -> list[dict]:
    """Собирает полный список сообщений для DeepSeek:
    system (SYSTEM_PROMPT + база знаний + FAQ языка) + история.
    Язык пользователя подсказывается в системном промпте."""
    lang = get_user_lang(chat_id)
    lang_name_full = LANG_BY_CODE.get(lang, ("Russian", "🇷🇺", "ЧАВО"))[0]
    system_parts = [SYSTEM_PROMPT]
    system_parts.append(
        f"\n\n=== ВАЖНО: ЯЗЫК ОТВЕТА ===\n"
        f"Отвечай на языке пользователя: {lang_name_full} (код языка: {lang}). "
        f"Это требование, а не пожелание — даже если вопрос написан на другом языке, "
        f"ответ должен быть на {lang_name_full}, кроме случаев, когда пользователь сам "
        f"явно просит ответить на другом языке."
    )
    if KNOWLEDGE_TEXT:
        system_parts.append(
            f"\n\n=== БАЗА ЗНАНИЙ (опирайся на эти данные в ответах) ===\n{KNOWLEDGE_TEXT}"
        )
    faq = get_faq(lang)
    if faq:
        system_parts.append(
            f"\n\n=== ЧАВО НА ЯЗЫКЕ ПОЛЬЗОВАТЕЛЯ (частые вопросы и ответы) ===\n{faq}"
        )
    messages = [{"role": "system", "content": "".join(system_parts)}]
    messages.extend(contexts[chat_id])
    return messages


def reset_context(chat_id: int) -> None:
    """Сбрасывает AI-состояние пользователя: контекст, счётчик, флаг эскалации.
    Маппинги оператора (треды/темы) НЕ трогает — они управляются отдельно
    (forget_operator_reply_state / сохраняются для переиспользования тем).
    Язык пользователя НЕ сбрасывается."""
    contexts[chat_id].clear()
    message_counts.pop(chat_id, None)
    escalated_users.discard(chat_id)


def forget_operator_reply_state(chat_id: int) -> None:
    """Reply-режим: чистим маппинги треда и msg_to_user для пользователя.
    В Forum-режиме не вызывается (темы переиспользуются)."""
    operator_thread_msg.pop(chat_id, None)
    to_remove = [mid for mid, uid in msg_to_user.items() if uid == chat_id]
    for mid in to_remove:
        msg_to_user.pop(mid, None)


def format_dialog_for_operator(chat_id: int) -> str:
    """Форматирует историю диалога для отправки оператору."""
    if not contexts[chat_id]:
        return "(пусто)"
    lines = []
    for msg in contexts[chat_id]:
        role = msg["role"]
        content = msg["content"]
        if role == "user":
            lines.append(f"👤 Пользователь: {content}")
        elif role == "assistant":
            lines.append(f"🤖 Бот: {content}")
    return "\n\n".join(lines)


# --- Эскалация: уведомление оператора ---

async def notify_operator(bot, user_chat_id: int, user) -> bool:
    """Отправляет оператору уведомление об эскалации с историей диалога.
    В Forum-режиме — в отдельную тему (создаёт или переоткрывает существующую).
    В Reply-режиме — в личку оператора (корень треда)."""
    if OPERATOR_CHAT_ID_INT is None:
        logger.warning("OPERATOR_CHAT_ID не задан — некому эскалейтить. user=%s", user_chat_id)
        return False
    if OPERATOR_IS_FORUM:
        return await _notify_forum(bot, user_chat_id, user)
    return await _notify_dm(bot, user_chat_id, user)


async def _notify_forum(bot, user_chat_id: int, user) -> bool:
    """Forum-режим: создаём или переоткрываем тему пользователя, шлём туда историю."""
    operator_chat_id = OPERATOR_CHAT_ID_INT
    username = f"@{user.username}" if user.username else "(без username)"
    full_name = _full_name(user)
    lang = get_user_lang(user_chat_id)

    reused = user_chat_id in user_to_topic
    topic_id = user_to_topic.get(user_chat_id)

    if reused and topic_id is not None:
        try:
            await bot.reopen_forum_topic(
                chat_id=operator_chat_id, message_thread_id=topic_id
            )
        except Exception as e:
            logger.debug("reopen_forum_topic (ок, если уже открыта): %s", e)
        try:
            await bot.send_message(
                chat_id=operator_chat_id,
                message_thread_id=topic_id,
                text=f"{FORUM_NEW_DIALOG_DIVIDER}\nПользователь: {full_name} (chat_id `{user_chat_id}`, язык: {lang})",
                disable_web_page_preview=True,
            )
        except BadRequest:
            logger.warning("Тема %s недоступна, пересоздаём.", topic_id)
            topic_to_user.pop(topic_id, None)
            user_to_topic.pop(user_chat_id, None)
            reused = False
            topic_id = None
        except Exception:
            logger.exception("Не удалось отправить разделитель в тему")
            return False

    if not reused or topic_id is None:
        topic_name = f"{full_name} · {user_chat_id}"
        if len(topic_name) > 128:
            topic_name = topic_name[:125] + "…"
        try:
            topic = await bot.create_forum_topic(
                chat_id=operator_chat_id, name=topic_name
            )
            topic_id = topic.message_thread_id
            user_to_topic[user_chat_id] = topic_id
            topic_to_user[topic_id] = user_chat_id
        except BadRequest as e:
            logger.error(
                "Не удалось создать тему для пользователя %s: %s. "
                "Бот должен быть АДМИНОМ группы с правом «Управление темами».",
                user_chat_id, e,
            )
            return False
        except Exception:
            logger.exception("Ошибка создания темы форума")
            return False

    header = (
        "🔔 Передача пользователя оператору\n\n"
        f"Пользователь: {full_name}\n"
        f"Username: {username}\n"
        f"chat_id: `{user_chat_id}`\n"
        f"Язык: {lang} ({lang_name(lang)})\n"
    )
    dialog = format_dialog_for_operator(user_chat_id)
    body = f"\n📝 История диалога:\n\n{dialog}"
    footer = (
        "\n\n✍️ Пишите прямо в эту тему — бот пересылает ответы пользователю "
        "от своего имени (вы остаётесь анонимным).\n"
        "/close — завершить диалог (и закрыть тему)."
    )
    full_text = header + body + footer
    chunks = [full_text[i:i + 4000] for i in range(0, len(full_text), 4000)]
    try:
        await bot.send_message(
            chat_id=operator_chat_id, message_thread_id=topic_id,
            text=chunks[0], disable_web_page_preview=True,
        )
        for chunk in chunks[1:]:
            await bot.send_message(
                chat_id=operator_chat_id, message_thread_id=topic_id,
                text=chunk, disable_web_page_preview=True,
            )
    except Exception:
        logger.exception("Не удалось отправить историю в тему форума")
        return False
    return True


async def _notify_dm(bot, user_chat_id: int, user) -> bool:
    """Reply-режим (одиночный оператор): уведомление в личку, корень треда."""
    operator_chat_id = OPERATOR_CHAT_ID_INT
    username = f"@{user.username}" if user.username else "(без username)"
    full_name = _full_name(user)
    lang = get_user_lang(user_chat_id)

    header = (
        "🔔 🔔 🔔\n"
        "Передача пользователя оператору поддержки\n\n"
        f"Пользователь: {full_name}\n"
        f"Username: {username}\n"
        f"chat_id: `{user_chat_id}`\n"
        f"Язык: {lang} ({lang_name(lang)})\n"
    )
    dialog = format_dialog_for_operator(user_chat_id)
    body = f"\n📝 История диалога:\n\n{dialog}"
    footer = (
        "\n\n↩️ Чтобы ответить пользователю — ответьте (Reply) на это сообщение "
        "или на любое пересланное сообщение пользователя ниже.\n"
        "Команда /close — завершить диалог."
    )

    full_text = header + body + footer
    chunks = [full_text[i:i + 4000] for i in range(0, len(full_text), 4000)]
    try:
        first = await bot.send_message(
            chat_id=operator_chat_id,
            text=chunks[0],
            disable_web_page_preview=True,
        )
        for chunk in chunks[1:]:
            await bot.send_message(
                chat_id=operator_chat_id,
                text=chunk,
                disable_web_page_preview=True,
            )
        msg_to_user[first.message_id] = user_chat_id
        operator_thread_msg[user_chat_id] = first.message_id
        return True
    except BadRequest as e:
        logger.error(
            "Не удалось отправить оператору (chat_id=%s): %s. "
            "Оператор должен один раз написать боту /start — Telegram запрещает ботам писать первыми.",
            operator_chat_id, e,
        )
        return False
    except Exception:
        logger.exception("Ошибка при отправке уведомления оператору")
        return False


# --- Пересылка сообщений ---

async def forward_user_to_operator(bot, user_chat_id: int, user_msg) -> None:
    """Пересылает сообщение пользователя оператору.
    Forum-режим: в тему пользователя. Reply-режим: в личку с threading."""
    if OPERATOR_CHAT_ID_INT is None:
        return
    operator_chat_id = OPERATOR_CHAT_ID_INT

    if OPERATOR_IS_FORUM:
        topic_id = user_to_topic.get(user_chat_id)
        if topic_id is None:
            logger.error("Forum-режим: нет темы для user %s (состояние потеряно после рестарта?).", user_chat_id)
            try:
                await bot.send_message(
                    chat_id=user_chat_id,
                    text="⚠️ Не удалось переслать сообщение оператору (потеряно состояние темы). Отправьте /new.",
                )
            except Exception:
                pass
            return
        try:
            sent = await bot.copy_message(
                chat_id=operator_chat_id,
                from_chat_id=user_chat_id,
                message_id=user_msg.message_id,
                message_thread_id=topic_id,
            )
            msg_to_user[sent.message_id] = user_chat_id
        except BadRequest as e:
            logger.error("Не удалось переслать user->topic: %s", e)
            try:
                await bot.send_message(
                    chat_id=user_chat_id,
                    text="⚠️ Не удалось переслать сообщение оператору. Попробуйте ещё раз или /new.",
                )
            except Exception:
                pass
        except Exception:
            logger.exception("Ошибка пересылки user->topic")
        return

    # Reply-режим
    reply_to = operator_thread_msg.get(user_chat_id)
    try:
        sent = await bot.copy_message(
            chat_id=operator_chat_id,
            from_chat_id=user_chat_id,
            message_id=user_msg.message_id,
            reply_to_message_id=reply_to,
        )
        msg_to_user[sent.message_id] = user_chat_id
        operator_thread_msg[user_chat_id] = sent.message_id
    except BadRequest as e:
        logger.error("Не удалось переслать user->operator: %s", e)
        try:
            await bot.send_message(
                chat_id=user_chat_id,
                text="⚠️ Не удалось переслать сообщение оператору. Попробуйте ещё раз или /new.",
            )
        except Exception:
            pass
    except Exception:
        logger.exception("Ошибка пересылки user->operator")


async def forward_operator_to_user(bot, operator_chat_id: int, operator_msg, user_chat_id: int) -> None:
    """Пересылает сообщение оператора пользователю (от имени бота)."""
    try:
        await bot.copy_message(
            chat_id=user_chat_id,
            from_chat_id=operator_chat_id,
            message_id=operator_msg.message_id,
        )
    except BadRequest as e:
        logger.error("Не удалось переслать operator->user: %s", e)
        try:
            await bot.send_message(
                chat_id=operator_chat_id,
                text=f"⚠️ Не удалось переслать пользователю: {e}",
            )
        except Exception:
            pass
    except Exception:
        logger.exception("Ошибка пересылки operator->user")


# --- Клавиатуры ---

def main_menu_kb(lang: str) -> InlineKeyboardMarkup:
    """Главное меню бота: Написать в поддержку | Язык | ЧАВО."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(ui(lang, "btn_support"), callback_data="support")],
        [
            InlineKeyboardButton(ui(lang, "btn_lang"), callback_data="lang_pick"),
            InlineKeyboardButton(ui(lang, "btn_faq"), callback_data="faq"),
        ],
    ])


def back_kb(lang: str) -> InlineKeyboardMarkup:
    """Кнопка «Назад» в главное меню."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(ui(lang, "faq_back"), callback_data="main_menu")],
    ])


def lang_picker_kb(current_lang: str) -> InlineKeyboardMarkup:
    """Клавиатура выбора языка: 29 кнопок с флагами, по 2 в ряд.
    Текущий язык помечен ✅. Снизу — кнопка «Назад»."""
    rows = []
    row = []
    for code, native, flag, _ in LANGUAGES:
        mark = "✅ " if code == current_lang else ""
        label = f"{mark}{flag} {native}"
        row.append(InlineKeyboardButton(label, callback_data=f"setlang:{code}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(ui(current_lang, "faq_back"), callback_data="main_menu")])
    return InlineKeyboardMarkup(rows)


# --- Обработчики команд ---

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /start — приветствие + inline-меню (ЧАВО, Язык, Поддержка)."""
    chat_id = update.effective_chat.id
    lang = get_user_lang(chat_id)
    await update.message.reply_text(
        ui(lang, "start_greeting"),
        reply_markup=main_menu_kb(lang),
        disable_web_page_preview=True,
    )


async def cmd_new(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    was_escalated = chat_id in escalated_users
    if was_escalated and OPERATOR_CHAT_ID_INT is not None:
        try:
            if OPERATOR_IS_FORUM:
                topic_id = user_to_topic.get(chat_id)
                if topic_id is not None:
                    await context.bot.send_message(
                        chat_id=OPERATOR_CHAT_ID_INT,
                        message_thread_id=topic_id,
                        text=f"{USER_CLOSED_TEXT}\nchat_id пользователя: `{chat_id}`",
                    )
                else:
                    await context.bot.send_message(
                        chat_id=OPERATOR_CHAT_ID_INT,
                        text=f"{USER_CLOSED_TEXT}\nchat_id пользователя: `{chat_id}`",
                    )
            else:
                await context.bot.send_message(
                    chat_id=OPERATOR_CHAT_ID_INT,
                    text=f"{USER_CLOSED_TEXT}\nchat_id пользователя: `{chat_id}`",
                )
        except Exception:
            logger.exception("Не удалось уведомить оператора о /new")
    reset_context(chat_id)
    await update.message.reply_text("🧹 Контекст очищен. Начинаем новый диалог.")


async def cmd_myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Показывает chat_id (личный или id группы) — нужно для OPERATOR_CHAT_ID."""
    chat = update.effective_chat
    chat_id = chat.id
    chat_type = chat.type
    if chat_type in ("group", "supergroup"):
        await update.message.reply_text(
            f"🆔 ID этой группы: `{chat_id}`\n"
            f"Тип чата: {chat_type}\n\n"
            "Если это рабочая группа операторов с включёнными Темами (Forum) — "
            "впишите этот ID в `.env` как `OPERATOR_CHAT_ID` (режим нескольких операторов).\n\n"
            "Если вы — единственный оператор и хотите получать диалоги в личку, "
            "впишите вместо этого свой личный chat_id (узнайте его, написав боту /myid в приват)."
        )
    else:
        await update.message.reply_text(
            f"🆔 Ваш chat_id: `{chat_id}`\n\n"
            "Скопируйте это число и впишите в файл `.env` в переменную "
            "`OPERATOR_CHAT_ID`, если вы — единственный оператор поддержки.\n\n"
            "Если операторов несколько — создайте закрытую группу с включёнными Темами (Forum), "
            "добавьте бота админом с правом «Управление темами», и впишите ID группы "
            "(узнать его можно, написав /myid прямо в этой группе)."
        )


async def cmd_close(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда оператора: завершить live-chat с пользователем."""
    chat_id = update.effective_chat.id
    if OPERATOR_CHAT_ID_INT is None or chat_id != OPERATOR_CHAT_ID_INT:
        return
    msg = update.message

    if OPERATOR_IS_FORUM:
        topic_id = msg.message_thread_id
        user_chat_id = topic_to_user.get(topic_id) if topic_id else None
        if user_chat_id is None:
            await msg.reply_text(
                "Отправьте /close в теме (топике) диалога, который хотите завершить."
            )
            return
        try:
            await context.bot.send_message(chat_id=user_chat_id, text=OPERATOR_CLOSED_TEXT)
        except Exception:
            logger.exception("Не удалось уведомить пользователя о /close")
        try:
            await context.bot.send_message(
                chat_id=OPERATOR_CHAT_ID_INT,
                message_thread_id=topic_id,
                text=f"✅ Диалог с chat_id `{user_chat_id}` завершён. Тема закрыта.",
            )
        except Exception:
            pass
        try:
            await context.bot.close_forum_topic(
                chat_id=OPERATOR_CHAT_ID_INT, message_thread_id=topic_id
            )
        except Exception as e:
            logger.debug("close_forum_topic failed (нужны права админа «Управление темами»): %s", e)
        reset_context(user_chat_id)
        return

    # --- Reply-режим ---
    replied = msg.reply_to_message
    user_chat_id = None
    if replied is not None:
        user_chat_id = msg_to_user.get(replied.message_id)
    if user_chat_id is None:
        active = list(escalated_users)
        if len(active) == 0:
            await msg.reply_text("Нет активных диалогов для закрытия.")
            return
        elif len(active) == 1:
            user_chat_id = active[0]
        else:
            await msg.reply_text(
                f"Активных диалогов: {len(active)}.\n"
                "Ответьте (Reply) на сообщение диалога, который хотите закрыть, "
                "и отправьте /close.\n\n"
                "Активные chat_id: " + ", ".join(f"`{uid}`" for uid in active)
            )
            return
    try:
        await context.bot.send_message(chat_id=user_chat_id, text=OPERATOR_CLOSED_TEXT)
    except Exception:
        logger.exception("Не удалось уведомить пользователя о /close")
    reset_context(user_chat_id)
    forget_operator_reply_state(user_chat_id)
    await msg.reply_text(f"✅ Диалог с chat_id `{user_chat_id}` завершён.")


async def cmd_reload(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда оператора: перезагрузить базу знаний и ЧАВО без перезапуска бота.
    Удобно после правки knowledge.md или faq/*.md."""
    chat_id = update.effective_chat.id
    if OPERATOR_CHAT_ID_INT is None or chat_id != OPERATOR_CHAT_ID_INT:
        return
    load_knowledge_and_faq()
    await update.message.reply_text(
        f"✅ База знаний и ЧАВО перезагружены.\n"
        f"База знаний: {len(KNOWLEDGE_TEXT)} символов.\n"
        f"ЧАВО: {len(FAQ_CACHE)} языков."
    )


# --- Обработчики inline-кнопок (callback) ---

async def cb_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка нажатий inline-кнопок: faq, lang_pick, setlang:<code>,
    support, main_menu."""
    query = update.callback_query
    chat_id = query.message.chat.id
    data = query.data or ""
    lang = get_user_lang(chat_id)

    # Только в приватных чатах (кнопки пользовательские)
    if query.message.chat.type != "private":
        await query.answer("Кнопки работают только в приватном чате с ботом.")
        return

    if data == "main_menu":
        await query.answer()
        await query.edit_message_text(
            ui(lang, "start_greeting"),
            reply_markup=main_menu_kb(lang),
            disable_web_page_preview=True,
        )
        return

    if data == "faq":
        await query.answer()
        faq_text = get_faq(lang)
        if not faq_text:
            await query.edit_message_text(
                f"⚠️ ЧАВО на языке «{lang_name(lang)}» пока недоступен.\n"
                "Используйте кнопку «🌐 Язык», чтобы выбрать другой язык, "
                "или «🧑‍💻 Написать в поддержку».",
                reply_markup=back_kb(lang),
            )
            return
        title = ui(lang, "faq_title", label=lang_button_label(lang))
        # Telegram ограничивает одно сообщение 4096 символами
        full = f"{title}\n\n{faq_text}"
        if len(full) <= 4096:
            await query.edit_message_text(
                full, reply_markup=back_kb(lang),
                disable_web_page_preview=True,
            )
        else:
            # Первое сообщение с кнопкой, остальные досылаем без неё
            first = full[:4000]
            await query.edit_message_text(
                first, reply_markup=None, disable_web_page_preview=True,
            )
            rest = full[4000:]
            for i in range(0, len(rest), 4096):
                await context.bot.send_message(
                    chat_id=chat_id, text=rest[i:i + 4096],
                    disable_web_page_preview=True,
                )
            # В конце — кнопка «Назад»
            await context.bot.send_message(
                chat_id=chat_id,
                text="—" * 5,
                reply_markup=back_kb(lang),
            )
        return

    if data == "lang_pick":
        await query.answer()
        await query.edit_message_text(
            ui(lang, "lang_pick_title"),
            reply_markup=lang_picker_kb(lang),
        )
        return

    if data.startswith("setlang:"):
        new_lang = data.split(":", 1)[1]
        if not is_supported(new_lang):
            await query.answer("Неизвестный язык.")
            return
        set_user_lang(chat_id, new_lang)
        await query.answer()
        await query.edit_message_text(
            ui(new_lang, "lang_chosen", flag=lang_flag(new_lang), name=lang_name(new_lang)),
            reply_markup=main_menu_kb(new_lang),
            disable_web_page_preview=True,
        )
        return

    if data == "support":
        await query.answer()
        # Начинаем диалог с ИИ: выходим из эскалации (если была), чистим контекст
        reset_context(chat_id)
        await query.edit_message_text(
            ui(lang, "support_started"),
            reply_markup=back_kb(lang),
            disable_web_page_preview=True,
        )
        return

    await query.answer()


# --- Обработчики сообщений ---

async def handle_user_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Сообщения от пользователей (не оператора).
    Если в live-chat — пересылаем оператору. Иначе — зовём DeepSeek."""
    chat_id = update.effective_chat.id
    user = update.effective_user
    msg = update.message

    # Если пользователь в live-chat — пересылаем оператору, AI не зовём
    if chat_id in escalated_users:
        await forward_user_to_operator(context.bot, chat_id, msg)
        return

    # Не в эскалации — работаем с AI. Поддерживаем только текст
    if not msg.text:
        lang = get_user_lang(chat_id)
        if lang.startswith("ru") or lang in ("uk", "kk"):
            txt = "Сейчас я понимаю только текстовые сообщения. Опишите вопрос текстом."
        else:
            txt = "I currently understand only text messages. Please describe your question in text."
        await msg.reply_text(txt)
        return

    user_text = msg.text
    contexts[chat_id].append({"role": "user", "content": user_text})
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    placeholder = await msg.reply_text("…")
    bot_msg_id = placeholder.message_id
    accumulated = ""
    last_edit_time = 0.0
    last_chat_action_time = 0.0

    try:
        messages = build_messages(chat_id)
        stream = await client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            temperature=TEMPERATURE,
            stream=True,
        )
        async for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta and delta.content:
                accumulated += delta.content
                now = time.time()
                if now - last_chat_action_time >= 4.0:
                    try:
                        await context.bot.send_chat_action(chat_id=chat_id, action="typing")
                    except Exception:
                        pass
                    last_chat_action_time = now
                if now - last_edit_time >= EDIT_INTERVAL_SEC:
                    await _safe_edit(context.bot, chat_id, bot_msg_id, accumulated)
                    last_edit_time = now

        if not accumulated.strip():
            accumulated = "(модель вернула пустой ответ)"
    except AuthenticationError:
        await _safe_edit(
            context.bot, chat_id, bot_msg_id,
            "❌ Неверный API-ключ DeepSeek.\nПроверь DEEPSEEK_API_KEY в файле .env.",
        )
        if contexts[chat_id]:
            contexts[chat_id].pop()
        return
    except RateLimitError:
        await _safe_edit(
            context.bot, chat_id, bot_msg_id,
            "⏳ DeepSeek API превысил лимит запросов. Подожди минуту.",
        )
        if contexts[chat_id]:
            contexts[chat_id].pop()
        return
    except (APIConnectionError, TimedOut) as e:
        await _safe_edit(
            context.bot, chat_id, bot_msg_id,
            f"⚠️ Не удалось связаться с DeepSeek API. Проверь интернет.\n\nОшибка: {e}",
        )
        if contexts[chat_id]:
            contexts[chat_id].pop()
        return
    except APIError as e:
        await _safe_edit(
            context.bot, chat_id, bot_msg_id,
            f"❌ Ошибка DeepSeek API: {e}",
        )
        if contexts[chat_id]:
            contexts[chat_id].pop()
        return
    except Exception as e:
        logger.exception("Непредвиденная ошибка при обработке сообщения")
        await _safe_edit(
            context.bot, chat_id, bot_msg_id,
            f"❌ Непредвиденная ошибка: {e}",
        )
        if contexts[chat_id]:
            contexts[chat_id].pop()
        return

    contexts[chat_id].append({"role": "assistant", "content": accumulated})

    if len(accumulated) > 4096:
        await _safe_edit(context.bot, chat_id, bot_msg_id, accumulated[:4096])
        rest = accumulated[4096:]
        for i in range(0, len(rest), 4096):
            try:
                await context.bot.send_message(chat_id=chat_id, text=rest[i:i + 4096])
            except Exception:
                logger.exception("Не удалось дослать хвост длинного ответа")
    else:
        await _safe_edit(context.bot, chat_id, bot_msg_id, accumulated)

    # Порог эскалации
    message_counts[chat_id] += 1
    logger.info(
        "chat_id=%s: пользовательское сообщение #%d (порог: %d)",
        chat_id, message_counts[chat_id], ESCALATE_AFTER_MESSAGES,
    )

    if message_counts[chat_id] >= ESCALATE_AFTER_MESSAGES:
        escalated_users.add(chat_id)
        ok = await notify_operator(context.bot, chat_id, user)
        if ok:
            await context.bot.send_message(chat_id=chat_id, text=ESCALATION_USER_TEXT)
        else:
            escalated_users.discard(chat_id)
            await context.bot.send_message(
                chat_id=chat_id,
                text=(
                    "⚠️ Не удалось передать оператору (оператор недоступен). "
                    "Продолжаю помогать через ИИ. /new — начать заново."
                ),
            )


async def handle_operator_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Сообщения от оператора (в OPERATOR_CHAT_ID). Пересылаем пользователю."""
    chat_id = update.effective_chat.id
    msg = update.message

    if OPERATOR_IS_FORUM:
        topic_id = msg.message_thread_id
        user_chat_id = topic_to_user.get(topic_id) if topic_id else None
        if user_chat_id is None and msg.reply_to_message is not None:
            user_chat_id = msg_to_user.get(msg.reply_to_message.message_id)
        if user_chat_id is None:
            await msg.reply_text(
                "Эта тема не связана с диалогом пользователя. "
                "Пишите в тему конкретного клиента (создаётся автоматически при эскалации).\n\n"
                "/close — завершить диалог (в теме клиента)."
            )
            return
    else:
        replied = msg.reply_to_message
        user_chat_id = msg_to_user.get(replied.message_id) if replied is not None else None
        if user_chat_id is None:
            await msg.reply_text(
                "Чтобы ответить пользователю, ответьте (Reply) на сообщение с историей диалога "
                "или на любое пересланное сообщение пользователя.\n\n"
                "Команда /close — завершить диалог (можно без Reply, если активен один)."
            )
            return

    if user_chat_id not in escalated_users:
        await msg.reply_text(
            "Этот диалог уже завершён. Ответить нельзя.\n"
            "(Пользователь начнёт новый диалог после /new или нового обращения.)"
        )
        return
    await forward_operator_to_user(context.bot, chat_id, msg, user_chat_id)


async def _safe_edit(bot, chat_id: int, message_id: int, text: str) -> None:
    """Редактирует сообщение, проглатывая 429 и 'message not modified'."""
    try:
        await bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            disable_web_page_preview=True,
        )
    except RetryAfter as e:
        time.sleep(min(e.retry_after, 3))
        try:
            await bot.edit_message_text(
                chat_id=chat_id, message_id=message_id,
                text=text, disable_web_page_preview=True,
            )
        except Exception:
            pass
    except BadRequest as e:
        if "not modified" not in str(e).lower():
            logger.debug("Edit failed: %s", e)
    except Exception as e:
        logger.debug("Edit failed: %s", e)


async def _post_init(application: Application) -> None:
    """Вызывается после инициализации Application, до запуска polling.
    1) Загружаем базу знаний и ЧАВО.
    2) Определяем режим операторского чата: Forum (несколько операторов) или DM (один)."""
    global OPERATOR_IS_FORUM
    # Загружаем базу знаний и ЧАВО при старте
    load_knowledge_and_faq()

    if OPERATOR_CHAT_ID_INT is None:
        return
    try:
        chat = await application.bot.get_chat(OPERATOR_CHAT_ID_INT)
        OPERATOR_IS_FORUM = bool(getattr(chat, "is_forum", False))
        chat_type = getattr(chat, "type", "?")
        is_group = chat_type in ("group", "supergroup") or OPERATOR_CHAT_ID_INT < 0

        if OPERATOR_IS_FORUM:
            logger.info(
                "OPERATOR_CHAT_ID=%s, тип=%s, is_forum=True → режим: FORUM "
                "(несколько операторов, темы). ✅",
                OPERATOR_CHAT_ID_INT, chat_type,
            )
        elif is_group:
            logger.warning(
                "OPERATOR_CHAT_ID=%s — это группа (тип=%s), но в ней НЕ включены Темы (Forum). "
                "is_forum=False → бот переключился в Reply-режим, который в группе работать "
                "не будет. Чтобы включить Forum-режим (несколько операторов):\n"
                "  1) Открой свойства группы в Telegram\n"
                "  2) Включи «Темы» (Topics / Forum)\n"
                "  3) Убедись, что бот — админ с правом «Управление темами»\n"
                "  4) Перезапусти бота (start_bot.bat)\n"
                "Если хочешь Reply-режим (один оператор в личку) — впиши в OPERATOR_CHAT_ID "
                "личный chat_id оператора (узнай его командой /myid в приват с ботом, "
                "это положительное число).",
                OPERATOR_CHAT_ID_INT, chat_type,
            )
        else:
            logger.info(
                "OPERATOR_CHAT_ID=%s, тип=%s, is_forum=False → режим: DM "
                "(один оператор, Reply). ✅",
                OPERATOR_CHAT_ID_INT, chat_type,
            )
    except Exception as e:
        logger.error(
            "Не удалось получить info операторского чата %s: %s. "
            "Проверьте, что бот состоит в этом чате/группе (для группы — добавлен админом). "
            "Режим по умолчанию: DM (один оператор).",
            OPERATOR_CHAT_ID_INT, e,
        )
        OPERATOR_IS_FORUM = False


def main() -> None:
    if not TELEGRAM_TOKEN:
        raise SystemExit(
            "TELEGRAM_TOKEN не задан. Скопируй .env.example в .env и впиши токен бота."
        )
    if not DEEPSEEK_API_KEY:
        raise SystemExit(
            "DEEPSEEK_API_KEY не задан. Получи ключ на "
            "https://platform.deepseek.com и впиши в .env."
        )

    application = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .post_init(_post_init)
        .build()
    )

    # Команды пользователя (только приват)
    application.add_handler(
        CommandHandler("start", cmd_start, filters=filters.ChatType.PRIVATE)
    )
    application.add_handler(
        CommandHandler("new", cmd_new, filters=filters.ChatType.PRIVATE)
    )
    application.add_handler(CommandHandler("myid", cmd_myid))

    # Команды оператора (close, reload — только в операторском чате)
    if OPERATOR_CHAT_ID_INT is not None:
        application.add_handler(
            CommandHandler(
                "close", cmd_close,
                filters=filters.Chat(chat_id=OPERATOR_CHAT_ID_INT),
            )
        )
        application.add_handler(
            CommandHandler(
                "reload", cmd_reload,
                filters=filters.Chat(chat_id=OPERATOR_CHAT_ID_INT),
            )
        )

    # Inline-кнопки (callback_query) — только в приватных чатах
    application.add_handler(
        CallbackQueryHandler(cb_handler, block=True)
    )

    # Сообщения оператора (приоритетнее пользовательских)
    if OPERATOR_CHAT_ID_INT is not None:
        operator_filter = filters.Chat(chat_id=OPERATOR_CHAT_ID_INT) & ~filters.COMMAND
        application.add_handler(MessageHandler(operator_filter, handle_operator_message))
        user_filter = (
            filters.ChatType.PRIVATE
            & ~filters.Chat(chat_id=OPERATOR_CHAT_ID_INT)
            & ~filters.COMMAND
        )
    else:
        user_filter = filters.ChatType.PRIVATE & ~filters.COMMAND
    application.add_handler(MessageHandler(user_filter, handle_user_message))

    logger.info(
        "Запускаю бота. Модель=%s, max_turns=%d, эскалация после %d сообщ., оператор=%s. "
        "База знаний: %s. ЧАВО: %d языков. Языков в меню: %d.",
        DEEPSEEK_MODEL, MAX_HISTORY_TURNS, ESCALATE_AFTER_MESSAGES,
        OPERATOR_CHAT_ID or "(не задан)",
        f"{len(KNOWLEDGE_TEXT)} символов" if KNOWLEDGE_TEXT else "(нет)",
        len(FAQ_CACHE), len(LANGUAGES),
    )
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
