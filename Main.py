import os
import asyncio
import logging
import sqlite3
from datetime import datetime

from telethon import TelegramClient, events
from telethon.sessions import StringSession

# ━━━━━━━━━━━━━━━━━━━━━
# CONFIGURATION
# ━━━━━━━━━━━━━━━━━━━━━

API_ID = 29942245
API_HASH = os.getenv("API_HASH", "5dc52cafe231f850cc1c77630c258cce")
SESSION = os.getenv("SESSION", "1BVtsOI8Bu3Yls4M5ZXW29z1jx-eOv9AluZ7gO6vIIiF_zgHLzjind0WAlo1_Nf7zUxH0AaW7LphwTBx_2GyLzhklXgeB8ctYxIsa7GU1jymSaRQBueym7I0C9kRBZt2qKShs4ZDwtZn7011qR8aLxH_4r77ctPj2EME0dgEnWku5LKs87vcbKKlIEx95BauICDfub_jaZawBVyq4Qef9wgWPQBAh_G1rfgUHuvldwSO00QttnokLy1QOJtpbVF5_wJUJYw25I1HqSNMYNxCz3LNXtT9ECqSFFyWLUvg6kxYejEJFLwEknf08saj-M6dEhp2HdWHewZnHHPoNZFY3hwNzyCvlINQ=")
PREFIX = "n"

# ━━━━━━━━━━━━━━━━━━━━━
# LOGGING
# ━━━━━━━━━━━━━━━━━━━━━

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

log = logging.getLogger("TOPVEX")

# ━━━━━━━━━━━━━━━━━━━━━
# DATABASE
# ━━━━━━━━━━━━━━━━━━━━━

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

# ━━━━━━━━━━━━━━━━━━━━━
# PRICE LIST
# ━━━━━━━━━━━━━━━━━━━━━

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

# ━━━━━━━━━━━━━━━━━━━━━
# EDITABLE MESSAGES
# ━━━━━━━━━━━━━━━━━━━━━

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

📌 Available Commands

💎 nrate — Diamond Price
💳 npay — Payment Number
🛒 norder UID Package — Order
📦 nstatus — Order Status""",

    "order": """🛒 Oʀᴅᴇʀ Rᴇᴄᴇɪᴠᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

⏳ Sᴛᴀᴛᴜs: Pᴇɴᴅɪɴɢ

📸 পেমেন্ট করে Screenshot দিন।""",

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

# ━━━━━━━━━━━━━━━━━━━━━
# FUNCTIONS
# ━━━━━━━━━━━━━━━━━━━━━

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

    message = get_setting("header") + "\n\n"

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

        message += (
            f"{emoji} {name} ➪ {row['price']} TK\n"
        )

    return message + "\n" + get_setting("footer")


def order_message(key, order):
    message = get_setting(key)

    for field in ("id", "uid", "package"):
        message = message.replace(
            "{" + field + "}",
            str(order[field])
        )

    return message


# ━━━━━━━━━━━━━━━━━━━━━
# TELEGRAM CLIENT
# ━━━━━━━━━━━━━━━━━━━━━

client = TelegramClient(
    StringSession(SESSION) if SESSION else "topvex_session",
    API_ID,
    API_HASH
)

OWNER_ID = None

VALID_COMMANDS = {
    "start", "help", "rate", "pay",
    "order", "status", "panel", "settings",
    "set", "price", "addprice", "delprice",
    "success", "cancel", "orders", "stats"
}

# ━━━━━━━━━━━━━━━━━━━━━
# COMMAND HANDLER
# ━━━━━━━━━━━━━━━━━━━━━

@client.on(events.NewMessage)
async def handler(event):

    if not event.is_private or not event.sender_id:
        return

    text = event.raw_text.strip()

    if not text.lower().startswith(PREFIX):
        return

    command = text[len(PREFIX):].strip()
    args = command.split()

    if not args:
        return

    cmd = args[0].lower()

    if cmd not in VALID_COMMANDS:
        return

    # নিজের পাঠানো command শুধু Saved Messages-এ গ্রহণ করবে।
    if event.out and event.chat_id != OWNER_ID:
        return

    is_owner = event.sender_id == OWNER_ID

    log.info("Command: %s", cmd)

    try:

        # ━━━━━━━━━━━━━━━━━━━━━
        # ADMIN PANEL
        # ━━━━━━━━━━━━━━━━━━━━━

        if is_owner:

            if cmd == "panel":

                await event.reply("""╭━━━━━━━━━━━━━━━━━━
   👑 TᴏᴘVᴇx Aᴅᴍɪɴ Pᴀɴᴇʟ
