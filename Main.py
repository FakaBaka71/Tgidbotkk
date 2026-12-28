import ast
import json
import logging
import operator
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone

import requests

# নতুন Token নিচের খালি "" এর মধ্যে বসান, অথবা পাশের token.txt ফাইলে রাখুন
BOT_TOKEN = os.getenv("BOT_TOKEN", "9005655764:AAFciRPdBZE0DXcNhUkh9PMLbEOszEc-cjY").strip()
if not BOT_TOKEN and os.path.exists("token.txt"):
    with open("token.txt", encoding="utf-8") as f:
        BOT_TOKEN = f.read().strip()
OWNER_ID = int(os.getenv("OWNER_ID", "9120026447").strip() or 0)

logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
log = logging.getLogger("TOPVEX")

if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN নেই। Environment Variable দিন অথবা token.txt ফাইলে token রাখুন।")

API = f"https://api.telegram.org/bot{BOT_TOKEN}/"

# ───── TIME (বাংলাদেশ) ─────
BD = timezone(timedelta(hours=6))

def now():
    return datetime.now(BD).replace(tzinfo=None)

def stamp():
    return now().isoformat(timespec="seconds")

def nice(value=None):
    try:
        t = datetime.fromisoformat(value) if value else now()
    except ValueError:
        return value
    return t.strftime("%d-%m-%Y %I:%M %p")

# ───── DEFAULTS ─────
DIAMOND = {
    "weekly": 165, "monthly": 780, "25": 25, "50": 41, "115": 84,
    "240": 160, "355": 244, "505": 345, "610": 410, "850": 570,
    "1090": 730, "1240": 810, "2530": 1675, "5060": 3350,
    "7590": 5000, "10120": 6500,
}
UC = {"uc20": 21, "uc36": 36, "uc80": 77, "uc160": 154, "uc161": 155, "uc405": 390,
      "uc800": 768, "uc810": 778, "uc1625": 1560, "uc2000": 1950}
SHELL = {"lite": 42, "lv6": 41, "lv10": 70, "lv15": 70, "lv20": 70, "lv25": 70, "lv30": 100}

CATS = {"diamond": "💎 Diamond", "uc": "🆄🅲 UC", "shell": "𖦹 Shell / Level Up"}

OLD_HELP_MARK = "6️⃣ norder UID Package"

DEFAULTS = {
    "start_text": """✨━━━━━━━━━━━━━━✨
   💎 TᴏᴘVᴇx-এ স্বাগতম 💎
✨━━━━━━━━━━━━━━✨

আসসালামু আলাইকুম 🌸
দ্রুত ও সহজে TopUp নিন।

📋 সব নিয়ম জানতে লিখুন: nhelp""",
    "help_text": """📖 কিভাবে অর্ডার করবেন

1️⃣ npay — পেমেন্ট নাম্বার দেখে Send Money করুন
2️⃣ nadd 500 — কত Balance যোগ করবেন লিখুন
3️⃣ পেমেন্টের Screenshot পাঠান
4️⃣ nbuy — Product বাছাই করুন
5️⃣ আপনার UID লিখুন
6️⃣ সব ঠিক থাকলে Order Now চাপুন

💎 nrate — Diamond দাম
🎯 nuc — UC দাম
🐚 nshell — Shell / Level Up দাম
🧮 ncalc 500 — হিসাব করুন
💰 nbalance — কত টাকা জমা আছে
📦 nstatus — অর্ডারের অবস্থা
🎁 nrefer — Refer করে আয় করুন""",
    "line": "{emoji} {name} ➪ {price} TK",
    "diamond_name": "{package} Diamond",
    "diamond_emoji": "💎",
    "weekly_name": "Wᴇᴇᴋʟʏ",
    "monthly_name": "Mᴏɴᴛʜʟʏ",
    "member_emoji": "🎫",
    "header": "💎 TᴏᴘUᴘ Lɪsᴛ 👈",
    "uc_header": "💳 UᴄBᴏᴛ - Pʀɪᴄᴇ Lɪsᴛ",
    "shell_header": "𖦹 Sʜᴇʟʟ Iᴛᴇᴍs Pʀɪᴄᴇ Lɪsᴛ",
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

🛒 nbuy — Order করুন
💳 npay — Payment Number
📦 nstatus — Order Status""",
    "order": """🛒 Oʀᴅᴇʀ Rᴇᴄᴇɪᴠᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
📦 Package: {package}

⏳ Sᴛᴀᴛᴜs: Pᴇɴᴅɪɴɢ
ধন্যবাদ! খুব শীঘ্রই পেয়ে যাবেন 😊""",
    "success": """🎉 Oʀᴅᴇʀ Sᴜᴄᴄᴇssғᴜʟ

🆔 Order: #{id}
🎮 UID: {uid}
📦 Package: {package}

আপনার Order সফলভাবে পাঠানো হয়েছে।""",
    "cancel": """❌ Oʀᴅᴇʀ Cᴀɴᴄᴇʟʟᴇᴅ

🆔 Order: #{id}
🎮 UID: {uid}
📦 Package: {package}

বিস্তারিত জানতে Admin-এর সাথে যোগাযোগ করুন।""",
}

# ───── DATABASE ─────
db = sqlite3.connect("topvex_bot.db")
db.row_factory = sqlite3.Row


def columns(table):
    return [c[1] for c in db.execute(f"PRAGMA table_info({table})")]


def migrate():
    """টেবিল বানায় + পুরোনো database/backup আপডেট করে (data মুছে না)।"""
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
    CREATE TABLE IF NOT EXISTS drafts (
        user_id INTEGER, chat_id INTEGER, package TEXT, uid TEXT, price INTEGER, created REAL,
        PRIMARY KEY (user_id, chat_id));
    CREATE TABLE IF NOT EXISTS offers (package TEXT PRIMARY KEY, price INTEGER, until REAL);
    CREATE TABLE IF NOT EXISTS costs (package TEXT PRIMARY KEY, cost INTEGER);
    """)
    for table, col, kind in (("orders", "price", "INTEGER DEFAULT 0"), ("orders", "done", "TEXT"),
                             ("users", "greeted", "INTEGER DEFAULT 0"), ("payments", "date", "TEXT"),
                             ("payments", "trx", "TEXT"), ("payments", "file_id", "TEXT"),
                             ("payments", "reminded", "INTEGER DEFAULT 0"), ("orders", "reminded", "INTEGER DEFAULT 0"),
                             ("orders", "cost", "INTEGER"), ("users", "banned", "INTEGER DEFAULT 0"),
                             ("users", "ref_by", "INTEGER"), ("users", "ref_paid", "INTEGER DEFAULT 0"),
                             ("orders", "code", "TEXT"), ("payments", "package", "TEXT"),
                             ("payments", "price", "INTEGER")):
        if col not in columns(table):
            db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {kind}")
    if not db.execute("SELECT 1 FROM prices LIMIT 1").fetchone():
        db.executemany("INSERT INTO prices VALUES (?, ?)", DIAMOND.items())
    db.executemany("INSERT OR IGNORE INTO settings VALUES (?, ?)", DEFAULTS.items())
    # একবারই: নতুন UC/Shell দাম ও নতুন help যোগ
    if not db.execute("SELECT 1 FROM settings WHERE key='seed_v3'").fetchone():
        db.executemany("INSERT OR IGNORE INTO prices VALUES (?, ?)", {**UC, **SHELL}.items())
        db.execute("UPDATE settings SET value=? WHERE key='help_text' AND value LIKE ?",
                   (DEFAULTS["help_text"], f"%{OLD_HELP_MARK}%"))
        for key in ("welcome", "order", "success", "cancel"):
            db.execute("UPDATE settings SET value=? WHERE key=?", (DEFAULTS[key], key))
        db.execute("INSERT INTO settings VALUES ('seed_v3', '1')")
    db.execute("UPDATE settings SET value=REPLACE(value, ?, ?) WHERE key='help_text' AND value NOT LIKE '%nrefer%'",
               ("📦 nstatus — অর্ডারের অবস্থা", "📦 nstatus — অর্ডারের অবস্থা\n🎁 nrefer — Refer করে আয় করুন"))
    db.commit()


migrate()

