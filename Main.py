import os
import asyncio
import logging
import sqlite3
from datetime import datetime

from telethon import TelegramClient, events
from telethon.sessions import StringSession


# ━━━━━━━━━━━━━━━━━━━━━
# TOPVEX CONFIG
# ━━━━━━━━━━━━━━━━━━━━━

API_ID = 29942245
API_HASH = os.getenv("API_HASH", "5dc52cafe231f850cc1c77630c258cce").strip()
SESSION = os.getenv("SESSION", "1BVtsOI8Bu3Yls4M5ZXW29z1jx-eOv9AluZ7gO6vIIiF_zgHLzjind0WAlo1_Nf7zUxH0AaW7LphwTBx_2GyLzhklXgeB8ctYxIsa7GU1jymSaRQBueym7I0C9kRBZt2qKShs4ZDwtZn7011qR8aLxH_4r77ctPj2EME0dgEnWku5LKs87vcbKKlIEx95BauICDfub_jaZawBVyq4Qef9wgWPQBAh_G1rfgUHuvldwSO00QttnokLy1QOJtpbVF5_wJUJYw25I1HqSNMYNxCz3LNXtT9ECqSFFyWLUvg6kxYejEJFLwEknf08saj-M6dEhp2HdWHewZnHHPoNZFY3hwNzyCvlINQ=").strip()

PREFIX = "n"

logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)s"
)

log = logging.getLogger("TOPVEX")

if not API_HASH or not SESSION:
    raise SystemExit(
        "Set API_HASH and SESSION in Environment Variables."
    )


# ━━━━━━━━━━━━━━━━━━━━━
# DATABASE
# ━━━━━━━━━━━━━━━━━━━━━

db = sqlite3.connect("topvex.db")
db.row_factory = sqlite3.Row

db.executescript("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS prices (
    package TEXT PRIMARY KEY,
    price INTEGER
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    chat_id INTEGER,
    uid TEXT,
    package TEXT,
    status TEXT DEFAULT 'Pending',
    date TEXT
);
""")


# ━━━━━━━━━━━━━━━━━━━━━
# DEFAULT PRICES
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


# ━━━━━━━━━━━━━━━━━━━━━
# DEFAULT MESSAGES
# ━━━━━━━━━━━━━━━━━━━━━

DEFAULT_SETTINGS = {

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

💎 nrate — Diamond Price
💳 npay — Payment Number
🛒 norder UID Package — Order
📦 nstatus — Order Status""",

    "order": """🛒 Oʀᴅᴇʀ Rᴇᴄᴇɪᴠᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

⏳ Sᴛᴀᴛᴜs: Pᴇɴᴅɪɴɢ

পেমেন্ট করে Screenshot দিন।""",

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


for package, amount in DEFAULT_PRICES.items():
    db.execute(
        "INSERT OR IGNORE INTO prices VALUES (?, ?)",
        (package, amount)
    )

for key, value in DEFAULT_SETTINGS.items():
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


def get_price(package):
    row = db.execute(
        "SELECT price FROM prices WHERE package=?",
        (package,)
    ).fetchone()

    return row["price"] if row else None


def rate_list():
    rows = db.execute("""
        SELECT * FROM prices
        ORDER BY
            CASE
                WHEN package='weekly' THEN 0
                WHEN package='monthly' THEN 1
                ELSE 2
            END,
            price
    """).fetchall()

    lines = [get_setting("header"), ""]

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

        lines.append(
            f"{emoji} {name} ➪ {row['price']} TK"
        )

    return (
        "\n".join(lines)
        + "\n\n"
        + get_setting("footer")
    )


def order_message(key, order):
    text = get_setting(key)

    for field in ("id", "uid", "package"):
        text = text.replace(
            "{" + field + "}",
            str(order[field])
        )

    return text


async def reply(event, text):
    await event.reply(
        text,
        parse_mode=None
    )


# ━━━━━━━━━━━━━━━━━━━━━
# TELEGRAM CLIENT
# ━━━━━━━━━━━━━━━━━━━━━

client = TelegramClient(
    StringSession(SESSION),
    API_ID,
    API_HASH
)

OWNER_ID = None