╰━━━━━━━━━━━━━━━━━━

⚙️ nsettings — Settings
💎 nprice 610 420 — Change Price
➕ naddprice 120 90 — Add Package
🗑 ndelprice 120 — Delete Package

📦 norders — Pending Orders
📊 nstats — Statistics
✅ nsuccess 1 — Complete
❌ ncancel 1 — Cancel

✏️ nset Key Message

💎 Pᴏᴡᴇʀᴇᴅ Bʏ TᴏᴘVᴇx""")
                return

            if cmd == "settings":

                message = "⚙️ Eᴅɪᴛᴀʙʟᴇ Sᴇᴛᴛɪɴɢs\n\n"

                for key in DEFAULTS:
                    message += f"➪ {key}\n"

                message += (
                    "\nExample:\n"
                    "nset header 💎 TᴏᴘUᴘ Lɪsᴛ 👈"
                )

                await event.reply(message)
                return

            if cmd == "set":

                parts = command.split(None, 2)

                if len(parts) < 3:
                    await event.reply(
                        "❌ Example:\n"
                        "nset header 💎 TᴏᴘUᴘ Lɪsᴛ 👈"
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
                        f"❌ Example: n{cmd} 610 420"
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
                    await event.reply(
                        "❌ Package not found."
                    )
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
                        "❌ Example: ndelprice 610"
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
                        f"❌ Example: n{cmd} 1"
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
                    "Success"
                    if cmd == "success"
                    else "Cancelled"
                )

                try:
                    await client.send_message(
                        order["chat_id"],
                        order_message(cmd, order)
                    )

                except Exception as error:
                    log.exception("Delivery error: %s", error)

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
                    await event.reply(
                        "📦 No pending orders."
                    )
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

        # ━━━━━━━━━━━━━━━━━━━━━
        # USER COMMANDS
        # ━━━━━━━━━━━━━━━━━━━━━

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
                    "norder 123456789 610"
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

nsuccess {order_id}
ncancel {order_id}"""
            )

        elif cmd == "status":

            rows = db.execute(
                "SELECT * FROM orders "
                "WHERE user_id=? "
                "ORDER BY id DESC LIMIT 5",
                (event.sender_id,)
            ).fetchall()

            if not rows:

                await event.reply(
                    "📦 No orders found."
                )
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

    except Exception as error:

        log.exception("Command error: %s", error)


# ━━━━━━━━━━━━━━━━━━━━━
# START SYSTEM
# ━━━━━━━━━━━━━━━━━━━━━

async def main():

    global OWNER_ID

    if not API_HASH:
        log.error("API_HASH missing!")
        return

    try:

        if SESSION:

            await client.connect()

            if not await client.is_user_authorized():
                log.error("Invalid or expired SESSION.")
                return

        else:

            await client.start()

        me = await client.get_me()

        OWNER_ID = me.id

        log.info("━━━━━━━━━━━━━━━━━━━━")
        log.info("TOPVEX SYSTEM ONLINE")
        log.info("Account: %s", me.first_name)
        log.info("ID: %s", me.id)
        log.info("Prefix: n")
        log.info("━━━━━━━━━━━━━━━━━━━━")

        await client.run_until_disconnected()

    except Exception as error:

        log.exception("Startup error: %s", error)

    finally:

        await client.disconnect()


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        log.info("System stopped.")