VERSION = "4.0"  # নতুন update দিলে এই নাম্বার বাড়ান, আর NEWS বদলান
NEWS = """✨ TᴏᴘVᴇx নতুন Update ✨
━━━━━━━━━━━━━━

আসসালামু আলাইকুম {name} 🌸

🛒 nbuy — সহজে Order করুন
🎯 nuc — UC দাম
🐚 nshell — Shell / Level Up দাম
🧮 ncalc 500 — পেমেন্ট হিসাব
🎁 noffer — চলমান Offer
👥 nrefer — প্রতি Refer-এ Bonus

TᴏᴘVᴇx-এর সাথে থাকার জন্য ধন্যবাদ ❤️"""


# ───── HELPERS ─────
def api(method, **data):
    r = requests.post(API + method, json=data, timeout=45).json()
    if not r.get("ok"):
        raise RuntimeError(r.get("description"))
    return r["result"]

COPYABLE = re.compile(
    r"(?<![A-Za-z0-9_])n(?:start|help|rates|rate|uc|shell|buy|calc|pay|balance|addprice|add|status|orders|order"
    r"|success|cancel|settings|view|set|reset|preview|price|delprice|adjust|stats|users|user|bal|broadcast|backup"
    r"|restore|panel|offersend|offer|cost|shop|ban|unban|refbonus|refer|discount|fee|off|on|run|msg|code)"
    r"(?![A-Za-z0-9_])(?:[ \t]+(?:[+-]?[0-9]+(?:\.[0-9]+)?|uc[0-9]+(?:x[0-9]+)?|lv[0-9]+|lite|UID|Package|USER_ID|ID|header)(?![A-Za-z0-9_]))*"
    r"|\+880[0-9]{10}")

def utf16(text):
    return len(text.encode("utf-16-le")) // 2

def marks(text, code=None):
    found = [{"type": "code", "offset": utf16(text[:m.start()]), "length": utf16(m.group())}
             for m in COPYABLE.finditer(text)]
    at = text.find(code) if code else -1
    if at >= 0:  # UC code-এ চাপ দিলে copy হবে
        start, size = utf16(text[:at]), utf16(code)
        found = [e for e in found if e["offset"] + e["length"] <= start or e["offset"] >= start + size]
        found.append({"type": "code", "offset": start, "length": size})
    return found

clicked = None  # যে message-এর button চাপা হয়েছে: (chat_id, message_id)

def send(chat_id, text, bc_id=None, buttons=None, code=None, new=False):
    global clicked
    extra = {"business_connection_id": bc_id} if bc_id else {}
    if buttons:
        extra["reply_markup"] = {"inline_keyboard": [
            [{"text": t, "callback_data": d} for t, d in row] for row in buttons]}
    if clicked and clicked[0] == chat_id and not new:  # নতুন message না পাঠিয়ে আগেরটাই বদলায়
        message_id, clicked = clicked[1], None
        try:
            api("editMessageText", chat_id=chat_id, message_id=message_id, text=text,
                entities=marks(text, code), **extra)
            return
        except RuntimeError as e:
            if "not modified" in str(e):
                return
    try:
        api("sendMessage", chat_id=chat_id, text=text, entities=marks(text, code), **extra)
    except RuntimeError:
        if not buttons:
            raise
        extra.pop("reply_markup")  # button না গেলে শুধু লেখা যাবে
        api("sendMessage", chat_id=chat_id, text=text, entities=marks(text, code), **extra)

def animate(chat, text, bc=None):
    if clicked and clicked[0] == chat:
        return send(chat, text, bc)
    extra = {"business_connection_id": bc} if bc else {}
    try:
        mid = api("sendMessage", chat_id=chat, text="🐸 ▰▱▱▱", **extra)["message_id"]
        for frame in ("🐸 ▰▰▱▱", "🐸 ▰▰▰▱", "🐸 ▰▰▰▰", text):
            time.sleep(0.4)
            api("editMessageText", chat_id=chat, message_id=mid, text=frame, entities=marks(frame), **extra)
    except Exception:
        send(chat, text, bc)

def get_meta(key, default=""):
    row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default

def set_meta(key, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, str(value)))
    db.commit()

setting = get_meta

def one(sql, *args):
    row = db.execute(sql, args).fetchone()
    return (row[0] if row else 0) or 0

# ───── PRODUCT / OFFER ─────
def category(p):
    if p.startswith("uc"):
        return "uc"
    return "shell" if p.startswith("lv") or p == "lite" else "diamond"

def label(p):
    if p in ("weekly", "monthly"):
        return setting(p + "_name")
    if p == "lite":
        return "Weekly Lite"
    if p.startswith("lv"):
        return "Level Up-" + p[2:]
    if p.startswith("uc"):
        return p[2:] + " UC"
    return setting("diamond_name").replace("{package}", p)

def is_off(p):
    return p in get_meta("off").split()

def base_price(p):
    row = db.execute("SELECT price FROM prices WHERE package=?", (p,)).fetchone()
    return row[0] if row else None

def discount(p):
    row = db.execute("SELECT * FROM offers WHERE package=?", (p,)).fetchone()
    if not row or (row["until"] and row["until"] < time.time()):
        return None
    return row

def get_price(p):
    base = base_price(p)
    if base is None or is_off(p):
        return None
    d = discount(p)
    return d["price"] if d else base

def products(cat):
    rows = db.execute("SELECT package FROM prices ORDER BY price, package").fetchall()
    items = [r[0] for r in rows if category(r[0]) == cat and not is_off(r[0])]
    return sorted(items, key=lambda p: p not in ("weekly", "monthly"))

def offer_text():
    parts = []
    if get_meta("offer_note"):
        parts.append(get_meta("offer_note"))
    for row in db.execute("SELECT package FROM offers").fetchall():
        p = row[0]
        d = discount(p)
        if d and base_price(p) is not None and not is_off(p):
            end = ""
            if d["until"]:
                end = f"\n   ⏰ শেষ: {nice(datetime.fromtimestamp(d['until'], BD).replace(tzinfo=None).isoformat())}"
            parts.append(f"🔥 {label(p)}: {base_price(p)} ➪ {d['price']} TK{end}")
    return "🎁 Oғғᴇʀ Nᴏᴛᴇ\n" + "\n".join(parts) if parts else ""

def rate_list(cat="diamond"):
    header = setting({"diamond": "header", "uc": "uc_header", "shell": "shell_header"}[cat])
    lines = [header, "▔▔▔▔▔▔▔▔▔▔▔▔▔▔▔"]
    for p in products(cat):
        if p in ("weekly", "monthly"):
            emoji = setting("member_emoji")
        else:
            emoji = setting("diamond_emoji") if cat == "diamond" else "☞"
        line = setting("line").replace("{emoji}", emoji).replace("{name}", label(p))
        line = line.replace("{price}", str(get_price(p)))
        lines.append(line + (" 🔥" if discount(p) else ""))
    text = "\n".join(lines)
    if offer_text():
        text += "\n\n" + offer_text()
    fee = get_meta("fee", "1.25")
    if fee != "0":
        text += f"\n\n☞ SM Payment ➪ +{fee}% যোগ করে পেমেন্ট করতে হবে"
    return text + f"\n\n🛒 Order করতে: nbuy\n{setting('footer')}\n\n🕘 {nice()}"

