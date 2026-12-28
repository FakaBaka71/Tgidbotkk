import os
import ast
import sqlite3
from datetime import datetime

from telethon import TelegramClient, events

# =========================
# CONFIGURATION
# =========================

API_ID = 29942245
API_HASH = os.getenv("API_HASH", "5dc52cafe231f850cc1c77630c258cce")
PREFIX = ","

# =========================
# DATABASE
# =========================

db = sqlite3.connect("topvex.db")
db.row_factory = sqlite3.Row

db.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS prices (
    package TEXT PRIMARY KEY,
    price INTEGER
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    chat_id INTEGER,
    uid TEXT,
    package TEXT,
    status TEXT DEFAULT 'Pending',
    date TEXT
)
""")

DEFAULT_PRICES = {
    "weekly": 165,
    "monthly": 780,
    "25": 25,
    "50": 41,
    "115": 84,
    "240": 160,
    "355": 244,
    "505": 345,
    "610": 410,
    "850": 570,
    "1090": 730,
    "1240": 810,
    "2530": 1675,
    "5060": 3350,
    "7590": 5000,
    "10120": 6500
}

for package, price in DEFAULT_PRICES.items():
    db.execute(
        "INSERT OR IGNORE INTO prices VALUES (?, ?)",
        (package, price)
    )

DEFAULTS = {

    "header": "💎 TᴏᴘUᴘ Lɪsᴛ 👈",

    "payment": """▔▔▔▔▔▔▔▔▔▔▔▔▔
💢 𝙏𝙃𝙀 𝘽𝘼𝙉𝙆 💢

💰: +8801405004503

✅ (বিকাশ পার্সোনাল) ✅ 🫡

° বিকাশ সেন্ড মানি শুধু 📲✅
° রিচার্জ দিবেন না 🤗📵

📸 পেমেন্ট করার পর Screenshot দিন।

▔▔▔▔▔▔▔▔▔▔▔▔▔""",

    "footer": """━━━━━━━━━━━━━━━━━━
⏰ Sᴇʀᴠɪᴄᴇ Tɪᴍᴇ: 9 AM – 9 PM

📞 Eᴍᴇʀɢᴇɴᴄʏ: +8809638115285
💬 WhatsApp: @Noman_Khan10

💎 Pᴏᴡᴇʀᴇᴅ Bʏ TᴏᴘVᴇx""",

    "welcome": """💎 Wᴇʟᴄᴏᴍᴇ Tᴏ TᴏᴘVᴇx

💎 ,rate — Diamond Price
💳 ,pay — Payment Number
🛒 ,order UID Package — Order
📦 ,status — Order Status""",

    "order": """🛒 Oʀᴅᴇʀ Rᴇᴄᴇɪᴠᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

⏳ Sᴛᴀᴛᴜs: Pᴇɴᴅɪɴɢ

পেমেন্ট করে Screenshot দিন।
""",

    "success": """🎉 Oʀᴅᴇʀ Sᴜᴄᴄᴇssғᴜʟ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

আপনার Diamond সফলভাবে পাঠানো হয়েছে।

💙 Tʜᴀɴᴋ Yᴏᴜ Fᴏʀ Cʜᴏᴏsɪɴɢ TᴏᴘVᴇx""",

    "cancel": """❌ Oʀᴅᴇʀ Cᴀɴᴄᴇʟʟᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

