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
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, bc_id TEXT, name TEXT, balance INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS grps (id INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, chat_id INTEGER, bc_id TEXT,
    amount INTEGER, photo TEXT UNIQUE, status TEXT DEFAULT 'Waiting');
""")
if "price" not in [c[1] for c in db.execute("PRAGMA table_info(orders)")]:
    db.execute("ALTER TABLE orders ADD COLUMN price INTEGER DEFAULT 0")

VERSION = "2.0"
NEWS = "🆕 TᴏᴘVᴇx Update!\n\nAdvance Balance system চালু হয়েছে। বিস্তারিত: nhelp"

PRICES = {
    "weekly": 165, "monthly": 780, "25": 25, "50": 41, "115": 84,
    "240": 160, "355": 244, "505": 345, "610": 410, "850": 570,
    "1090": 730, "1240": 810, "2530": 1675, "5060": 3350,
    "7590": 5000, "10120": 6500,
}

DEFAULTS = {
    "start_text": """✨━━━━━━━━━━━━━━✨
   💎 TᴏᴘVᴇx-এ স্বাগতম 💎
✨━━━━━━━━━━━━━━✨

আসসালামু আলাইকুম 🌸
দ্রুত ও সহজে Diamond TopUp নিন।

📋 সব নিয়ম জানতে লিখুন: nhelp""",
    "help_text": """📖 কিভাবে অর্ডার করবেন

1️⃣ nrate — দাম দেখুন
2️⃣ npay — পেমেন্ট নাম্বার দেখে Send Money করুন
3️⃣ nadd 500 — কত টাকা পাঠালেন লিখুন
4️⃣ পেমেন্টের Screenshot পাঠান
5️⃣ Admin approve করলে Balance যোগ হবে
6️⃣ norder UID Package
    যেমন: norder 123456789 610

💰 nbalance — কত টাকা জমা আছে
📦 nstatus — অর্ডারের অবস্থা""",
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
ncancel ID

👥 USER
nusers
nbal USER_ID 100
nbroadcast লেখা
nbackup
(restore: backup file পাঠান, caption: nrestore)"""

def admin(text):
    command = text[1:]
    args = command.split()
    cmd = args[0].lower()

    if cmd == "panel":
        return PANEL
    if cmd == "backup":
        backup()
        return "✅ Backup পাঠানো হলো।"
    if cmd == "broadcast":
        msg = command[len(args[0]):].strip()
        return broadcast(msg) if msg else "❌ Example: nbroadcast আজ অফার আছে"
    if cmd == "users":
        rows = db.execute("SELECT * FROM users ORDER BY balance DESC LIMIT 50").fetchall()
        return "\n".join(f"{r['id']} | {r['name']} | {r['balance']} TK" for r in rows) or "No users."
    if cmd == "bal":
        try:
            uid, amount = int(args[1]), int(args[2])
        except (IndexError, ValueError):
            return "❌ Example: nbal USER_ID 100 (কমাতে -100)"
        row = db.execute("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()
        if not row or row[0] + amount < 0:
            return "❌ User নেই বা balance যথেষ্ট না।"
        change_balance(uid, amount)
        db.commit()
        return f"✅ Balance: {row[0] + amount} TK"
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
        if status == "Cancelled":
            change_balance(order["user_id"], order["price"] or 0)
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

# ───── BALANCE / BACKUP / BROADCAST ─────
def change_balance(uid, amount):
    db.execute("UPDATE users SET balance = balance + ? WHERE id=?", (amount, uid))

def get_meta(key):
    row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else ""

def set_meta(key, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))
    db.commit()

def backup():
    set_meta("last_backup", time.time())
    copy = sqlite3.connect("backup.db")
    db.backup(copy)
    copy.close()
    with open("backup.db", "rb") as f:
        r = requests.post(API + "sendDocument", timeout=60,
            data={"chat_id": OWNER_ID, "caption": f"🗄 Backup {datetime.now():%d-%m-%Y %H:%M}"},
            files={"document": ("topvex_backup.db", f)}).json()
    if not r.get("ok"):
        raise RuntimeError(r.get("description"))

def restore(file_id):
    path = api("getFile", file_id=file_id)["file_path"]
    r = requests.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{path}", timeout=60)
    r.raise_for_status()
    with open("restore.db", "wb") as f:
        f.write(r.content)
    src = sqlite3.connect("restore.db")
    try:
        for table in ("settings", "prices", "orders", "users", "grps", "payments"):
            src.execute(f"SELECT 1 FROM {table} LIMIT 1")
        src.backup(db)
    finally:
        src.close()

