import os
import psycopg2
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN")
DATABASE_URL = os.environ.get("DATABASE_URL", "")
WEB_APP_URL = "https://dtm-tayyorgarlik.vercel.app"

FANLAR = {
    "matematika": "📐 Matematika",
    "fizika": "⚡ Fizika",
    "kimyo": "🧪 Kimyo",
    "biologiya": "🌿 Biologiya",
    "ingliz": "🇬🇧 Ingliz tili",
    "rus": "🇷🇺 Rus tili",
    "tarix": "📜 Tarix",
    "ona_tili": "📖 Ona tili"
}

def get_db():
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    return None

def init_db():
    conn = get_db()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            ball INTEGER DEFAULT 0,
            testlar INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

def get_or_create_user(user_id, username, full_name):
    conn = get_db()
    if not conn:
        return None
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
    user = cur.fetchone()
    if not user:
        cur.execute(
            "INSERT INTO users (user_id, username, full_name, ball, testlar) VALUES (%s, %s, %s, 0, 0)",
            (user_id, username, full_name)
        )
        conn.commit()
    cur.close()
    conn.close()

def add_ball(user_id, ball):
    conn = get_db()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET ball = ball + %s, testlar = testlar + 1 WHERE user_id = %s",
        (ball, user_id)
    )
    conn.commit()
    cur.close()
    conn.close()

def get_reyting():
    conn = get_db()
    if not conn:
        return []
    cur = conn.cursor()
    cur.execute("SELECT full_name, ball, testlar FROM users ORDER BY ball DESC LIMIT 10")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def get_user_ball(user_id):
    conn = get_db()
    if not conn:
        return 0, 0
    cur = conn.cursor()
    cur.execute("SELECT ball, testlar FROM users WHERE user_id = %s", (user_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row if row else (0, 0)

def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Test ishlash", callback_data="test")],
        [InlineKeyboardButton("📚 Darslar", callback_data="darslar")],
        [InlineKeyboardButton("📊 Reyting", callback_data="reyting")],
        [InlineKeyboardButton("📅 Dars rejasi", callback_data="reja")],
        [InlineKeyboardButton("👤 Mening statistikam", callback_data="statistika")],
        [InlineKeyboardButton("🌐 Ilovani ochish", web_app=WebAppInfo(url=WEB_APP_URL))]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_or_create_user(user.id, user.username or "", user.full_name or "")
    await update.message.reply_text(
        f"👋 Salom, {user.first_name}!\n\n"
        "🎯 DTM Tayyorgarlik botiga xush kelibsiz!\n\n"
        "Bu bot orqali:\n"
        "• 📝 DTM testlarini ishlang\n"
        "• 📚 Barcha fanlardan dars oling\n"
        "• 📊 Real reytingda o'z o'rningizni biling\n"
        "• 📅 Kunlik dars rejasini kuzating\n\n"
        "⬇️ Quyidagi bo'limlardan birini tanlang:",
        reply_markup=main_menu_keyboard()
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = update.effective_user

    if data == "menu":
        await query.edit_message_text(
            "🏠 Bosh menyu\n\nQuyidagi bo'limlardan birini tanlang:",
            reply_markup=main_menu_keyboard()
        )

    elif data == "test":
        keyboard = []
        for key, value in FANLAR.items():
            keyboard.append([InlineKeyboardButton(value, callback_data=f"test_{key}")])
        keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data="menu")])
        await query.edit_message_text(
            "📝 Test ishlash\n\nQaysi fandan test ishlaysiz?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "darslar":
        keyboard = []
        for key, value in FANLAR.items():
            keyboard.append([InlineKeyboardButton(value, callback_data=f"dars_{key}")])
        keyboard.append([InlineKeyboardButton("🔙 Orqaga", callback_data="menu")])
        await query.edit_message_text(
            "📚 Darslar\n\nQaysi fandan dars olasiz?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "reyting":
        rows = get_reyting()
        medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
        text = "📊 Top 10 Reyting\n\n"
        if rows:
            for i, (name, ball, testlar) in enumerate(rows):
                text += f"{medals[i]} {name} — {ball} ball ({testlar} test)\n"
        else:
            text += "Hali hech kim test ishlamagan!\n"
        
        user_ball, user_testlar = get_user_ball(user.id)
        text += f"\n👤 Sizning ballingiz: {user_ball} ({user_testlar} test)"
        
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu")]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    elif data == "reja":
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu")]]
        await query.edit_message_text(
            "📅 Haftalik dars rejasi\n\n"
            "Dushanba — 📐 Matematika\n"
            "Seshanba — ⚡ Fizika\n"
            "Chorshanba — 🧪 Kimyo\n"
            "Payshanba — 🌿 Biologiya\n"
            "Juma — 🇬🇧 Ingliz tili\n"
            "Shanba — 📜 Tarix\n"
            "Yakshanba — 📖 Ona tili\n\n"
            "💡 Har kuni kamida 2 soat o'qing!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "statistika":
        ball, testlar = get_user_ball(user.id)
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="menu")]]
        await query.edit_message_text(
            f"👤 Sizning statistikangiz\n\n"
            f"👤 Ism: {user.full_name}\n"
            f"📝 Ishlangan testlar: {testlar}\n"
            f"⭐ Umumiy ball: {ball}\n\n"
            f"💪 Davom eting!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("test_"):
        fan = data.replace("test_", "")
        fan_nomi = FANLAR.get(fan, "Fan")
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="test")]]
        await query.edit_message_text(
            f"{fan_nomi} — Test\n\n"
            f"🔜 Bu bo'lim tez orada ishga tushadi!\n"
            f"Hozircha ilovamizdan foydalaning 👇\n\n"
            f"🌐 {WEB_APP_URL}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("dars_"):
        fan = data.replace("dars_", "")
        fan_nomi = FANLAR.get(fan, "Fan")
        keyboard = [[InlineKeyboardButton("🔙 Orqaga", callback_data="darslar")]]
        await query.edit_message_text(
            f"{fan_nomi} — Darslar\n\n"
            f"🔜 Bu bo'lim tez orada ishga tushadi!\n"
            f"Hozircha ilovamizdan foydalaning 👇\n\n"
            f"🌐 {WEB_APP_URL}",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 Yordam:\n\n"
        "/start - Bosh menyu\n"
        "/help - Yordam\n\n"
        f"🌐 Ilova: {WEB_APP_URL}"
    )

def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("DTM Tayyorgarlik boti ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()
