import os
import time
import logging
import sqlite3
from datetime import datetime

import requests

BOT_TOKEN = os.getenv("BOT_TOKEN", "9005655764:AAFciRPdBZE0DXcNhUkh9PMLbEOszEc-cjY").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "9120026447").strip() or 0)

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
log = logging.getLogger("TOPVEX")

if not BOT_TOKEN:
    raise SystemExit("Set BOT_TOKEN in Environment Variables.")

API = f"https://api.telegram.org/bot{BOT_TOKEN}/"

# ───── DATABASE ─────
db = sqlite3.connect("topvex_bot.db")
db.row_factory = sqlite3.Row
db.executescript("""
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS prices (package TEXT PRIMARY KEY, price INTEGER);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, chat_id INTEGER, bc_id TEXT,
    uid TEXT, package TEXT, status TEXT DEFAULT 'Pending', date TEXT);
""")

PRICES = {
    "weekly": 165, "monthly": 780, "25": 25, "50": 41, "115": 84,
    "240": 160, "355": 244, "505": 345, "610": 410, "850": 570,
    "1090": 730, "1240": 810, "2530": 1675, "5060": 3350,
    "7590": 5000, "10120": 6500,
}

DEFAULTS = {
    "line": "{emoji} {name} ➪ {price} TK",
    "diamond_name": "{package} Diamond",
    "diamond_emoji": "💎",
    "weekly_name": "Wᴇᴇᴋʟʏ",
    "monthly_name": "Mᴏɴᴛʜʟʏ",
    "member_emoji": "🎫",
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

📸 পেমেন্ট করে Screenshot দিন।""",
    "success": """🎉 Oʀᴅᴇʀ Sᴜᴄᴄᴇssғᴜʟ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

আপনার Diamond সফলভাবে পাঠানো হয়েছে।""",
    "cancel": """❌ Oʀᴅᴇʀ Cᴀɴᴄᴇʟʟᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
💎 Package: {package}

বিস্তারিত জানতে Admin-এর সাথে যোগাযোগ করুন।""",
}

if not db.execute("SELECT 1 FROM prices LIMIT 1").fetchone():
    db.executemany("INSERT INTO prices VALUES (?, ?)", PRICES.items())
db.executemany("INSERT OR IGNORE INTO settings VALUES (?, ?)", DEFAULTS.items())
db.commit()

# ───── HELPERS ─────
def api(method, **data):
    r = requests.post(API + method, json=data, timeout=45).json()
    if not r.get("ok"):
        raise RuntimeError(r.get("description"))
    return r["result"]

def send(chat_id, text, bc_id=None):
    extra = {"business_connection_id": bc_id} if bc_id else {}
    api("sendMessage", chat_id=chat_id, text=text, **extra)

def setting(key):
    return db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0]

def get_price(package):
    row = db.execute("SELECT price FROM prices WHERE package=?", (package,)).fetchone()
    return row[0] if row else None

def order_text(key, order):
    text = setting(key)
    for f in ("id", "uid", "package"):
        text = text.replace("{" + f + "}", str(order[f]))
    return text

def rate_list():
    lines = [setting("header"), ""]
    rows = db.execute("""SELECT * FROM prices ORDER BY
        CASE package WHEN 'weekly' THEN 0 WHEN 'monthly' THEN 1 ELSE 2 END, price""")
    for row in rows:
        p = row["package"]
        if p in ("weekly", "monthly"):
            name, emoji = setting(p + "_name"), setting("member_emoji")
        else:
            name = setting("diamond_name").replace("{package}", p)
            emoji = setting("diamond_emoji")
        line = setting("line").replace("{emoji}", emoji).replace("{name}", name)
        lines.append(line.replace("{price}", str(row["price"])))
    return "\n".join(lines) + "\n\n" + setting("footer")

# ───── ADMIN (বটের নিজের চ্যাটে) ─────
PANEL = """👑 TᴏᴘVᴇx Aᴅᴍɪɴ Pᴀɴᴇʟ
━━━━━━━━━━━━━━━
🎨 DESIGN / EDIT
nsettings — সব edit option
nview header — বর্তমান লেখা দেখুন
nset header নতুন লেখা
nreset header — আগের ডিজাইন
npreview — রেট লিস্ট দেখুন

💎 RATE
nprice 610 420
naddprice 100 80
ndelprice 100
nadjust +5 — সব দাম ৫ টাকা বাড়বে
nadjust -5 — সব দাম ৫ টাকা কমবে
nrates — একসাথে অনেক দাম:
nrates
25 26
50 42

📦 ORDER
norders
nstats
nsuccess ID
ncancel ID"""

def admin(text):
    command = text[1:]
    args = command.split()
    cmd = args[0].lower()

    if cmd == "panel":
        return PANEL
    if cmd == "settings":
        return "✏️ Edit option:\n\n" + "\n".join(DEFAULTS) + "\n\nদেখতে: nview header"
    if cmd in ("view", "reset"):
        if len(args) != 2 or args[1].lower() not in DEFAULTS:
            return f"❌ Example: n{cmd} header"
        key = args[1].lower()
        if cmd == "view":
            return f"nset {key} {setting(key)}"
        db.execute("UPDATE settings SET value=? WHERE key=?", (DEFAULTS[key], key))
        db.commit()
        return "✅ Reset done."
    if cmd == "preview":
        return rate_list()
    if cmd == "rates":
        items = []
        for line in command.splitlines()[1:]:
            part = line.split()
            if not part:
                continue
            if len(part) != 2 or not part[0].isalnum() or not part[1].isdecimal() or int(part[1]) <= 0:
                return f"❌ ভুল লাইন: {line}\nকোনো দাম বদলায়নি।"
            items.append((part[0].lower(), int(part[1])))
        if not items:
            return "❌ Example:\nnrates\n25 26\n50 42"
        db.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?)", items)
        db.commit()
        return f"✅ {len(items)} টি দাম update হয়েছে।"
    if cmd == "adjust":
        try:
            amount = int(args[1])
        except (IndexError, ValueError):
            return "❌ Example: nadjust +5"
        low = db.execute("SELECT MIN(price) FROM prices").fetchone()[0]
        if low is None or low + amount <= 0:
            return "❌ দাম ০ বা তার কম হয়ে যাবে।"
        db.execute("UPDATE prices SET price = price + ?", (amount,))
        db.commit()
        return "✅ সব দাম update হয়েছে।\n\n" + rate_list()
    if cmd == "set":
        parts = command.split(None, 2)
        if len(parts) < 3 or parts[1].lower() not in DEFAULTS:
            return "❌ Example: nset header TopUp List"
        db.execute("UPDATE settings SET value=? WHERE key=?", (parts[2], parts[1].lower()))
        db.commit()
        return "✅ Updated."
    if cmd in ("price", "addprice"):
        if len(args) != 3 or not args[2].isdecimal() or int(args[2]) <= 0:
            return f"❌ Example: n{cmd} 610 420"
        package = args[1].lower()
        if cmd == "price" and get_price(package) is None:
            return "❌ Package not found."
        db.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (package, int(args[2])))
        db.commit()
        return f"✅ {package} ➪ {args[2]} TK"
    if cmd == "delprice":
        if len(args) != 2:
            return "❌ Example: ndelprice 610"
        cur = db.execute("DELETE FROM prices WHERE package=?", (args[1].lower(),))
        db.commit()
        return "🗑 Deleted." if cur.rowcount else "❌ Package not found."
    if cmd in ("success", "cancel"):
        if len(args) != 2 or not args[1].isdecimal():
            return f"❌ Example: n{cmd} 1"
        order = db.execute("SELECT * FROM orders WHERE id=?", (int(args[1]),)).fetchone()
        if not order:
            return "❌ Order not found."
        if order["status"] != "Pending":
            return "⚠️ Already processed."
        status = "Success" if cmd == "success" else "Cancelled"
        db.execute("UPDATE orders SET status=? WHERE id=?", (status, order["id"]))
        db.commit()
        try:
            send(order["chat_id"], order_text(cmd, order), order["bc_id"])
        except Exception as e:
            return f"✅ #{order['id']}: {status}\n⚠️ User-কে মেসেজ যায়নি, নিজে জানিয়ে দিন। ({type(e).__name__})"
        return f"✅ Order #{order['id']}: {status}"
    if cmd == "orders":
        rows = db.execute("SELECT * FROM orders WHERE status='Pending' ORDER BY id DESC LIMIT 30").fetchall()
        return "\n\n".join(f"#{r['id']} | UID {r['uid']} | {r['package']}" for r in rows) or "📦 No pending orders."
    if cmd == "stats":
        rows = db.execute("SELECT status, COUNT(*) FROM orders GROUP BY status").fetchall()
        return "\n".join(f"{s}: {n}" for s, n in rows) or "No orders."
    return None

# ───── USER (আপনার আইডির ইনবক্সে) ─────
def customer(m):
    args = m.get("text", "").strip().split()
    if not args:
        return
    cmd = args[0].lower()
    chat, bc = m["chat"]["id"], m["business_connection_id"]

    if cmd in ("nstart", "nhelp"):
        send(chat, setting("welcome"), bc)
    elif cmd == "nrate":
        send(chat, rate_list(), bc)
    elif cmd == "npay":
        send(chat, setting("payment"), bc)
    elif cmd == "nstatus":
        rows = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (chat,)).fetchall()
        text = "\n".join(f"#{r['id']} | {r['package']} | {r['status']}" for r in rows)
        send(chat, text or "📦 No orders found.", bc)
    elif cmd == "norder":
        if len(args) != 3 or not args[1].isdecimal():
            return send(chat, "❌ Example:\nnorder 123456789 610", bc)
        uid, package = args[1], args[2].lower()
        price = get_price(package)
        if price is None:
            return send(chat, "❌ Package not available.", bc)
        cur = db.execute(
            "INSERT INTO orders (user_id, chat_id, bc_id, uid, package, date) VALUES (?,?,?,?,?,?)",
            (chat, chat, bc, uid, package, datetime.now().isoformat()))
        db.commit()
        i = cur.lastrowid
        send(chat, order_text("order", {"id": i, "uid": uid, "package": package}), bc)
        send(OWNER_ID, f"🔔 New Order #{i}\nUID: {uid}\nPackage: {package}\nPrice: {price} TK\n\nnsuccess {i}\nncancel {i}")

def handle(update):
    m = update.get("business_message")
    if m:
        # শুধু User-এর মেসেজ
        if m.get("from", {}).get("id") != m["chat"]["id"] or m["chat"]["id"] == OWNER_ID:
            return
        # অন্য কেউ এই বট যুক্ত করলে কাজ করবে না
        conn = api("getBusinessConnection", business_connection_id=m["business_connection_id"])
        if conn["user"]["id"] == OWNER_ID:
            customer(m)
        return

    m = update.get("message")
    if not m or m["chat"]["type"] != "private":
        return
    user, text = m["from"]["id"], m.get("text", "").strip()
    if not OWNER_ID:
        send(user, f"আপনার ID: {user}\nএটা OWNER_ID-তে বসান।")
    elif user == OWNER_ID and len(text) > 1 and text[0].lower() == "n" and text[1].isalpha():
        answer = admin(text)
        if answer:
            send(user, answer)

def main():
    log.info("TOPVEX BOT ONLINE: @%s", api("getMe")["username"])
    offset = 0
    while True:
        try:
            for u in api("getUpdates", offset=offset, timeout=30,
                         allowed_updates=["message", "business_message"]):
                offset = u["update_id"] + 1
                try:
                    handle(u)
                except Exception as e:
                    log.error("Command failed: %s", str(e).replace(BOT_TOKEN, "***"))
        except Exception as e:
            log.error("Connection: %s", str(e).replace(BOT_TOKEN, "***"))
            time.sleep(5)

if __name__ == "__main__":
    main()