বিস্তারিত জানতে Admin-এর সাথে যোগাযোগ করুন।"""
}

for key, value in DEFAULTS.items():
    db.execute(
        "INSERT OR IGNORE INTO settings VALUES (?, ?)",
        (key, value)
    )

db.commit()

# =========================
# FUNCTIONS
# =========================

def get_setting(key):
    row = db.execute(
        "SELECT value FROM settings WHERE key=?",
        (key,)
    ).fetchone()

    return row["value"] if row else ""


def set_setting(key, value):
    db.execute(
        "INSERT OR REPLACE INTO settings VALUES (?, ?)",
        (key, value)
    )
    db.commit()


def get_price(package):
    row = db.execute(
        "SELECT price FROM prices WHERE package=?",
        (package,)
    ).fetchone()

    return row["price"] if row else None


def rate_list():
    rows = db.execute(
        "SELECT * FROM prices ORDER BY price ASC"
    ).fetchall()

    text = get_setting("header") + "\n\n"

    for row in rows:
        package = row["package"]

        if package == "weekly":
            name = "Wᴇᴇᴋʟʏ"
            emoji = "🎫"

        elif package == "monthly":
            name = "Mᴏɴᴛʜʟʏ"
            emoji = "🎫"

        else:
            name = f"{package} Diamond"
            emoji = "💎"

        text += f"{emoji} {name} ➪ {row['price']} TK\n"

    return text + "\n" + get_setting("footer")


def order_message(key, order):
    text = get_setting(key)

    for field in ("id", "uid", "package"):
        text = text.replace(
            "{" + field + "}",
            str(order[field])
        )

    return text


# =========================
# TELEGRAM CLIENT
# =========================

client = TelegramClient(
    "topvex_session",
    API_ID,
    API_HASH
)

OWNER_ID = None


@client.on(events.NewMessage)
async def handler(event):

    if not event.is_private:
        return

    text = event.raw_text.strip()

    if not text.startswith(PREFIX):
        return

    command = text[1:].strip()
    args = command.split()

    if not args:
        return

    cmd = args[0].lower()
    is_owner = event.sender_id == OWNER_ID

    # =========================
    # ADMIN COMMANDS
    # =========================

    if is_owner:

        if cmd == "panel":
            await event.reply("""👑 TᴏᴘVᴇx Aᴅᴍɪɴ Pᴀɴᴇʟ

⚙️ ,settings
💳 ,pay
💎 ,price Package Amount
➕ ,addprice Package Amount
🗑 ,delprice Package

📦 ,orders
📊 ,stats
✅ ,success ID
❌ ,cancel ID

✏️ ,set Key Message
""")
            return

        if cmd == "settings":
            message = "⚙️ Eᴅɪᴛᴀʙʟᴇ Sᴇᴛᴛɪɴɢs\n\n"

            for key in DEFAULTS:
                message += f"➪ {key}\n"

            await event.reply(message)
            return

        if cmd == "set":
            parts = command.split(None, 2)

            if len(parts) < 3:
                await event.reply(
                    "❌ Example: ,set header 💎 TᴏᴘUᴘ Lɪsᴛ 👈"
                )
                return

            key = parts[1].lower()

            if key not in DEFAULTS:
                await event.reply("❌ Invalid setting.")
                return

            set_setting(key, parts[2])

            await event.reply(
                f"✅ {key} updated."
            )
            return

        if cmd in ("price", "addprice"):

            if len(args) != 3:
                await event.reply(
                    f"❌ Example: ,{cmd} 610 420"
                )
                return

            package = args[1].lower()

            try:
                price = int(args[2])
                if price <= 0:
                    raise ValueError
            except ValueError:
                await event.reply("❌ Invalid price.")
                return

            if cmd == "price" and get_price(package) is None:
                await event.reply("❌ Package not found.")
                return

            db.execute(
                "INSERT OR REPLACE INTO prices VALUES (?, ?)",
                (package, price)
            )
            db.commit()

            await event.reply(
                f"✅ {package} ➪ {price} TK"
            )
            return

        if cmd == "delprice":

            if len(args) != 2:
                await event.reply(
                    "❌ Example: ,delprice 610"
                )
                return

            db.execute(
                "DELETE FROM prices WHERE package=?",
                (args[1].lower(),)
            )
            db.commit()

            await event.reply("🗑 Package deleted.")
            return

        if cmd in ("success", "cancel"):

            if len(args) != 2 or not args[1].isdigit():
                await event.reply(
                    f"❌ Example: ,{cmd} 1"
                )
                return

            order_id = int(args[1])

            order = db.execute(
                "SELECT * FROM orders WHERE id=?",
                (order_id,)
            ).fetchone()

            if not order:
                await event.reply("❌ Order not found.")
                return

            if order["status"] != "Pending":
                await event.reply("⚠️ Already processed.")
                return

            status = (
                "Success" if cmd == "success"
                else "Cancelled"
            )

            try:
                await client.send_message(
                    order["chat_id"],
                    order_message(cmd, order)
                )
            except Exception:
                await event.reply(
                    "❌ User-কে মেসেজ পাঠানো যায়নি।"
                )
                return

            db.execute(
                "UPDATE orders SET status=? WHERE id=?",
                (status, order_id)
            )
            db.commit()

            await event.reply(
                f"✅ Order #{order_id}: {status}"
            )
            return

        if cmd == "orders":

            rows = db.execute(
                "SELECT * FROM orders "
                "WHERE status='Pending' "
                "ORDER BY id DESC LIMIT 30"
            ).fetchall()

            if not rows:
                await event.reply("📦 No pending orders.")
                return

            message = "📦 Pᴇɴᴅɪɴɢ Oʀᴅᴇʀs\n\n"

            for row in rows:
                message += (
                    f"🆔 #{row['id']}\n"
                    f"🎮 UID: {row['uid']}\n"
                    f"💎 {row['package']}\n\n"
                )

            await event.reply(message)
            return

        if cmd == "stats":

            total = db.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0]

            success = db.execute(
                "SELECT COUNT(*) FROM orders "
                "WHERE status='Success'"
            ).fetchone()[0]

            pending = db.execute(
                "SELECT COUNT(*) FROM orders "
                "WHERE status='Pending'"
            ).fetchone()[0]

            cancelled = db.execute(
                "SELECT COUNT(*) FROM orders "
                "WHERE status='Cancelled'"
            ).fetchone()[0]

            await event.reply(f"""📊 TᴏᴘVᴇx Sᴛᴀᴛɪsᴛɪᴄs