def broadcast(msg):
    targets = [(r["id"], r["bc_id"]) for r in db.execute("SELECT * FROM users")]
    targets += [(r["id"], None) for r in db.execute("SELECT * FROM grps")]
    sent = 0
    for chat, bc in targets:
        try:
            send(chat, msg, bc)
            sent += 1
        except Exception:
            pass
        time.sleep(0.05)
    return f"📢 পাঠানো হয়েছে: {sent}/{len(targets)}"

def animate(chat, text, bc=None):
    extra = {"business_connection_id": bc} if bc else {}
    try:
        mid = api("sendMessage", chat_id=chat, text="⏳ ▰▱▱▱", **extra)["message_id"]
        for frame in ("⚡ ▰▰▱▱", "💫 ▰▰▰▱", "✨ ▰▰▰▰", text):
            time.sleep(0.4)
            api("editMessageText", chat_id=chat, message_id=mid, text=frame, **extra)
    except Exception:
        send(chat, text, bc)

# ───── USER (inbox, বটের chat, group) ─────
def customer(m, bc=None):
    chat, user = m["chat"]["id"], m["from"]["id"]
    private = m["chat"]["type"] == "private"
    name = m["from"].get("first_name", "")
    db.execute("INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)", (user, name))
    if private:
        db.execute("UPDATE users SET bc_id=?, name=? WHERE id=?", (bc, name, user))
    else:
        db.execute("INSERT OR IGNORE INTO grps VALUES (?)", (chat,))
    db.commit()

    if m.get("photo"):
        pay = db.execute("SELECT * FROM payments WHERE user_id=? AND chat_id=? AND status='Waiting'",
                         (user, chat)).fetchone()
        if not pay:
            return
        photo = m["photo"][-1]
        if db.execute("SELECT 1 FROM payments WHERE photo=?", (photo["file_unique_id"],)).fetchone():
            return send(chat, "❌ এই Screenshot আগে ব্যবহার হয়েছে।", bc)
        i = pay["id"]
        api("sendPhoto", chat_id=OWNER_ID, photo=photo["file_id"],
            caption=f"💳 Payment #{i}\n👤 {name} ({user})\n💰 {pay['amount']} TK\n\n⚠️ বিকাশে টাকা এসেছে কিনা দেখে Approve দিন।",
            reply_markup={"inline_keyboard": [[
                {"text": "✅ Approve", "callback_data": f"ok:{i}"},
                {"text": "❌ Reject", "callback_data": f"no:{i}"}]]})
        db.execute("UPDATE payments SET status='Pending', photo=? WHERE id=?", (photo["file_unique_id"], i))
        db.commit()
        return send(chat, "⏳ Screenshot পেয়েছি। Admin check করছে।", bc)

    args = m.get("text", "").strip().split()
    if not args:
        return
    cmd = args[0].lower().split("@")[0]
    balance = db.execute("SELECT balance FROM users WHERE id=?", (user,)).fetchone()[0]

    if cmd in ("nstart", "/start"):
        animate(chat, setting("start_text"), bc)
    elif cmd in ("nhelp", "/help"):
        animate(chat, setting("help_text"), bc)
    elif cmd == "nrate":
        animate(chat, rate_list(), bc)
    elif cmd == "npay":
        animate(chat, setting("payment"), bc)
    elif cmd == "nbalance":
        send(chat, f"💰 {name}, আপনার Balance: {balance} TK", bc)
    elif cmd == "nadd":
        if len(args) != 2 or not args[1].isdecimal() or not 0 < int(args[1]) <= 100000:
            return send(chat, "❌ Example: nadd 500", bc)
        db.execute("DELETE FROM payments WHERE user_id=? AND status='Waiting'", (user,))
        db.execute("INSERT INTO payments (user_id, chat_id, bc_id, amount) VALUES (?,?,?,?)",
                   (user, chat, bc, int(args[1])))
        db.commit()
        send(chat, f"📸 {args[1]} TK পাঠানোর Screenshot এই chat-এ দিন।\nনাম্বার দেখতে: npay", bc)
    elif cmd == "nstatus":
        rows = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (user,)).fetchall()
        send(chat, "\n".join(f"#{r['id']} | {r['package']} | {r['status']}" for r in rows) or "📦 No orders found.", bc)
    elif cmd == "norder":
        if len(args) != 3 or not args[1].isdecimal():
            return send(chat, "❌ Example:\nnorder 123456789 610", bc)
        uid, package = args[1], args[2].lower()
        price = get_price(package)
        if price is None:
            return send(chat, "❌ Package not available.", bc)
        if balance < price:
            return send(chat, f"❌ Balance কম।\nদাম: {price} TK | আছে: {balance} TK\n\nটাকা যোগ করতে: nadd {price - balance}", bc)
        change_balance(user, -price)
        i = db.execute(
            "INSERT INTO orders (user_id, chat_id, bc_id, uid, package, date, price) VALUES (?,?,?,?,?,?,?)",
            (user, chat, bc, uid, package, datetime.now().isoformat(), price)).lastrowid
        db.commit()
        send(chat, f"🛒 অর্ডার #{i} নেওয়া হয়েছে\n🎮 UID: {uid}\n💎 {package}\n💰 বাকি Balance: {balance - price} TK", bc)
        send(OWNER_ID, f"🔔 New Order #{i} (টাকা কাটা হয়েছে)\nUID: {uid}\nPackage: {package}\nPrice: {price} TK\n\nnsuccess {i}\nncancel {i}")