@client.on(events.NewMessage)
async def handler(event):

    if not event.is_private:
        return

    saved = event.chat_id == OWNER_ID

    # নিজের অন্য চ্যাটে পাঠানো মেসেজ
    # এবং বটের রিপ্লাই Ignore করবে।
    if event.out and not saved:
        return

    if event.sender_id == OWNER_ID and not saved:
        return

    raw = event.raw_text.strip()

    if len(raw) < 2:
        return

    if raw[0].lower() != PREFIX:
        return

    if not raw[1].isalpha():
        return

    command = raw[1:]
    args = command.split()

    if not args:
        return

    cmd = args[0].lower()

    log.info(
        "Command: %s | Admin: %s",
        cmd,
        saved
    )

    try:

        # ━━━━━━━━━━━━━━━━━
        # ADMIN COMMANDS
        # ━━━━━━━━━━━━━━━━━

        if saved:

            if cmd == "panel":

                await reply(event, """👑 TᴏᴘVᴇx Aᴅᴍɪɴ Pᴀɴᴇʟ

⚙️ nsettings — Settings

💎 nprice 610 420
➕ naddprice 100 80
🗑 ndelprice 100

✏️ nset Key Message

📦 norders — Pending Orders
📊 nstats — Statistics

✅ nsuccess ID
❌ ncancel ID

━━━━━━━━━━━━━━━
Pᴏᴡᴇʀᴇᴅ Bʏ TᴏᴘVᴇx""")

                return


            if cmd == "settings":

                message = (
                    "⚙️ Eᴅɪᴛᴀʙʟᴇ Sᴇᴛᴛɪɴɢs\n\n"
                )

                for key in DEFAULT_SETTINGS:
                    message += f"➪ {key}\n"

                message += (
                    "\nExample:\n"
                    "nset header 💎 TᴏᴘUᴘ Lɪsᴛ 👈"
                )

                await reply(event, message)
                return


            if cmd == "set":

                parts = command.split(None, 2)

                if len(parts) < 3:

                    await reply(
                        event,
                        "❌ Example:\n"
                        "nset header 💎 TᴏᴘUᴘ Lɪsᴛ 👈"
                    )

                    return

                key = parts[1].lower()

                if key not in DEFAULT_SETTINGS:

                    await reply(
                        event,
                        "❌ Invalid setting."
                    )

                    return

                db.execute(
                    "INSERT OR REPLACE INTO settings VALUES (?, ?)",
                    (key, parts[2])
                )

                db.commit()

                await reply(
                    event,
                    f"✅ {key} updated."
                )

                return


            if cmd in ("price", "addprice"):

                if (
                    len(args) != 3
                    or not args[2].isdigit()
                    or int(args[2]) <= 0
                    or not args[1].isalnum()
                ):

                    await reply(
                        event,
                        f"❌ Example: n{cmd} 610 420"
                    )

                    return

                package = args[1].lower()
                amount = int(args[2])

                if (
                    cmd == "price"
                    and get_price(package) is None
                ):

                    await reply(
                        event,
                        "❌ Package not found."
                    )

                    return

                db.execute(
                    "INSERT OR REPLACE INTO prices VALUES (?, ?)",
                    (package, amount)
                )

                db.commit()

                await reply(
                    event,
                    f"✅ {package} ➪ {amount} TK"
                )

                return


            if cmd == "delprice":

                if len(args) != 2:

                    await reply(
                        event,
                        "❌ Example: ndelprice 610"
                    )

                    return

                cursor = db.execute(
                    "DELETE FROM prices WHERE package=?",
                    (args[1].lower(),)
                )

                db.commit()

                if cursor.rowcount:
                    await reply(
                        event,
                        "🗑 Package deleted."
                    )
                else:
                    await reply(
                        event,
                        "❌ Package not found."
                    )

                return


            if cmd in ("success", "cancel"):

                if (
                    len(args) != 2
                    or not args[1].isdigit()
                ):

                    await reply(
                        event,
                        f"❌ Example: n{cmd} 1"
                    )

                    return

                order_id = int(args[1])

                order = db.execute(
                    "SELECT * FROM orders WHERE id=?",
                    (order_id,)
                ).fetchone()

                if not order:

                    await reply(
                        event,
                        "❌ Order not found."
                    )

                    return

                if order["status"] != "Pending":

                    await reply(
                        event,
                        "⚠️ Already processed."
                    )

                    return

                await client.send_message(
                    order["chat_id"],
                    order_message(cmd, order),
                    parse_mode=None
                )

                status = (
                    "Success"
                    if cmd == "success"
                    else "Cancelled"
                )

                db.execute(
                    "UPDATE orders SET status=? WHERE id=?",
                    (status, order_id)
                )

                db.commit()

                await reply(
                    event,
                    f"✅ Order #{order_id}: {status}"
                )

                return


            if cmd == "orders":

                rows = db.execute("""
                    SELECT * FROM orders
                    WHERE status='Pending'
                    ORDER BY id DESC
                    LIMIT 30
                """).fetchall()

                if not rows:

                    await reply(
                        event,
                        "📦 No pending orders."
                    )

                    return

                message = (
                    "📦 Pᴇɴᴅɪɴɢ Oʀᴅᴇʀs\n\n"
                )

                for row in rows:

                    message += (
                        f"🆔 #{row['id']}\n"
                        f"🎮 UID: {row['uid']}\n"
                        f"💎 {row['package']}\n\n"
                    )

                await reply(event, message)
                return


            if cmd == "stats":

                rows = db.execute("""
                    SELECT status, COUNT(*) AS total
                    FROM orders
                    GROUP BY status
                """).fetchall()

                counts = {
                    row["status"]: row["total"]
                    for row in rows
                }

                total = sum(counts.values())

                await reply(event, f"""📊 TᴏᴘVᴇx Sᴛᴀᴛɪsᴛɪᴄs

📦 Total: {total}
✅ Success: {counts.get('Success', 0)}
⏳ Pending: {counts.get('Pending', 0)}
❌ Cancelled: {counts.get('Cancelled', 0)}""")

                return


        # ━━━━━━━━━━━━━━━━━
        # USER COMMANDS
        # ━━━━━━━━━━━━━━━━━

        if cmd in ("start", "help"):

            await reply(
                event,
                get_setting("welcome")
            )


        elif cmd == "rate":

            await reply(
                event,
                rate_list()
            )


        elif cmd == "pay":

            await reply(
                event,
                get_setting("payment")
            )


        elif cmd == "order" and not saved:

            if (
                len(args) != 3
                or not args[1].isdigit()
            ):

                await reply(event, """❌ Example:

norder 123456789 610""")

                return

            uid = args[1]
            package = args[2].lower()

            amount = get_price(package)

            if amount is None:

                await reply(
                    event,
                    "❌ Package not available."
                )

                return

            cursor = db.execute("""
                INSERT INTO orders
                (user_id, chat_id, uid, package, date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                event.sender_id,
                event.chat_id,
                uid,
                package,
                datetime.now().isoformat()
            ))

            db.commit()

            order = db.execute(
                "SELECT * FROM orders WHERE id=?",
                (cursor.lastrowid,)
            ).fetchone()

            await reply(
                event,
                order_message("order", order)
            )

            await client.send_message(
                "me",
                f"""🔔 Nᴇᴡ Oʀᴅᴇʀ

🆔 Order: #{order['id']}
🎮 UID: {uid}
💎 Package: {package}
💰 Price: {amount} TK

📸 Screenshot দেখে পেমেন্ট যাচাই করুন।

nsuccess {order['id']}
ncancel {order['id']}""",
                parse_mode=None
            )


        elif cmd == "status" and not saved:

            rows = db.execute("""
                SELECT * FROM orders
                WHERE user_id=?
                ORDER BY id DESC
                LIMIT 5
            """, (
                event.sender_id,
            )).fetchall()

            if not rows:

                await reply(
                    event,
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

            await reply(event, message)


    except Exception:

        log.exception(
            "Command failed: %s",
            cmd
        )

        try:

            await reply(
                event,
                "❌ Command failed. Please try again."
            )

        except Exception:

            log.exception(
                "Could not send error reply."
            )


# ━━━━━━━━━━━━━━━━━━━━━
# START SYSTEM
# ━━━━━━━━━━━━━━━━━━━━━

async def main():

    global OWNER_ID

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


if __name__ == "__main__":

    try:

        asyncio.run(main())

    finally:

        db.close()