📦 Total: {total}
✅ Success: {success}
⏳ Pending: {pending}
❌ Cancelled: {cancelled}""")
            return

    # =========================
    # USER COMMANDS
    # =========================

    if cmd in ("start", "help"):

        await event.reply(
            get_setting("welcome")
        )

    elif cmd == "rate":

        await event.reply(rate_list())

    elif cmd == "pay":

        await event.reply(
            get_setting("payment")
        )

    elif cmd == "order":

        if len(args) != 3:
            await event.reply(
                "❌ Example:\n"
                ",order 123456789 610"
            )
            return

        uid = args[1]
        package = args[2].lower()

        if not uid.isdigit():
            await event.reply("❌ Invalid UID.")
            return

        price = get_price(package)

        if price is None:
            await event.reply(
                "❌ Package not available."
            )
            return

        cursor = db.execute(
            "INSERT INTO orders "
            "(user_id, chat_id, uid, package, date) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                event.sender_id,
                event.chat_id,
                uid,
                package,
                datetime.now().isoformat()
            )
        )

        db.commit()

        order_id = cursor.lastrowid

        order = db.execute(
            "SELECT * FROM orders WHERE id=?",
            (order_id,)
        ).fetchone()

        await event.reply(
            order_message("order", order)
        )

        await client.send_message(
            "me",
            f"""🔔 Nᴇᴡ Oʀᴅᴇʀ

🆔 Order: #{order_id}
🎮 UID: {uid}
💎 Package: {package}
💰 Price: {price} TK

📸 Screenshot দেখে পেমেন্ট যাচাই করুন।

,success {order_id}
,cancel {order_id}"""
        )

    elif cmd == "status":

        rows = db.execute(
            "SELECT * FROM orders "
            "WHERE user_id=? "
            "ORDER BY id DESC LIMIT 5",
            (event.sender_id,)
        ).fetchall()

        if not rows:
            await event.reply("📦 No orders found.")
            return

        message = "📦 Yᴏᴜʀ Oʀᴅᴇʀs\n\n"

        for row in rows:
            message += (
                f"🆔 #{row['id']}\n"
                f"🎮 UID: {row['uid']}\n"
                f"💎 {row['package']}\n"
                f"📌 {row['status']}\n\n"
            )

        await event.reply(message)


# =========================
# START SYSTEM
# =========================

async def main():

    global OWNER_ID

    if not API_HASH:
        print("❌ Set API_HASH environment variable.")
        return

    await client.start()

    me = await client.get_me()
    OWNER_ID = me.id

    print("━━━━━━━━━━━━━━━━━━━━")
    print(" TOPVEX SYSTEM ONLINE")
    print(f" Account: {me.first_name}")
    print(f" ID: {me.id}")
    print("━━━━━━━━━━━━━━━━━━━━")

    await client.run_until_disconnected()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
