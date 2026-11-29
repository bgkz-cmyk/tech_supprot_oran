"""Реестр поддерживаемых языков и UI-строки бота.

Каждый язык: (code, native_name, flag, button_label)
- code — ISO-код файла faq/faq_<code>.md
- native_name — название языка на самом себе (для кнопки)
- flag — эмодзи-флаг
- button_label — подпись кнопки ЧАВО на этом языке
  (для русского «ЧАВО», для остальных «FAQ» или локальный аналог «частых вопросов»)

UI-строки для каждого языка лежат в UI_STRINGS[code] — небольшой набор
сообщений, которые бот показывает в меню/кнопках. Так пользователю всё
на его языке, кроме самого чата с ИИ (там ИИ отвечает на выбранном языке).
"""

# (code, native_name, flag, faq_button_label)
# Порядок = порядок в кнопках выбора языка.
LANGUAGES = [
    ("ru", "Русский", "🇷🇺", "ЧАВО"),
    ("uk", "Українська", "🇺🇦", "ЧАВО"),
    ("kk", "Қазақша", "🇰🇿", "FAQ"),
    ("en", "English", "🇬🇧", "FAQ"),
    ("fr", "Français", "🇫🇷", "FAQ"),
    ("de", "Deutsch", "🇩🇪", "FAQ"),
    ("es", "Español", "🇪🇸", "FAQ"),
    ("it", "Italiano", "🇮🇹", "FAQ"),
    ("pt", "Português", "🇵🇹", "FAQ"),
    ("pl", "Polski", "🇵🇱", "FAQ"),
    ("nl", "Nederlands", "🇳🇱", "FAQ"),
    ("fy", "Frysk", "🇳🇱", "FAQ"),
    ("lb", "Lëtzebuergesch", "🇱🇺", "FAQ"),
    ("cy", "Cymraeg", "🏴󠁧󠁢󠁷󠁬󠁳󠁿", "FAQ"),
    ("gd", "Gàidhlig", "🏴󠁧󠁢󠁳󠁣󠁴󠁿", "FAQ"),
    ("ga", "Gaeilge", "🇮🇪", "FAQ"),
    ("ar", "العربية", "🇸🇦", "الأسئلة الشائعة"),
    ("fa", "فارسی", "🇮🇷", "سؤالات متداول"),
    ("ur", "اردو", "🇵🇰", "اکثر پوچھے جانے والے سوالات"),
    ("hi", "हिन्दी", "🇮🇳", "सामान्य प्रश्न"),
    ("ta", "தமிழ்", "🇮🇳", "அடிக்கடி கேட்கப்படும் கேள்விகள்"),
    ("zh", "中文 (普通话)", "🇨🇳", "常见问题"),
    ("vi", "Tiếng Việt", "🇻🇳", "Câu hỏi thường gặp"),
    ("id", "Bahasa Indonesia", "🇮🇩", "FAQ"),
    ("ms", "Bahasa Melayu", "🇲🇾", "FAQ"),
    ("tl", "Tagalog", "🇵🇭", "FAQ"),
    ("sw", "Kiswahili", "🇰🇪", "Maswali Yanayoulizwa Mara kwa Mara"),
    ("na", "Dorerin Naoero", "🇳🇷", "FAQ"),
    ("bal", "بلوچی", "🇮🇷", "FAQ"),
]

DEFAULT_LANG = "ru"
LANG_BY_CODE = {code: (native, flag, lbl) for code, native, flag, lbl in LANGUAGES}