# ───── CALCULATOR ─────
def pay_amount(amount):
    """SM charge সহ কত পাঠাতে হবে (উপরের দিকে পূর্ণ সংখ্যা)।"""
    rate = round(float(get_meta("fee", "1.25")) * 100)
    return (amount * (10000 + rate) + 9999) // 10000

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def solve(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](solve(node.left), solve(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -solve(node.operand)
    raise ValueError

def calc(expr, user=None):
    expr = expr.strip().lower()
    guide = ("🧮 Calculator\n\nncalc 500\nncalc 42*3+77\nncalc uc80x2 lv6\n"
             "(একটার বেশি হলে: Package x পরিমাণ)")
    if not expr or len(expr) > 100:
        return guide
    lines, total_tk = [], 0
    if re.fullmatch(r"[0-9+\-*/(). ]+", expr):
        try:
            value = solve(ast.parse(expr, mode="eval").body)
            total_tk = int(value) if value == int(value) else int(value) + 1
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
            return guide
        lines.append(f"🧮 {expr} = {round(value, 2)}")
    else:
        for token in expr.split():
            m = re.fullmatch(r"([a-z0-9]+?)(?:x([0-9]{1,3}))?", token)
            price = get_price(m.group(1)) if m else None
            if price is None:
                return f"❌ Package পাওয়া যায়নি: {token}\n\n{guide}"
            qty = int(m.group(2) or 1)
            total_tk += price * qty
            lines.append(f"☞ {label(m.group(1))} × {qty} = {price * qty} TK")
    if 0 < total_tk <= 10**9:
        send_tk = pay_amount(total_tk)
        lines += ["━━━━━━━━━━━━━━", f"💰 মোট: {total_tk} TK",
                  f"➕ Charge ({get_meta('fee', '1.25')}%): {send_tk - total_tk} TK",
                  f"📲 পাঠাতে হবে: {send_tk} TK"]
        if user:
            have = one("SELECT balance FROM users WHERE id=?", user)
            need = max(total_tk - have, 0)
            lines += [f"👛 Balance: {have} TK",
                      f"❗ আরও লাগবে: {need} TK (পাঠান {pay_amount(need)} TK)" if need else "✅ Balance যথেষ্ট আছে"]
    return "\n".join(lines)

# ───── SHOP / REFER ─────
def shop_closed():
    return get_meta("shop") == "off"

def closed_text():
    return get_meta("shop_msg") or "🌙 Shop এখন বন্ধ। Service Time: 9 AM – 9 PM\nএকটু পরে আবার চেষ্টা করুন 😊"

def bonus():
    return int(get_meta("ref_bonus", "10"))

def set_referrer(user, code):
    if not code.isdecimal() or len(code) > 15:
        return "❌ সঠিক Refer Code দিন।\nযেমন: nrefer 123456789"
    ref = int(code)
    me = db.execute("SELECT * FROM users WHERE id=?", (user,)).fetchone()
    other = db.execute("SELECT * FROM users WHERE id=?", (ref,)).fetchone()
    if ref == user or not other or other["ref_by"] == user:
        return "❌ এই Refer Code চলবে না।"
    if me["ref_by"] or one("SELECT COUNT(*) FROM orders WHERE user_id=?", user):
        return "😊 Refer Code শুধু নতুন user একবার দিতে পারবে।"
    db.execute("UPDATE users SET ref_by=? WHERE id=?", (ref, user))
    db.commit()
    return "✅ Refer Code যোগ হয়েছে।"

def refer_card(user):
    joined = one("SELECT COUNT(*) FROM users WHERE ref_by=?", user)
    paid = one("SELECT COUNT(*) FROM users WHERE ref_by=? AND ref_paid>0", user)
    earned = one("SELECT SUM(ref_paid) FROM users WHERE ref_by=?", user)
    name = get_meta("bot_username")
    link = f"\n🔗 https://t.me/{name}?start=ref_{user}" if name else ""
    return (f"👥 Refer করে আয় করুন\n\n🎁 প্রতি Refer: {bonus()} TK\n(বন্ধুর প্রথম Order সফল হলে)\n\n"
            f"বন্ধুকে বলুন লিখতে:\nnrefer {user}{link}\n\n👤 Join: {joined}\n✅ Bonus পাওয়া: {paid}\n💰 আয়: {earned} TK")

def pay_referrer(user):
    u = db.execute("SELECT * FROM users WHERE id=?", (user,)).fetchone()
    if not u or not u["ref_by"] or u["ref_paid"] or not bonus():
        return
    ref = db.execute("SELECT * FROM users WHERE id=?", (u["ref_by"],)).fetchone()
    if not ref or ref["banned"]:
        return
    amount = bonus()
    db.execute("UPDATE users SET ref_paid=? WHERE id=?", (amount, user))
    change_balance(ref["id"], amount)
    db.commit()
    try:
        send(ref["id"], f"🎉 Refer Bonus: +{amount} TK\nআপনার বন্ধুর প্রথম Order সফল হয়েছে।\n🕘 {nice()}", ref["bc_id"])
    except Exception:
        pass

def banned(user):
    return bool(one("SELECT banned FROM users WHERE id=?", user))

def remind():
    """১৫ মিনিটের বেশি পড়ে থাকলে admin-কে একবার মনে করায়।"""
    limit = (now() - timedelta(minutes=15)).isoformat(timespec="seconds")
    for table, title in (("orders", "Order"), ("payments", "Payment")):
        rows = db.execute(f"SELECT * FROM {table} WHERE status='Pending' AND reminded=0 AND date<?", (limit,)).fetchall()
        for r in rows:
            if table == "orders":
                ok = "📤 UC দিন" if category(r["package"]) == "uc" else "✅ Success"
                buttons = [[(ok, f"os:{r['id']}"), ("❌ Cancel", f"oc:{r['id']}")]]
            else:
                buttons = [[("✅ Approve", f"ok:{r['id']}"), ("❌ Reject", f"no:{r['id']}")]]
            send(OWNER_ID, f"⏰ {title} #{r['id']} ১৫ মিনিটের বেশি Pending\n🕘 {nice(r['date'])}", buttons=buttons)
            db.execute(f"UPDATE {table} SET reminded=1 WHERE id=?", (r["id"],))
            db.commit()

# ───── BALANCE ─────
ICONS = {"Success": "✅", "Pending": "⏳", "Cancelled": "❌"}

def change_balance(uid, amount):
    db.execute("UPDATE users SET balance = balance + ? WHERE id=?", (amount, uid))

def balance_card(uid):
    u = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        return None
    added = one("SELECT SUM(amount) FROM payments WHERE user_id=? AND status='Approved'", uid)
    waiting = one("SELECT SUM(amount) FROM payments WHERE user_id=? AND status='Pending'", uid)
    spent = one("SELECT SUM(price) FROM orders WHERE user_id=? AND status!='Cancelled'", uid)
    count = dict(db.execute("SELECT status, COUNT(*) FROM orders WHERE user_id=? GROUP BY status",
                            (uid,)).fetchall())
    rows = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 3", (uid,)).fetchall()
    last = "\n".join(f"{ICONS.get(r['status'], '•')} #{r['id']} | {label(r['package'])} | {r['price'] or 0} TK\n"
                     f"    🕘 {nice(r['date'])}" for r in rows) or "এখনো কোনো অর্ডার নেই"
    return f"""👤 নাম: {u['name']}
🆔 ID: {u['id']}
━━━━━━━━━━━━━━
💰 বর্তমান Balance: {u['balance']} TK
➕ Screenshot দিয়ে যোগ: {added} TK
🛒 অর্ডারে খরচ: {spent} TK
⏳ Check হচ্ছে: {waiting} TK
🎁 Refer Bonus: {one('SELECT SUM(ref_paid) FROM users WHERE ref_by=?', uid)} TK
━━━━━━━━━━━━━━
📦 মোট অর্ডার: {sum(count.values())}
✅ সফল: {count.get('Success', 0)}
⏳ অপেক্ষায়: {count.get('Pending', 0)}
❌ বাতিল: {count.get('Cancelled', 0)}
━━━━━━━━━━━━━━
🕘 শেষ অর্ডার:
{last}

🕘 হিসাবের সময়: {nice()}"""

# ───── SALES STATS ─────
def stats():
    def part(title, since):
        row = db.execute("SELECT COUNT(*), SUM(price) FROM orders WHERE status='Success' "
                         "AND substr(COALESCE(done, date), 1, 10) >= ?", (since,)).fetchone()
        profit = db.execute("SELECT SUM(price-cost) FROM orders WHERE status='Success' AND cost IS NOT NULL "
                            "AND substr(COALESCE(done, date), 1, 10) >= ?", (since,)).fetchone()[0] or 0
        return f"{title}: {row[0]} টি | {row[1] or 0} TK | লাভ {profit} TK"
    today = now().date()
    top = db.execute("SELECT package, COUNT(*) c, SUM(price) s FROM orders WHERE status='Success' "
                     "GROUP BY package ORDER BY c DESC LIMIT 10").fetchall()
    return "\n".join([
        "📊 বিক্রির হিসাব", "━━━━━━━━━━━━━━",
        part("📅 আজ", today.isoformat()),
        part("🗓 গত ৭ দিন", (today - timedelta(days=6)).isoformat()),
        part("📆 এই মাস", today.replace(day=1).isoformat()),
        part("🏆 সব মিলিয়ে", "0000"),
        "━━━━━━━━━━━━━━",
        f"⏳ Pending Order: {one('SELECT COUNT(*) FROM orders WHERE status=?', 'Pending')}",
        f"❌ বাতিল: {one('SELECT COUNT(*) FROM orders WHERE status=?', 'Cancelled')}",
        f"💳 Approved Payment: {one('SELECT SUM(amount) FROM payments WHERE status=?', 'Approved')} TK",
        f"🎁 Refer Bonus দেওয়া: {one('SELECT SUM(ref_paid) FROM users')} TK (লাভ থেকে বাদ যায়নি)",
        f"⚠️ কেনা দাম ছাড়া Order: {one('SELECT COUNT(*) FROM orders WHERE status=? AND cost IS NULL', 'Success')} টি",
        f"👛 User-দের জমা Balance: {one('SELECT SUM(balance) FROM users')} TK",
        "━━━━━━━━━━━━━━", "🔝 Product অনুযায়ী:",
        *[f"☞ {label(r['package'])}: {r['c']} টি | {r['s'] or 0} TK" for r in top],
        f"\n🕘 {nice()}"])

# ───── ORDER FLOW ─────
def show_menu(chat, bc):
    send(chat, "🛒 কী নিতে চান?\n\nবাছাই করুন অথবা লিখুন:\nnbuy 610\nnbuy uc80\nnbuy lv6", bc,
         [[(name, f"cat:{key}")] for key, name in CATS.items()])

def show_products(chat, cat, bc):
    items = [(f"{label(p)} • {get_price(p)}৳{' 🔥' if discount(p) else ''}", f"p:{p}") for p in products(cat)]
    back = [("⬅️ Back", "menu")]
    if not items:
        return send(chat, "😔 এখন কোনো Product নেই।", bc, [back])
    send(chat, rate_list(cat), bc, [items[i:i + 2] for i in range(0, len(items), 2)] + [back])

def get_draft(user, chat):
    row = db.execute("SELECT * FROM drafts WHERE user_id=? AND chat_id=?", (user, chat)).fetchone()
    return row if row and time.time() - row["created"] < 1800 else None

def clear_draft(user, chat):
    db.execute("DELETE FROM drafts WHERE user_id=? AND chat_id=?", (user, chat))
    db.commit()

def drop_unpaid(user):
    """UC-র অসম্পূর্ণ payment বাদ (Admin-এর কাছে যাওয়া payment বাদ হয় না)।"""
    db.execute("DELETE FROM payments WHERE user_id=? AND status IN ('Waiting','Trx') AND package IS NOT NULL", (user,))
    db.commit()

def select(chat, user, package, bc, uid=""):
    if shop_closed():
        return send(chat, closed_text(), bc)
    price = get_price(package)
    if price is None:
        return send(chat, "😔 এই Package এখন নেই।\nদেখতে: nbuy", bc)
    if category(package) == "uc":  # UC-তে UID লাগে না
        uid = "-"
    db.execute("INSERT OR REPLACE INTO drafts VALUES (?,?,?,?,?,?)",
               (user, chat, package, uid, price, time.time()))
    db.commit()
    if uid:
        return review(chat, user, bc)
    saved = []
    for r in db.execute("SELECT uid, package FROM orders WHERE user_id=? AND status='Success' ORDER BY id DESC", (user,)):
        if category(r["package"]) != "uc" and r["uid"] not in saved and len(saved) < 3:
            saved.append(r["uid"])
    send(chat, f"✅ Selected: {label(package)}\n💰 দাম: {price} TK\n\n🎮 এবার আপনার UID লিখুন"
               + (" অথবা আগের UID চাপুন" if saved else "") + "\n(বাতিল করতে: cancel)", bc,
         [[(f"🎮 {u}", f"u:{u}")] for u in saved] + [[("⬅️ Back", f"cat:{category(package)}")]])

def review(chat, user, bc):
    d = get_draft(user, chat)
    have = one("SELECT balance FROM users WHERE id=?", user)
    if category(d["package"]) == "uc":
        return review_uc(chat, user, d, have, bc)
    send(chat, f"""🔎 Review করুন, সব ঠিক আছে তো?
━━━━━━━━━━━━━━
📦 Package: {label(d['package'])}
🎮 UID: {d['uid']}
💰 দাম: {d['price']} TK
👛 Balance: {have} TK
🕘 {nice()}
━━━━━━━━━━━━━━
ঠিক থাকলে Order Now চাপুন
(অথবা লিখুন: ok / edit / cancel)""", bc,
         [[("✅ Order Now", "go")], [("✏️ UID বদলান", "ed"), ("❌ বাতিল", "cx")],
          [("⬅️ Back", f"cat:{category(d['package'])}")]])

def review_uc(chat, user, d, have, bc):
    price, name = d["price"], label(d["package"])
    back = [("⬅️ Back", "cat:uc"), ("❌ বাতিল", "cx")]
    if have >= price:
        return send(chat, f"🔎 {name}\n💰 দাম: {price} TK\n👛 Balance: {have} TK\n\nনিতে Buy Now চাপুন 👇",
                    bc, [[("✅ Buy Now", "go")], back])
    need = price - have
    db.execute("DELETE FROM payments WHERE user_id=? AND status IN ('Waiting','Trx')", (user,))
    db.execute("INSERT INTO payments (user_id, chat_id, bc_id, amount, date, package, price) VALUES (?,?,?,?,?,?,?)",
               (user, chat, bc, need, stamp(), d["package"], price))
    db.commit()
    send(chat, f"✅ {name} — {price} TK\n📲 Send Money করুন: {pay_amount(need)} TK (charge সহ)\n\n"
               f"{setting('payment')}\n\n📸 Payment করে Screenshot এই chat-এ দিন।", bc, [back])

def place_order(chat, user, package, uid, price, bc):
    have = one("SELECT balance FROM users WHERE id=?", user)
    change_balance(user, -price)
    i = db.execute("INSERT INTO orders (user_id, chat_id, bc_id, uid, package, date, price) VALUES (?,?,?,?,?,?,?)",
                   (user, chat, bc, uid, package, stamp(), price)).lastrowid
    db.execute("UPDATE orders SET cost=(SELECT cost FROM costs WHERE package=?) WHERE id=?", (package, i))
    db.commit()
    name = one("SELECT name FROM users WHERE id=?", user)
    uc = category(package) == "uc"
    send(OWNER_ID, f"🔔 New Order #{i} (টাকা কাটা হয়েছে)\n\n👤 {name} ({user})\n"
                   + ("" if uc else f"🎮 UID: {uid}\n")
                   + f"📦 {label(package)}\n💰 {price} TK\n🕘 {nice()}\n\n"
                   + (f"ncode {i} UC-CODE" if uc else f"nsuccess {i}\nncancel {i}"),
         buttons=[[("📤 UC দিন" if uc else "✅ Success", f"os:{i}"), ("❌ Cancel", f"oc:{i}")]], new=True)
    text = order_text("order", {"id": i, "uid": uid, "package": package})
    animate(chat, f"{text}\n\n💸 কাটা হয়েছে: {price} TK\n💰 বাকি: {have - price} TK\n🕘 {nice()}", bc)

def confirm(chat, user, bc):
    d = get_draft(user, chat)
    if not d or not d["uid"]:
        return send(chat, "⌛ Order-এর সময় শেষ। আবার শুরু করুন: nbuy", bc)
    if shop_closed():
        return send(chat, closed_text(), bc)
    price = get_price(d["package"])
    if price is None or price != d["price"]:
        send(chat, "⚠️ দাম বা Stock বদলেছে, আবার দেখে নিন।", bc)
        return select(chat, user, d["package"], bc, d["uid"])
    have = one("SELECT balance FROM users WHERE id=?", user)
    if have < price:
        need = price - have
        return send(chat, f"😊 আর {need} TK লাগবে।\n📲 পাঠান: {pay_amount(need)} TK (charge সহ)\n\n"
                          f"তারপর লিখুন: nadd {need}\nBalance যোগ হলে ok লিখুন।", bc)
    clear_draft(user, chat)
    drop_unpaid(user)
    place_order(chat, user, d["package"], d["uid"], price, bc)

def order_text(key, order):
    text = setting(key)
    if category(order["package"]) == "uc":
        text = "\n".join(line for line in text.split("\n") if "{uid}" not in line)
    values = {"id": order["id"], "uid": order["uid"], "package": label(order["package"])}
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text

def finish_order(order_id, status, code=""):
    order = db.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order:
        return "❌ Order not found."
    if order["status"] != "Pending":
        return "⚠️ Already processed."
    if status == "Success" and category(order["package"]) == "uc":
        return deliver_uc(order, code)
    if get_meta("await_code") == str(order_id):
        set_meta("await_code", "")
    db.execute("UPDATE orders SET status=?, done=? WHERE id=?", (status, stamp(), order_id))
    if status == "Cancelled":
        change_balance(order["user_id"], order["price"] or 0)
    db.commit()
    if status == "Success":
        pay_referrer(order["user_id"])
    text = order_text("success" if status == "Success" else "cancel", order)
    if status == "Cancelled":
        text += f"\n\n↩️ {order['price'] or 0} TK ফেরত দেওয়া হয়েছে।"
    text += f"\n💰 Balance: {one('SELECT balance FROM users WHERE id=?', order['user_id'])} TK"
    text += f"\n🛒 Order: {nice(order['date'])}\n🕘 Update: {nice()}"
    try:
        send(order["chat_id"], text, order["bc_id"])
    except Exception as e:
        return f"✅ #{order_id}: {status}\n⚠️ User-কে মেসেজ যায়নি ({type(e).__name__})"
    return f"✅ Order #{order_id}: {status}\n🕘 {nice()}"

def deliver_uc(order, code):
    i = order["id"]
    if not code:
        set_meta("await_code", i)
        return f"📤 Order #{i} ({label(order['package'])})\nএখন UC code লিখে পাঠান। বাদ দিতে: cancel"
    try:
        send(order["chat_id"],
             f"🎉 আপনার UC Delivery হয়ে গেছে!\n━━━━━━━━━━━━━━\n🆔 Order: #{i}\n📦 {label(order['package'])}\n\n"
             f"🎁 আপনার Code (চাপ দিলে Copy):\n{code}\n\n⚠️ Code কাউকে দেখাবেন না।\n━━━━━━━━━━━━━━\n"
             f"💎 TᴏᴘVᴇx-এর সাথে থাকার জন্য ধন্যবাদ ❤️\n🕘 {nice()}", order["bc_id"], code=code)
    except Exception as e:  # code না গেলে order Pending থাকবে
        return f"❌ Code যায়নি ({type(e).__name__})। আবার দিন: ncode {i} UC-CODE"
    db.execute("UPDATE orders SET status='Success', done=?, code=? WHERE id=?", (stamp(), code, i))
    db.commit()
    set_meta("await_code", "")
    pay_referrer(order["user_id"])
    return f"✅ Order #{i}: UC Delivery হয়েছে।"

def adjust_balance(uid, amount):
    row = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not row or row["balance"] + amount < 0:
        return "❌ User নেই বা balance যথেষ্ট না।"
    change_balance(uid, amount)
    db.commit()
    new = row["balance"] + amount
    try:
        send(uid, f"💰 আপনার Balance update হয়েছে\n\n🔁 পরিবর্তন: {amount:+d} TK\n✅ এখন: {new} TK\n🕘 {nice()}",
             row["bc_id"])
    except Exception:
        return f"✅ Balance: {new} TK\n⚠️ User-কে মেসেজ যায়নি।"
    return f"✅ Balance: {new} TK"

# ───── ADMIN ─────
PANEL = """👑 TᴏᴘVᴇx Aᴅᴍɪɴ Pᴀɴᴇʟ
━━━━━━━━━━━━━━━
🎁 OFFER
noffer আজ বিশেষ Offer! — note দিন
noffer off — note মুছুন
ndiscount uc80 70 — discount
ndiscount uc80 70 24 — ২৪ ঘণ্টার জন্য
ndiscount uc80 off — বন্ধ
noffersend — সবাইকে Offer পাঠান

💎 RATE
nprice uc80 75
naddprice uc60 60
ndelprice uc60
noff lv30 — সাময়িক বন্ধ
non lv30 — আবার চালু
nadjust +5 — সব দাম
nrates (নিচের লাইনে: package দাম)
nfee 1.25 — SM charge (0 = বন্ধ)

📦 ORDER
norders
nstats — বিক্রির হিসাব
nsuccess ID
ncancel ID
ncode ID UC-CODE

👥 USER (ID দিয়ে)
nusers
nuser USER_ID
nbal USER_ID 100
nrun USER_ID nrate — user-এর chat-এ command
nmsg USER_ID লেখা

⚙️ অন্যান্য
nshop off / nshop on
ncost uc80 70 — কেনা দাম (লাভের হিসাব)
nban USER_ID / nunban USER_ID
nrefbonus 10
nsettings, nview header, nset header লেখা, nreset header
npreview
ncalc 500
nbroadcast লেখা
nbackup
♻️ Restore: backup file-এর নিচের button চাপুন
(অথবা file-এ reply করে nrestore)"""

RUNNABLE = ("nrate", "nuc", "nshell", "npay", "nbalance", "nstatus", "nbuy", "norder", "nhelp", "noffer", "ncalc", "nadd", "nrefer")

def admin(text):
    command = text[1:]
    args = command.split()
    cmd = args[0].lower()

    if cmd == "panel":
        return PANEL
    if cmd == "code":
        parts = command.split(None, 2)
        if len(parts) != 3 or not parts[1].isdecimal():
            return "❌ Example: ncode 5 ABCD-1234"
        return finish_order(int(parts[1]), "Success", parts[2].strip())
    if cmd == "calc":
        return calc(command[4:])
    if cmd == "stats":
        return stats()
    if cmd == "shop":
        parts = command.split(None, 2)
        if len(parts) < 2 or parts[1].lower() not in ("on", "off"):
            return f"Shop এখন: {'বন্ধ' if shop_closed() else 'চালু'}\nnshop off অথবা nshop on"
        set_meta("shop", parts[1].lower())
        set_meta("shop_msg", parts[2] if len(parts) == 3 else "")
        return "🔴 Shop বন্ধ।" if shop_closed() else "🟢 Shop চালু।"
    if cmd == "cost":
        if len(args) != 3 or base_price(args[1].lower()) is None or not args[2].isdecimal() or len(args[2]) > 7:
            return "❌ Example: ncost uc80 70"
        db.execute("INSERT OR REPLACE INTO costs VALUES (?, ?)", (args[1].lower(), int(args[2])))
        db.commit()
        return f"✅ {label(args[1].lower())} কেনা দাম: {args[2]} TK"
    if cmd in ("ban", "unban"):
        if len(args) != 2 or not args[1].isdecimal() or int(args[1]) == OWNER_ID:
            return f"❌ Example: n{cmd} USER_ID"
        cur = db.execute("UPDATE users SET banned=? WHERE id=?", (int(cmd == "ban"), int(args[1])))
        db.commit()
        if not cur.rowcount:
            return "❌ User নেই।"
        return "🚫 Block হয়েছে।" if cmd == "ban" else "✅ Unblock হয়েছে।"
    if cmd == "refbonus":
        if len(args) != 2 or not args[1].isdecimal() or len(args[1]) > 4:
            return "❌ Example: nrefbonus 10"
        set_meta("ref_bonus", args[1])
        return f"✅ প্রতি Refer: {args[1]} TK"
    if cmd == "backup":
        backup()
        return "✅ Backup পাঠানো হলো।"
    if cmd == "broadcast":
        msg = command[len(args[0]):].strip()
        if not msg:
            return "❌ Example: nbroadcast আজ অফার আছে"
        return broadcast(f"📢 TᴏᴘVᴇx Nᴏᴛɪᴄᴇ\n━━━━━━━━━━━━━━\n\n{msg}\n\n💎 ধন্যবাদ, {{name}} ❤️\n🕘 {nice()}")
    if cmd == "offer":
        note = command[len(args[0]):].strip()
        if not note:
            return offer_text() or "এখন কোনো Offer নেই।\nExample: noffer আজ বিশেষ ছাড়!"
        set_meta("offer_note", "" if note.lower() == "off" else note)
        return "✅ Offer Note update হয়েছে।\nসবাইকে জানাতে: noffersend"
    if cmd == "offersend":
        if not offer_text():
            return "❌ আগে noffer বা ndiscount দিয়ে Offer দিন।"
        return broadcast(offer_text() + "\n\n🛒 Order করতে: nbuy")
    if cmd == "discount":
        p = args[1].lower() if len(args) > 1 else ""
        if base_price(p) is None:
            return "❌ Example: ndiscount uc80 70\nঅথবা ২৪ ঘণ্টা: ndiscount uc80 70 24"
        if len(args) == 3 and args[2].lower() == "off":
            db.execute("DELETE FROM offers WHERE package=?", (p,))
            db.commit()
            return f"✅ {label(p)} discount বন্ধ।"
        if len(args) not in (3, 4) or not all(a.isdecimal() and len(a) < 8 for a in args[2:]) \
                or not 0 < int(args[2]) < base_price(p):
            return f"❌ Discount দাম ১ থেকে {base_price(p) - 1} এর মধ্যে দিন।"
        until = time.time() + int(args[3]) * 3600 if len(args) == 4 else 0
        db.execute("INSERT OR REPLACE INTO offers VALUES (?,?,?)", (p, int(args[2]), until))
        db.commit()
        return f"🔥 {label(p)}: {base_price(p)} ➪ {args[2]} TK\nসবাইকে জানাতে: noffersend"
    if cmd in ("off", "on"):
        p = args[1].lower() if len(args) == 2 else ""
        if base_price(p) is None:
            return f"❌ Example: n{cmd} lv30"
        off = set(get_meta("off").split())
        off.add(p) if cmd == "off" else off.discard(p)
        set_meta("off", " ".join(sorted(off)))
        return f"✅ {label(p)} {'বন্ধ' if cmd == 'off' else 'চালু'}।"
    if cmd == "fee":
        if len(args) != 2 or not re.fullmatch(r"[0-9]{1,2}(\.[0-9]{1,2})?", args[1]):
            return "❌ Example: nfee 1.25"
        set_meta("fee", "0" if float(args[1]) == 0 else args[1])
        return f"✅ SM charge: {args[1]}%"
    if cmd == "users":
        rows = db.execute("SELECT * FROM users ORDER BY balance DESC LIMIT 25").fetchall()
        items = []
        for r in rows:
            orders = one("SELECT COUNT(*) FROM orders WHERE user_id=?", r["id"])
            items.append(f"👤 {(r['name'] or '')[:20]}\n🆔 {r['id']}\n💰 {r['balance']} TK | 📦 {orders} টি")
        head = (f"👥 মোট User: {one('SELECT COUNT(*) FROM users')}\n"
                f"💰 মোট Balance: {one('SELECT SUM(balance) FROM users')} TK\n━━━━━━━━━━━━━━\n")
        return head + ("\n\n".join(items) or "No users.") + "\n\nপুরো হিসাব: nuser USER_ID"
    if cmd == "user":
        if len(args) != 2 or not args[1].isdecimal():
            return "❌ Example: nuser USER_ID"
        return balance_card(int(args[1])) or "❌ User নেই।"
    if cmd == "bal":
        try:
            return adjust_balance(int(args[1]), int(args[2]))
        except (IndexError, ValueError):
            return "❌ Example: nbal USER_ID 100 (কমাতে -100)"
    if cmd in ("run", "msg"):
        parts = text.split(None, 2)
        if len(parts) < 3 or not parts[1].isdecimal():
            return f"❌ Example: n{cmd} USER_ID {'nrate' if cmd == 'run' else 'লেখা'}"
        u = db.execute("SELECT * FROM users WHERE id=?", (int(parts[1]),)).fetchone()
        if not u:
            return "❌ User নেই।"
        if cmd == "msg":
            send(u["id"], parts[2], u["bc_id"])
        elif parts[2].split()[0].lower() in RUNNABLE:
            run_command(u["id"], u["id"], parts[2], u["bc_id"])
        else:
            return "❌ চলবে: " + ", ".join(RUNNABLE)
        return f"✅ {u['name']}-এর chat-এ পাঠানো হলো।"
    if cmd == "settings":
        return "✏️ Edit option:\n\n" + "\n".join(DEFAULTS) + "\n\nদেখতে: nview header"
    if cmd in ("view", "reset"):
        if len(args) != 2 or args[1].lower() not in DEFAULTS:
            return f"❌ Example: n{cmd} header"
        key = args[1].lower()
        if cmd == "view":
            return f"nset {key} {setting(key)}"
        set_meta(key, DEFAULTS[key])
        return "✅ Reset done."
    if cmd == "set":
        parts = command.split(None, 2)
        if len(parts) < 3 or parts[1].lower() not in DEFAULTS:
            return "❌ Example: nset header TopUp List"
        set_meta(parts[1].lower(), parts[2])
        return "✅ Updated."
    if cmd == "preview":
        return "\n\n".join(rate_list(c) for c in CATS)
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
            return "❌ Example:\nnrates\n25 26\nuc80 77"
        db.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?)", items)
        db.commit()
        return f"✅ {len(items)} টি দাম update হয়েছে।"
    if cmd == "adjust":
        try:
            amount = int(args[1])
        except (IndexError, ValueError):
            return "❌ Example: nadjust +5"
        if one("SELECT MIN(price) FROM prices") + amount <= 0:
            return "❌ দাম ০ বা তার কম হয়ে যাবে।"
        db.execute("UPDATE prices SET price = price + ?", (amount,))
        db.commit()
        return "✅ সব দাম update হয়েছে। দেখতে: npreview"
    if cmd in ("price", "addprice"):
        if len(args) != 3 or not args[1].isalnum() or not args[2].isdecimal() or int(args[2]) <= 0:
            return f"❌ Example: n{cmd} uc80 77"
        package = args[1].lower()
        if cmd == "price" and base_price(package) is None:
            return "❌ Package not found."
        db.execute("INSERT OR REPLACE INTO prices VALUES (?, ?)", (package, int(args[2])))
        db.commit()
        return f"✅ {label(package)} ➪ {args[2]} TK"
    if cmd == "delprice":
        if len(args) != 2:
            return "❌ Example: ndelprice 610"
        cur = db.execute("DELETE FROM prices WHERE package=?", (args[1].lower(),))
        db.execute("DELETE FROM offers WHERE package=?", (args[1].lower(),))
        db.commit()
        return "🗑 Deleted." if cur.rowcount else "❌ Package not found."
    if cmd in ("success", "cancel"):
        if len(args) != 2 or not args[1].isdecimal():
            return f"❌ Example: n{cmd} 1"
        return finish_order(int(args[1]), "Success" if cmd == "success" else "Cancelled")
    if cmd == "orders":
        rows = db.execute("SELECT * FROM orders WHERE status='Pending' ORDER BY id DESC LIMIT 20").fetchall()
        return "\n\n".join(
            f"#{r['id']} | {label(r['package'])} | {r['price']} TK\n"
            + ("" if category(r["package"]) == "uc" else f"🎮 {r['uid']}\n")
            + f"🕘 {nice(r['date'])}\nnsuccess {r['id']}" for r in rows) or "📦 No pending orders."
    return None

# ───── BACKUP / BROADCAST ─────
def restore_buttons(confirm_step=False):
    if confirm_step:
        row = [{"text": "✅ হ্যাঁ, Restore", "callback_data": "rsyes"},
               {"text": "❌ না", "callback_data": "rsno"}]
    else:
        row = [{"text": "♻️ Restore", "callback_data": "rs"}]
    return {"inline_keyboard": [row]}

def backup():
    set_meta("last_backup", time.time())
    copy = sqlite3.connect("backup.db")
    db.backup(copy)
    copy.close()
    with open("backup.db", "rb") as f:
        r = requests.post(API + "sendDocument", timeout=60,
                          data={"chat_id": OWNER_ID, "caption": f"🗄 Backup {nice()}",
                                "reply_markup": json.dumps(restore_buttons())},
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
        # খালি backup দিয়ে আসল data যেন মুছে না যায়
        if not src.execute("SELECT 1 FROM users LIMIT 1").fetchone() and one("SELECT COUNT(*) FROM users"):
            raise ValueError("এই backup-এ কোনো User নেই, তাই Restore করা হয়নি।")
        db.commit()
        src.backup(db)
    finally:
        src.close()
    migrate()

def do_restore(document):
    if not document:
        return send(OWNER_ID, "❌ Backup file পাওয়া যায়নি।\n\ntopvex_backup.db file-টার উপর reply করে লিখুন: nrestore\n"
                              "(\"Backup পাঠানো হলো\" লেখায় reply করলে হবে না)")
    try:
        restore(document["file_id"])
    except ValueError as e:
        return send(OWNER_ID, f"❌ {e}")
    except Exception as e:
        db.rollback()
        log.error("Restore failed: %s", str(e).replace(BOT_TOKEN, "***"))
        return send(OWNER_ID, f"❌ Restore হয়নি ({type(e).__name__})। সঠিক backup file দিন।")
    send(OWNER_ID, f"✅ Data restore হয়েছে।\n\n👥 User: {one('SELECT COUNT(*) FROM users')}\n"
                   f"📦 Order: {one('SELECT COUNT(*) FROM orders')}\n"
                   f"👛 মোট Balance: {one('SELECT SUM(balance) FROM users')} TK")
    announce()

def broadcast(msg):
    targets = [(r["id"], r["bc_id"], r["name"]) for r in db.execute("SELECT * FROM users")]
    targets += [(r["id"], None, None) for r in db.execute("SELECT * FROM grps")]
    sent = 0
    for chat, bc, name in targets:
        try:
            send(chat, msg.replace("{name}", name or "প্রিয় সদস্য"), bc)
            sent += 1
        except Exception:
            pass
        time.sleep(0.05)
    return f"📢 পাঠানো হয়েছে: {sent}/{len(targets)}"

def announce():
    if get_meta("version") == VERSION or not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        return
    set_meta("version", VERSION)
    send(OWNER_ID, broadcast(NEWS))

# ───── USER ─────
COMMANDS = ("nstart", "/start", "nhelp", "/help", "nrate", "nuc", "nshell", "nbuy", "noffer", "ncalc",
            "npay", "nbalance", "nadd", "nstatus", "norder", "nrefer")

def run_command(chat, user, text, bc=None):
    """একটা customer command চালায়। উত্তর যায় chat-এ, হিসাব হয় user-এর।"""
    args = text.split()
    cmd = args[0].lower().split("@")[0]
    if cmd.startswith("/n"):
        cmd = cmd[1:]
    if cmd == "nrefer":
        return send(chat, set_referrer(user, args[1]) if len(args) > 1 else refer_card(user), bc)
    if cmd == "nstart" or cmd == "/start":
        if len(args) > 1 and args[1].startswith("ref_"):
            send(chat, set_referrer(user, args[1][4:]), bc)
        send(chat, setting("start_text"), bc)
    elif cmd in ("nhelp", "/help"):
        send(chat, setting("help_text"), bc)
    elif cmd in ("nrate", "nuc", "nshell"):
        send(chat, rate_list({"nrate": "diamond", "nuc": "uc", "nshell": "shell"}[cmd]), bc)
    elif cmd == "noffer":
        send(chat, offer_text() or "😊 এখন কোনো Offer নেই।", bc)
    elif cmd == "npay":
        send(chat, f"{setting('payment')}\n\n☞ SM Payment +{get_meta('fee', '1.25')}% সহ পাঠান\nহিসাব: ncalc 500", bc)
    elif cmd == "ncalc":
        send(chat, calc(" ".join(args[1:]), user), bc)
    elif cmd == "nbalance":
        send(chat, (balance_card(user) or "❌ User নেই।") + "\n\n➕ টাকা যোগ করতে: nadd 500", bc)
    elif cmd == "nadd":
        if len(args) != 2 or not args[1].isdecimal() or len(args[1]) > 6 or not 0 < int(args[1]) <= 100000:
            return send(chat, "😊 কত Balance যোগ করবেন সংখ্যায় লিখুন।\nযেমন: nadd 500", bc)
        amount = int(args[1])
        db.execute("DELETE FROM payments WHERE user_id=? AND status IN ('Waiting','Trx')", (user,))
        db.execute("INSERT INTO payments (user_id, chat_id, bc_id, amount, date) VALUES (?,?,?,?,?)",
                   (user, chat, bc, amount, stamp()))
        db.commit()
        send(chat, f"💰 যোগ হবে: {amount} TK\n📲 Send Money করুন: {pay_amount(amount)} TK (charge সহ)\n\n"
                   f"📸 তারপর Screenshot এই chat-এ দিন।\nনাম্বার দেখতে: npay", bc)
    elif cmd == "nstatus":
        rows = db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (user,)).fetchall()
        send(chat, "\n\n".join(f"{ICONS.get(r['status'], '•')} #{r['id']} | {label(r['package'])} | {r['status']}\n"
                               f"🕘 {nice(r['done'] or r['date'])}"
                               + (f"\n🎁 {r['code']}" if r["code"] and chat == user else "") for r in rows)
             or "📦 এখনো কোনো অর্ডার নেই।\nOrder করতে: nbuy", bc)
    elif cmd in ("nbuy", "norder"):
        if len(args) == 1:
            show_menu(chat, bc)
        elif len(args) == 2:
            select(chat, user, args[1].lower(), bc)
        elif len(args) == 3 and re.fullmatch(r"[0-9]{5,15}", args[1]):  # norder UID Package
            select(chat, user, args[2].lower(), bc, args[1])
        else:
            send(chat, "😊 লিখুন: nbuy", bc)

def register(user, name, chat, private, bc):
    db.execute("INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)", (user, name))
    if private:
        db.execute("UPDATE users SET bc_id=?, name=? WHERE id=?", (bc, name, user))
    else:
        db.execute("INSERT OR IGNORE INTO grps VALUES (?)", (chat,))
    db.commit()

def submit_payment(chat, name, user, pay, trx, bc):
    if db.execute("SELECT 1 FROM payments WHERE trx=? AND status IN ('Pending','Approved')", (trx,)).fetchone():
        return send(chat, "😔 এই TrxID আগে ব্যবহার হয়েছে। সঠিক TrxID দিন।", bc)
    i = pay["id"]
    product = f"📦 {label(pay['package'])} (Approve দিলে order হবে)\n" if pay["package"] else ""
    if pay["package"]:
        clear_draft(user, chat)
    api("sendPhoto", chat_id=OWNER_ID, photo=pay["file_id"],
        caption=f"💳 Payment #{i}\n👤 {name} ({user})\n🧾 TrxID: {trx}\n💰 যোগ হবে: {pay['amount']} TK\n"
                f"📲 আসার কথা: {pay_amount(pay['amount'])} TK\n{product}🕘 {nice()}\n\n"
                f"⚠️ বিকাশে TrxID ও টাকা মিলিয়ে Approve দিন।",
        reply_markup={"inline_keyboard": [[{"text": "✅ Approve", "callback_data": f"ok:{i}"},
                                           {"text": "❌ Reject", "callback_data": f"no:{i}"}]]})
    db.execute("UPDATE payments SET status='Pending', trx=?, date=?, reminded=0 WHERE id=?", (trx, stamp(), i))
    db.commit()
    animate(chat, f"✅ ধন্যবাদ {name}! 🐸\n\n💰 {pay['amount']} TK\n🧾 {trx}\n⏳ Admin check করছে\n🕘 {nice()}", bc)

def customer(m, bc=None):
    chat, user = m["chat"]["id"], m["from"]["id"]
    name = m["from"].get("first_name", "")
    register(user, name, chat, m["chat"]["type"] == "private", bc)

    if banned(user):
        return
    if m.get("photo"):
        pay = db.execute("SELECT * FROM payments WHERE user_id=? AND chat_id=? AND status='Waiting'",
                         (user, chat)).fetchone()
        if not pay:
            return
        photo = m["photo"][-1]
        if db.execute("SELECT 1 FROM payments WHERE photo=?", (photo["file_unique_id"],)).fetchone():
            return send(chat, f"😔 {name}, এই Screenshot আগে ব্যবহার হয়েছে।\nনতুন Screenshot দিন।", bc)
        db.execute("UPDATE payments SET status='Trx', photo=?, file_id=? WHERE id=?",
                   (photo["file_unique_id"], photo["file_id"], pay["id"]))
        db.commit()
        return send(chat, "✅ Screenshot পেয়েছি।\n\n🧾 এবার পেমেন্টের TrxID লিখুন\nযেমন: 9AB7CD12EF", bc)

    text = m.get("text", "").strip()
    if not text:
        return
    pay = db.execute("SELECT * FROM payments WHERE user_id=? AND chat_id=? AND status='Trx'",
                     (user, chat)).fetchone()
    trx = text.upper()
    if pay and re.fullmatch(r"(?=.*[0-9])(?=.*[A-Z])[A-Z0-9]{8,12}", trx):
        return submit_payment(chat, name, user, pay, trx, bc)
    draft = get_draft(user, chat)
    if draft:  # order চলাকালীন উত্তর
        word = text.lower()
        if word == "cancel":
            clear_draft(user, chat)
            drop_unpaid(user)
            return send(chat, "❌ Order বাতিল।", bc)
        if re.fullmatch(r"[0-9]{5,15}", text) and category(draft["package"]) != "uc":
            return select(chat, user, draft["package"], bc, text)
        if draft["uid"] and word == "ok":
            return confirm(chat, user, bc)
        if draft["uid"] and word == "edit":
            return select(chat, user, draft["package"], bc)

    cmd = text.split()[0].lower().split("@")[0]
    if cmd.startswith("/n"):
        cmd = cmd[1:]
    if cmd not in COMMANDS:
        return
    if not one("SELECT greeted FROM users WHERE id=?", user):
        db.execute("UPDATE users SET greeted=1 WHERE id=?", (user,))
        db.commit()
        animate(chat, setting("welcome"), bc)
    run_command(chat, user, text, bc)

def owner_in_inbox(m, bc):
    """User-এর inbox-এ আপনি command দিলে ওই user-এর জন্য চলবে।"""
    text, chat = m.get("text", "").strip(), m["chat"]["id"]
    args = text.split()
    if not args:
        return
    cmd = args[0].lower()
    register(chat, m["chat"].get("first_name", ""), chat, True, bc)
    draft = get_draft(chat, chat)
    if draft and re.fullmatch(r"[0-9]{5,15}", text) and category(draft["package"]) != "uc":  # আপনি UID লিখলে
        select(chat, chat, draft["package"], bc, text)
    elif draft and cmd == "nok":  # শুধু "ok" লিখলে order হবে না
        confirm(chat, chat, bc)
    elif draft and cmd == "cancel":
        clear_draft(chat, chat)
        drop_unpaid(chat)
        send(chat, "❌ Order বাতিল।", bc)
    elif cmd == "nbal" and len(args) == 2 and re.fullmatch(r"[+-]?[0-9]{1,7}", args[1]):
        send(OWNER_ID, adjust_balance(chat, int(args[1])))
    elif cmd in ("nsuccess", "ncancel") and len(args) == 2 and args[1].isdecimal():
        send(OWNER_ID, finish_order(int(args[1]), "Success" if cmd == "nsuccess" else "Cancelled"))
    elif cmd in RUNNABLE:
        run_command(chat, chat, text, bc)

def button(q):
    global clicked
    clicked = None
    try:
        press(q)
    finally:
        clicked = None

def press(q):
    global clicked
    user, data = q["from"]["id"], q.get("data", "")
    msg = q.get("message") or {}
    chat = msg.get("chat", {}).get("id", user)
    bc = msg.get("business_connection_id")
    action, _, value = data.partition(":")

    def answer(text=""):
        api("answerCallbackQuery", callback_query_id=q["id"], text=text)

    if action in ("menu", "cat", "p", "go", "ed", "cx", "u"):  # customer button
        answer()
        name = q["from"].get("first_name", "")
        if bc and user != chat:  # আপনি user-এর inbox-এ button চাপলে ওই user-এর হয়ে কাজ হবে
            if user != OWNER_ID:
                return
            user, name = chat, msg["chat"].get("first_name", "")
        register(user, name, chat, chat == user, bc)
        if banned(user):
            return
        if msg.get("message_id"):
            clicked = (chat, msg["message_id"])
        if action in ("menu", "cat", "cx"):  # Back / বাতিল
            clear_draft(user, chat)
            drop_unpaid(user)
        if action == "menu":
            return show_menu(chat, bc)
        if action == "cx":
            return send(chat, "❌ Order বাতিল।", bc, [[("⬅️ Back", "menu")]])
        if action == "cat" and value in CATS:
            return show_products(chat, value, bc)
        if action == "p":
            return select(chat, user, value, bc)
        draft = get_draft(user, chat)
        if not draft:
            return send(chat, "⌛ Order-এর সময় শেষ। আবার শুরু করুন: nbuy", bc)
        if action == "u":
            return select(chat, user, draft["package"], bc, value)
        if action == "go":
            return confirm(chat, user, bc)
        return select(chat, user, draft["package"], bc)

    if user != OWNER_ID:
        return answer()
    if action in ("rs", "rsyes", "rsno"):  # backup file-এর Restore button
        answer()
        api("editMessageReplyMarkup", chat_id=chat, message_id=msg["message_id"],
            reply_markup=restore_buttons(action == "rs"))
        if action == "rs":
            return send(OWNER_ID, "⚠️ এই backup-এর পরের সব data মুছে যাবে।\nনিশ্চিত হলে file-এর নিচে \"হ্যাঁ, Restore\" চাপুন।")
        if action == "rsyes":
            do_restore(msg.get("document"))
        return
    if action in ("os", "oc"):
        result = finish_order(int(value), "Success" if action == "os" else "Cancelled")
        answer()
        return send(OWNER_ID, result)
    status = "Approved" if action == "ok" else "Rejected"
    cur = db.execute("UPDATE payments SET status=? WHERE id=? AND status='Pending'", (status, int(value)))
    if not cur.rowcount:
        db.commit()
        return answer("Already processed")
    pay = db.execute("SELECT * FROM payments WHERE id=?", (int(value),)).fetchone()
    if action == "ok":
        change_balance(pay["user_id"], pay["amount"])
    db.commit()
    answer(status)
    balance = one("SELECT balance FROM users WHERE id=?", pay["user_id"])
    text = (f"🎉 {pay['amount']} TK যোগ হয়েছে\n💰 Balance: {balance} TK\n\n🛒 Order করতে: nbuy"
            if action == "ok" else
            f"😔 {pay['amount']} TK-এর Payment approve হয়নি।\nভুল হলে Admin: @Noman_Khan10")
    try:
        package = pay["package"]
        if action == "ok" and package and get_price(package) == pay["price"] and balance >= pay["price"]:
            place_order(pay["chat_id"], pay["user_id"], package, "-", pay["price"], pay["bc_id"])  # UC order
        else:
            send(pay["chat_id"], f"{text}\n🕘 {nice()}", pay["bc_id"])
    except Exception:
        send(OWNER_ID, f"⚠️ User {pay['user_id']}-কে মেসেজ যায়নি।")
    send(OWNER_ID, f"Payment #{value}: {status}\n🕘 {nice()}")

def handle(update):
    if "callback_query" in update:
        return button(update["callback_query"])
    m = update.get("business_message")
    if m:
        sender, chat = m.get("from", {}).get("id"), m["chat"]["id"]
        if m.get("sender_business_bot") or chat == OWNER_ID or sender not in (chat, OWNER_ID):
            return
        bc = m["business_connection_id"]
        if api("getBusinessConnection", business_connection_id=bc)["user"]["id"] == OWNER_ID:
            (customer if sender == chat else owner_in_inbox)(m, bc)
        return

    m = update.get("message")
    if not m or "from" not in m:
        return
    if m.get("sender_chat", {}).get("id") == m["chat"]["id"]:  # anonymous group admin
        cmd = m.get("text", "").strip().lower().split("@")[0].lstrip("/")
        if cmd in ("nrate", "nuc", "nshell", "npay", "noffer"):
            run_command(m["chat"]["id"], 0, cmd)
        return
    if m["from"].get("is_bot"):
        return
    user, text = m["from"]["id"], m.get("text", "").strip()
    private = m["chat"]["type"] == "private"
    if not OWNER_ID:
        if private:
            send(user, f"আপনার ID: {user}\nএটা OWNER_ID-তে বসান।")
    elif private and user == OWNER_ID:
        if (m.get("caption") or text).strip().lower() in ("nrestore", "/nrestore"):
            # caption সহ file, অথবা backup file-এ reply
            do_restore(m.get("document") or m.get("reply_to_message", {}).get("document"))
        elif text == "/start":
            send(user, PANEL)
        elif text and get_meta("await_code") and not re.match(r"n[a-z]+(\s|$)", text.lower()):
            if text.lower() == "cancel":
                set_meta("await_code", "")
                send(user, "বাদ দেওয়া হলো। Order Pending আছে।")
            else:  # UC code
                send(user, finish_order(int(get_meta("await_code")), "Success", text))
        elif len(text) > 1 and text[0].lower() == "n" and text[1].isalpha():
            answer = admin(text)
            if answer:
                for start in range(0, len(answer), 4000):  # লম্বা হলে ভাগ করে
                    send(user, answer[start:start + 4000])
    else:
        customer(m)

def main():
    me = api("getMe")
    log.info("TOPVEX BOT ONLINE: @%s", me["username"])
    if OWNER_ID and not me.get("can_read_all_group_messages"):
        try:
            send(OWNER_ID, "⚠️ Group-এ command কাজ করবে না!\n\n@BotFather → /setprivacy → bot → Disable\n"
                           "তারপর bot-কে group থেকে remove করে আবার add করুন।")
        except Exception as e:
            log.warning("Privacy notice failed: %s", type(e).__name__)
    set_meta("bot_username", me["username"])
    started = False
    offset = 0
    while True:
        try:
            if OWNER_ID and not started:
                started = True
                if not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                    send(OWNER_ID, "ℹ️ User data খালি। backup থাকলে caption nrestore দিয়ে পাঠান।")
                else:
                    announce()
            if OWNER_ID:
                remind()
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