def button(q):
    if q["from"]["id"] != OWNER_ID:
        return
    action, i = q["data"].split(":")
    status = "Approved" if action == "ok" else "Rejected"
    cur = db.execute("UPDATE payments SET status=? WHERE id=? AND status='Pending'", (status, int(i)))
    if not cur.rowcount:
        db.commit()
        return api("answerCallbackQuery", callback_query_id=q["id"], text="Already processed")
    pay = db.execute("SELECT * FROM payments WHERE id=?", (int(i),)).fetchone()
    if action == "ok":
        change_balance(pay["user_id"], pay["amount"])
    db.commit()
    balance = db.execute("SELECT balance FROM users WHERE id=?", (pay["user_id"],)).fetchone()[0]
    text = (f"🎉 {pay['amount']} TK যোগ হয়েছে!\n💰 Balance: {balance} TK" if action == "ok"
            else "❌ Payment approve হয়নি। Admin-এর সাথে যোগাযোগ করুন।")
    try:
        send(pay["chat_id"], text, pay["bc_id"])
    except Exception:
        send(OWNER_ID, f"⚠️ User {pay['user_id']}-কে মেসেজ যায়নি।")
    api("answerCallbackQuery", callback_query_id=q["id"], text=status)
    send(OWNER_ID, f"Payment #{i}: {status}")
    if action == "ok":
        backup()

def handle(update):
    if "callback_query" in update:
        return button(update["callback_query"])
    m = update.get("business_message")
    if m:
        if m.get("from", {}).get("id") != m["chat"]["id"] or m["chat"]["id"] == OWNER_ID:
            return
        bc = m["business_connection_id"]
        if api("getBusinessConnection", business_connection_id=bc)["user"]["id"] == OWNER_ID:
            customer(m, bc)
        return

    m = update.get("message")
    if not m or "from" not in m or m["from"].get("is_bot"):
        return
    user, text = m["from"]["id"], m.get("text", "").strip()
    private = m["chat"]["type"] == "private"
    if not OWNER_ID:
        if private:
            send(user, f"আপনার ID: {user}\nএটা OWNER_ID-তে বসান।")
    elif private and user == OWNER_ID:
        if m.get("document") and m.get("caption", "").strip().lower() == "nrestore":
            restore(m["document"]["file_id"])
            send(user, "✅ Data restore হয়েছে।")
        elif text == "/start":
            send(user, PANEL)
        elif len(text) > 1 and text[0].lower() == "n" and text[1].isalpha():
            answer = admin(text)
            if answer:
                send(user, answer)
    else:
        customer(m)

def main():
    log.info("TOPVEX BOT ONLINE: @%s", api("getMe")["username"])
    started = False
    offset = 0
    while True:
        try:
            if OWNER_ID and not started:
                started = True
                if not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                    send(OWNER_ID, "ℹ️ User data খালি। আগের backup থাকলে সেটা caption nrestore দিয়ে পাঠান।")
                elif get_meta("version") != VERSION:
                    broadcast(NEWS)
                    set_meta("version", VERSION)
            # ২৩ ঘণ্টা পর পর auto backup
            if (OWNER_ID and time.time() - float(get_meta("last_backup") or 0) >= 23 * 3600
                    and db.execute("SELECT 1 FROM users LIMIT 1").fetchone()):
                backup()
            for u in api("getUpdates", offset=offset, timeout=30,
                         allowed_updates=["message", "business_message", "callback_query"]):
                offset = u["update_id"] + 1
                try:
                    handle(u)
                except Exception as e:
                    db.rollback()
                    log.error("Command failed: %s", str(e).replace(BOT_TOKEN, "***"))
        except Exception as e:
            log.error("Connection: %s", str(e).replace(BOT_TOKEN, "***"))
            time.sleep(5)

if __name__ == "__main__":
    main()