# --- UI-строки (минимальный набор: стартовое меню, выбор языка, FAQ-обёртка) ---
UI_STRINGS: dict[str, dict[str, str]] = {
    "ru": {
        "start_greeting": (
            "👋 Здравствуйте! Я бот поддержки **Орангутанго VPN**.\n\n"
            "Выберите действие ниже 👇"
        ),
        "btn_faq": "❓ ЧАВО",
        "btn_lang": "🌐 Язык",
        "btn_support": "🧑‍💻 Написать в поддержку",
        "lang_pick_title": "🌐 Выберите язык интерфейса:",
        "lang_chosen": "✅ Язык установлен: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Назад",
        "support_started": (
            "🧑‍💻 Начат диалог с поддержкой. Опишите ваш вопрос — "
            "я отвечу, а при необходимости передам живому оператору."
        ),
    },
    "uk": {
        "start_greeting": (
            "👋 Вітаємо! Бот підтримки **Орангутанго VPN**.\n\n"
            "Оберіть дію нижче 👇"
        ),
        "btn_faq": "❓ ЧАВО",
        "btn_lang": "🌐 Мова",
        "btn_support": "🧑‍💻 Написати в підтримку",
        "lang_pick_title": "🌐 Оберіть мову інтерфейсу:",
        "lang_chosen": "✅ Мову встановлено: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Назад",
        "support_started": (
            "🧑‍💻 Розпочато діалог із підтримкою. Опишіть ваше запитання — "
            "я відповім, а за потреби передам живому оператору."
        ),
    },
    "kk": {
        "start_greeting": (
            "👋 Сәлеметсіз бе! Бұл **Орангутанго VPN** қолдау боты.\n\n"
            "Төмендегі әрекетті таңдаңыз 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Тіл",
        "btn_support": "🧑‍💻 Қолдауға жазу",
        "lang_pick_title": "🌐 Интерфейс тілін таңдаңыз:",
        "lang_chosen": "✅ Тіл орнатылды: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Артқа",
        "support_started": (
            "🧑‍💻 Қолдаумен сөйлесу басталды. Сұрағыңызды сипаттаңыз — "
            "жауап беремін, қажет болса тірі операторға беремін."
        ),
    },
    "en": {
        "start_greeting": (
            "👋 Hello! This is the **Orangutango VPN** support bot.\n\n"
            "Choose an action below 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Language",
        "btn_support": "🧑‍💻 Contact support",
        "lang_pick_title": "🌐 Choose your interface language:",
        "lang_chosen": "✅ Language set: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Back",
        "support_started": (
            "🧑‍💻 Support chat started. Describe your question — "
            "I'll reply, and pass you to a live agent if needed."
        ),
    },
    "fr": {
        "start_greeting": (
            "👋 Bonjour ! Ceci est le bot de support **Orangutango VPN**.\n\n"
            "Choisissez une action ci-dessous 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Langue",
        "btn_support": "🧑‍💻 Contacter le support",
        "lang_pick_title": "🌐 Choisissez la langue de l'interface :",
        "lang_chosen": "✅ Langue définie : {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Retour",
        "support_started": (
            "🧑‍💻 Conversation avec le support démarrée. Décrivez votre "
            "question — je réponds, et vous passe à un agent si besoin."
        ),
    },
    "de": {
        "start_greeting": (
            "👋 Hallo! Dies ist der **Orangutango VPN** Support-Bot.\n\n"
            "Wählen Sie unten eine Aktion 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Sprache",
        "btn_support": "🧑‍💻 Support kontaktieren",
        "lang_pick_title": "🌐 Wählen Sie die Interface-Sprache:",
        "lang_chosen": "✅ Sprache gesetzt: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Zurück",
        "support_started": (
            "🧑‍💻 Support-Chat gestartet. Beschreiben Sie Ihr Anliegen — "
            "ich antworte und verbinde Sie bei Bedarf mit einem Mitarbeiter."
        ),
    },
    "es": {
        "start_greeting": (
            "👋 ¡Hola! Este es el bot de soporte de **Orangutango VPN**.\n\n"
            "Elige una acción abajo 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Idioma",
        "btn_support": "🧑‍💻 Contactar soporte",
        "lang_pick_title": "🌐 Elige el idioma de la interfaz:",
        "lang_chosen": "✅ Idioma establecido: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Atrás",
        "support_started": (
            "🧑‍💻 Chat de soporte iniciado. Describe tu pregunta — "
            "respondo y te paso a un agente si hace falta."
        ),
    },
    "it": {
        "start_greeting": (
            "👋 Ciao! Questo è il bot di supporto **Orangutango VPN**.\n\n"
            "Scegli un'azione qui sotto 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Lingua",
        "btn_support": "🧑‍💻 Contatta il supporto",
        "lang_pick_title": "🌐 Scegli la lingua dell'interfaccia:",
        "lang_chosen": "✅ Lingua impostata: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Indietro",
        "support_started": (
            "🧑‍💻 Chat di supporto avviata. Descrivi la tua domanda — "
            "rispondo e ti passo a un operatore se necessario."
        ),
    },
    "pt": {
        "start_greeting": (
            "👋 Olá! Este é o bot de suporte **Orangutango VPN**.\n\n"
            "Escolha uma ação abaixo 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Idioma",
        "btn_support": "🧑‍💻 Contactar suporte",
        "lang_pick_title": "🌐 Escolha o idioma da interface:",
        "lang_chosen": "✅ Idioma definido: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Voltar",
        "support_started": (
            "🧑‍💻 Chat de suporte iniciado. Descreva sua questão — "
            "respondo e passo a um agente se necessário."
        ),
    },
    "pl": {
        "start_greeting": (
            "👋 Cześć! To bot wsparcia **Orangutango VPN**.\n\n"
            "Wybierz działanie poniżej 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Język",
        "btn_support": "🧑‍💻 Kontakt z pomocą",
        "lang_pick_title": "🌐 Wybierz język interfejsu:",
        "lang_chosen": "✅ Ustawiono język: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Wstecz",
        "support_started": (
            "🧑‍💻 Rozpoczęto czat z pomocą. Opisz swoje pytanie — "
            "odpowiem i w razie potrzeby przełączę do żywego operatora."
        ),
    },
    "nl": {
        "start_greeting": (
            "👋 Hallo! Dit is de **Orangutango VPN** support-bot.\n\n"
            "Kies hieronder een actie 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Taal",
        "btn_support": "🧑‍💻 Contact met support",
        "lang_pick_title": "🌐 Kies de interfacetaal:",
        "lang_chosen": "✅ Taal ingesteld: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Terug",
        "support_started": (
            "🧑‍💻 Support-chat gestart. Beschrijf je vraag — "
            "ik antwoord en zet je zo nodig door naar een medewerker."
        ),
    },
    "fy": {
        "start_greeting": (
            "👋 Hallo! Dit is de **Orangutango VPN** stipe-bot.\n\n"
            "Kies hjirûnder in aksje 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Taal",
        "btn_support": "🧑‍💻 Kontakt mei stipe",
        "lang_pick_title": "🌐 Kies de ynterfacetaal:",
        "lang_chosen": "✅ Taal ynsteld: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Werom",
        "support_started": (
            "🧑‍💻 Stipe-chat begon. Beskriuw jo fraach — "
            "ik antwurdzje en set jo by need oer nei in meiwurker."
        ),
    },
    "lb": {
        "start_greeting": (
            "👋 Hallo! Dëst ass de **Orangutango VPN** Support-Bot.\n\n"
            "Wielt ënnen eng Aktioun 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Sprooch",
        "btn_support": "🧑‍💻 Support kontaktéieren",
        "lang_pick_title": "🌐 Wielt d'Interface-Sprooch:",
        "lang_chosen": "✅ Sprooch gesatzt: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Zréck",
        "support_started": (
            "🧑‍💻 Support-Chat ugefaang. Beschreiwt Är Fro — "
            "ech äntweren an verbanne bei Bedarf mat engem Mataarbechter."
        ),
    },
    "cy": {
        "start_greeting": (
            "👋 Helo! Dyma bot cymorth **Orangutango VPN**.\n\n"
            "Dewiswch weithred isod 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Iaith",
        "btn_support": "🧑‍💻 Cysylltu â chefnogaeth",
        "lang_pick_title": "🌐 Dewiswch iaith yr rhyngwyneb:",
        "lang_chosen": "✅ Iaith wedi'i gosod: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Nôl",
        "support_started": (
            "🧑‍💻 Sgwrs cefnogaeth wedi dechrau. Disgrifiwch eich cwestiwn — "
            "byddaf yn ateb ac yn eich trosglwyddo i weithiwr byw os oedd angen."
        ),
    },
    "gd": {
        "start_greeting": (
            "👋 Halò! Seo bot taic **Orangutango VPN**.\n\n"
            "Tagh gnìomh gu h-ìosal 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Cànan",
        "btn_support": "🧑‍💻 Conaltradh le taic",
        "lang_pick_title": "🌐 Tagh cànan an eadar-aghaidh:",
        "lang_chosen": "✅ Cànan air a shuidheachadh: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Air ais",
        "support_started": (
            "🧑‍💻 Sgrìobhainn taic air tòiseachadh. Mìnich do cheist — "
            "freagraidh mi 's mur eil feum, cuiridh mi thu gu neach-obrach beò."
        ),
    },
    "ga": {
        "start_greeting": (
            "👋 Dia duit! Is é seo bot tacaíochta **Orangutango VPN**.\n\n"
            "Roghnaigh gníomh thíos 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Teanga",
        "btn_support": "🧑‍💻 Déan teagmháil le tacaíocht",
        "lang_pick_title": "🌐 Roghnaigh teanga an chomhéadain:",
        "lang_chosen": "✅ Teanga socraithe: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Ar ais",
        "support_started": (
            "🧑‍💻 Comhrá tacaíochta tosaithe. Cur síos ar do cheist — "
            "freagróidh mé agus tabharfaidh mé duit go gníomhaire beo más gá."
        ),
    },
    "ar": {
        "start_greeting": (
            "👋 مرحباً! هذا بوت دعم **Orangutango VPN**.\n\n"
            "اختر إجراءً بالأسفل 👇"
        ),
        "btn_faq": "❓ الأسئلة الشائعة",
        "btn_lang": "🌐 اللغة",
        "btn_support": "🧑‍💻 تواصل مع الدعم",
        "lang_pick_title": "🌐 اختر لغة الواجهة:",
        "lang_chosen": "✅ تم ضبط اللغة: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ رجوع",
        "support_started": (
            "🧑‍💻 بدأت محادثة الدعم. اشرح سؤالك — "
            "سأجيب، وسأحولك إلى موظف مباشر عند الحاجة."
        ),
    },
    "fa": {
        "start_greeting": (
            "👋 سلام! این ربات پشتیبانی **Orangutango VPN** است.\n\n"
            "یک اقدام را انتخاب کنید 👇"
        ),
        "btn_faq": "❓ سؤالات متداول",
        "btn_lang": "🌐 زبان",
        "btn_support": "🧑‍💻 تماس با پشتیبانی",
        "lang_pick_title": "🌐 زبان رابط را انتخاب کنید:",
        "lang_chosen": "✅ زبان تنظیم شد: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ بازگشت",
        "support_started": (
            "🧑‍💻 گفتگوی پشتیبانی آغاز شد. سؤال خود را توضیح دهید — "
            "پاسخ می‌دهم و در صورت نیاز به کارمند زنده منتقل می‌شوم."
        ),
    },
    "ur": {
        "start_greeting": (
            "👋 السلام علیکم! یہ **Orangutango VPN** سپورٹ بوٹ ہے۔\n\n"
            "نیچے ایک عمل منتخب کریں 👇"
        ),
        "btn_faq": "❓ اکثر پوچھے جانے والے سوالات",
        "btn_lang": "🌐 زبان",
        "btn_support": "🧑‍💻 سپورٹ سے رابطہ",
        "lang_pick_title": "🌐 انٹرفیس کی زبان منتخب کریں:",
        "lang_chosen": "✅ زبان مقرر: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ واپس",
        "support_started": (
            "🧑‍💻 سپورٹ چیٹ شروع ہوگئی۔ اپنا سوال بیان کریں — "
            "میں جواب دوں گا اور ضرورت پڑنے پر زندہ آپریٹر سے جوڑ دوں گا۔"
        ),
    },
    "hi": {
        "start_greeting": (
            "👋 नमस्ते! यह **Orangutango VPN** सहायता बॉट है।\n\n"
            "नीचे एक क्रिया चुनें 👇"
        ),
        "btn_faq": "❓ सामान्य प्रश्न",
        "btn_lang": "🌐 भाषा",
        "btn_support": "🧑‍💻 सहायता से संपर्क करें",
        "lang_pick_title": "🌐 इंटरफ़ेस भाषा चुनें:",
        "lang_chosen": "✅ भाषा सेट की गई: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ वापस",
        "support_started": (
            "🧑‍💻 सहायता चैट शुरू हुई। अपना प्रश्न बताएँ — "
            "मैं उत्तर दूँगा और आवश्यक होने पर लाइव एजेंट से जोड़ दूँगा।"
        ),
    },
    "ta": {
        "start_greeting": (
            "👋 வணக்கம்! இது **Orangutango VPN** ஆதரவு பாட்.\n\n"
            "கீழே ஒரு செயலைத் தேர்ந்தெடுக்கவும் 👇"
        ),
        "btn_faq": "❓ அடிக்கடி கேட்கப்படும் கேள்விகள்",
        "btn_lang": "🌐 மொழி",
        "btn_support": "🧑‍💻 ஆதரவைத் தொடர்பு கொள்ள",
        "lang_pick_title": "🌐 இடைமுக மொழியைத் தேர்ந்தெடுக்கவும்:",
        "lang_chosen": "✅ மொழி அமைக்கப்பட்டது: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ பின்",
        "support_started": (
            "🧑‍💻 ஆதரவு அரட்டை தொடங்கப்பட்டது. உங்கள் கேள்வியை விவரிக்கவும் — "
            "நான் பதிலளிப்பேன், தேவையெனில் நேரடி முகவருக்கு அனுப்புவேன்."
        ),
    },
    "zh": {
        "start_greeting": (
            "👋 您好！这是 **Orangutango VPN** 客服机器人。\n\n"
            "请在下方选择操作 👇"
        ),
        "btn_faq": "❓ 常见问题",
        "btn_lang": "🌐 语言",
        "btn_support": "🧑‍💻 联系客服",
        "lang_pick_title": "🌐 选择界面语言：",
        "lang_chosen": "✅ 已设置语言：{flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ 返回",
        "support_started": (
            "🧑‍💻 已开始客服对话。请描述您的问题 — "
            "我会回答，必要时转接人工客服。"
        ),
    },
    "vi": {
        "start_greeting": (
            "👋 Xin chào! Đây là bot hỗ trợ **Orangutango VPN**.\n\n"
            "Chọn hành động bên dưới 👇"
        ),
        "btn_faq": "❓ Câu hỏi thường gặp",
        "btn_lang": "🌐 Ngôn ngữ",
        "btn_support": "🧑‍💻 Liên hệ hỗ trợ",
        "lang_pick_title": "🌐 Chọn ngôn ngữ giao diện:",
        "lang_chosen": "✅ Đã đặt ngôn ngữ: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Quay lại",
        "support_started": (
            "🧑‍💻 Đã bắt đầu trò chuyện hỗ trợ. Mô tả câu hỏi của bạn — "
            "tôi sẽ trả lời và chuyển cho nhân viên trực khi cần."
        ),
    },
    "id": {
        "start_greeting": (
            "👋 Halo! Ini bot dukungan **Orangutango VPN**.\n\n"
            "Pilih tindakan di bawah 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Bahasa",
        "btn_support": "🧑‍💻 Hubungi dukungan",
        "lang_pick_title": "🌐 Pilih bahasa antarmuka:",
        "lang_chosen": "✅ Bahasa diatur: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Kembali",
        "support_started": (
            "🧑‍💻 Obrolan dukungan dimulai. Jelaskan pertanyaan Anda — "
            "saya menjawab dan meneruskan ke agen langsung jika perlu."
        ),
    },
    "ms": {
        "start_greeting": (
            "👋 Helo! Ini bot sokongan **Orangutango VPN**.\n\n"
            "Pilih tindakan di bawah 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Bahasa",
        "btn_support": "🧑‍💻 Hubungi sokongan",
        "lang_pick_title": "🌐 Pilih bahasa antara muka:",
        "lang_chosen": "✅ Bahasa ditetapkan: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Kembali",
        "support_started": (
            "🧑‍💻 Sembang sokongan bermula. Huraikan soalan anda — "
            "saya jawab dan alihkan ke ejen langsung jika perlu."
        ),
    },
    "tl": {
        "start_greeting": (
            "👋 Hello! Ito ang bot ng suporta ng **Orangutango VPN**.\n\n"
            "Pumili ng aksyon sa ibaba 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Wika",
        "btn_support": "🧑‍💻 Makipag-ugnayan sa suporta",
        "lang_pick_title": "🌐 Piliin ang wika ng interface:",
        "lang_chosen": "✅ Nakatakdang wika: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Bumalik",
        "support_started": (
            "🧑‍💻 Nagsimula ang chat ng suporta. Ilarawan ang tanong mo — "
            "tutugon ako at ililipat sa live na ahente kung kinakailangan."
        ),
    },
    "sw": {
        "start_greeting": (
            "👋 Habari! Hii ni bot ya msaada ya **Orangutango VPN**.\n\n"
            "Chagua kitendo chini 👇"
        ),
        "btn_faq": "❓ Maswali Yanayoulizwa Mara kwa Mara",
        "btn_lang": "🌐 Lugha",
        "btn_support": "🧑‍💻 Wasiliana na msaada",
        "lang_pick_title": "🌐 Chagua lugha ya kiolesura:",
        "lang_chosen": "✅ Lugha imewekwa: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Rudi",
        "support_started": (
            "🧑‍💻 Mazungumzo ya msaada yameanza. Eleza swali lako — "
            "nitajibu na kukupitisha kwa wakala hai ikiwa inahitajika."
        ),
    },
    "na": {
        "start_greeting": (
            "👋 Mauri! E bot en supportir eo **Orangutango VPN**.\n\n"
            "Ekari akziñ iridañ 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 Eka Dorerin",
        "btn_support": "🧑‍💻 Pen surportir",
        "lang_pick_title": "🌐 Ekari eka dorerin eo interface:",
        "lang_chosen": "✅ Eka dorerin edowad: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ Ikiñ",
        "support_started": (
            "🧑‍💻 Chat bukaweow. Ewe detañ am wiç — "
            "ngkoe ae buka, ngkaoñetañ ippa e Live Agent imin eññ."
        ),
    },
    "bal": {
        "start_greeting": (
            "👋 Salam! اے **Orangutango VPN** ساپرت بات اِنت۔\n\n"
            "جهتءَ اکسیونءَ ٹواری کن 👇"
        ),
        "btn_faq": "❓ FAQ",
        "btn_lang": "🌐 زبان",
        "btn_support": "🧑‍💻 ساپرتءَ کینگ کن",
        "lang_pick_title": "🌐 انٹرفیسءِ زبانءَ ٹواری کن:",
        "lang_chosen": "✅ زبان گِشت: {flag} {name}",
        "faq_title": "❓ {label}",
        "faq_back": "⬅️ واپس",
        "support_started": (
            "🧑‍💻 ساپرت چت شُت کنت. سوالءَ پدا کن — "
            "جواب دِم، و ضرورتءَ تا زنده اپریٹرءَ کنت۔"
        ),
    },
}


def ui(code: str, key: str, **kwargs) -> str:
    """Возвращает UI-строку для языка. Если языка нет — fallback на ru → en.
    Если строка содержит плейсхолдеры {flag}/{name}, а kwargs пуст — подставляет
    дефолты, чтобы не упасть с KeyError."""
    for c in (code, DEFAULT_LANG, "en"):
        if c in UI_STRINGS and key in UI_STRINGS[c]:
            tpl = UI_STRINGS[c][key]
            # Подставляем дефолты для известных плейсхолдеров, если не переданы
            defaults = {
                "flag": LANG_BY_CODE.get(c, ("", "🌐", ""))[1],
                "name": LANG_BY_CODE.get(c, (c, "", ""))[0],
                "label": LANG_BY_CODE.get(c, ("", "", "FAQ"))[2],
            }
            merged = {**defaults, **kwargs}
            try:
                return tpl.format(**merged)
            except (KeyError, IndexError):
                return tpl
    return key


def lang_button_label(code: str) -> str:
    """Подпись кнопки ЧАВО на языке code."""
    info = LANG_BY_CODE.get(code)
    return info[2] if info else "FAQ"


def lang_name(code: str) -> str:
    info = LANG_BY_CODE.get(code)
    return info[0] if info else code


def lang_flag(code: str) -> str:
    info = LANG_BY_CODE.get(code)
    return info[1] if info else "🌐"


def is_supported(code: str) -> bool:
    return code in LANG_BY_CODE
