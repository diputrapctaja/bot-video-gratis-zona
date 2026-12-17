import os
import asyncio
import pymongo
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

# --- FIX FATAL UNTUK PYROGRAM DI PYTHON 3.14 (RENDER) ---
_main_loop = asyncio.new_event_loop()
asyncio.set_event_loop(_main_loop)

def _safe_get_event_loop():
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return _main_loop

asyncio.get_event_loop = _safe_get_event_loop
# --------------------------------------------------------

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# --- SERVER PENGECOH UNTUK RENDER & CRON-JOB ---
class DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain; charset=utf-8')
        self.end_headers()
        self.wfile.write(b"OK")

    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/plain; charset=utf-8')
        self.end_headers()

    def log_message(self, format, *args):
        return

def run_dummy_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), DummyHandler)
    server.serve_forever()

threading.Thread(target=run_dummy_server, daemon=True).start()
# ------------------------------------------------

# --- SETUP DATABASE ONLINE (MONGODB) ---
MONGO_URL = "mongodb+srv://liuexanshi_db_user:OX70bqonK16GD4B2@liuxanshi.zarchpm.mongodb.net/?appName=liuxanshi"
db_client = pymongo.MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
db = db_client["Database_Video_Bot"]
videos_col = db["videos"]
pending_users_col = db["pending_users"]
users_col = db["users"]

# --- DATA KONFIGURASI BOT ---
API_ID = 21076602
API_HASH = "f86a45c2640304602be7c8204618e57f"
BOT_TOKEN = "8763436838:AAHcMhvX9SuI2_wQ7Sg51nOCRIAxzoQNJtE"
ADMIN_USERNAME = "zonanyamanvip"
WEBSITE_URL = "https://zonanyaman.web.id/filmku/movie.php?slug=30-koleksi-agay-ft-berondong-ganteng-0e683"
ADMIN_ID = 8658916296

# --- DAFTAR GRUP ---
REQUIRED_GROUPS = [
    {"id": -1004430334238, "link": "https://t.me/+s8EQsG6Gke9hMzQ1", "name": "Grup 1"},
    {"id": -1004341181143, "link": "https://t.me/+fnNxlt3bSJIxNjA9", "name": "Grup 2"},
    {"id": -1004332620052, "link": "https://t.me/+Syq6cn9VonsyYjk9", "name": "Grup 3"},
    {"id": -1003955340377, "link": "https://t.me/+3sCKQI_813gwOTA1", "name": "Grup 4"},
    {"id": -1003998222702, "link": "https://t.me/+h9ddDZJ2Nx00M2Y1", "name": "Grup 5"},
    {"id": -1003878140032, "link": "https://t.me/+Bm_FgV3H-kY3YzM1", "name": "Asupan 1"},
    {"id": -1004432253640, "link": "https://t.me/+q4CG8NiZWZQ1ZjM1", "name": "Asupan 2"},
    {"id": -1004362725560, "link": "https://t.me/+KJIjZs4JsxdiYTY1", "name": "VGK"}
]

app = Client(
    "video_sharing_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    in_memory=True
)

# --- FUNGSI KIRIM VIDEO ---
async def send_video_to_user(client, user, file_code):
    data = videos_col.find_one({"code": file_code})
    
    lang = user.language_code
    is_indo = True if not lang else (lang.lower() in ["id", "ms"])
    
    if data:
        file_ids = data.get("file_ids", [])
        if not file_ids and "file_id" in data:
            file_ids = [data["file_id"]]
            
        if not file_ids:
            pesan_kosong = "❌ Video kosong." if is_indo else "❌ Video is empty."
            await client.send_message(user.id, pesan_kosong)
            return

        nama = user.username if user.username else user.first_name
        if not user.username and user.last_name:
            nama += f" {user.last_name}"
            
        if is_indo:
            caption_text = (
                f"Hi {nama},\n\n"
                f"Silahkan tonton videonya.\nKamu saat ini adalah member gratisan.\n"
                f"Jika mau video bokep full durasi, ribuan video lainnya, terbaru dan update, serta dapat 6 grup vip, silahkan chat admin dibawah👇"
            )
            btn_admin = "💬 Chat Admin VIP"
            btn_nonton = "🌐 Tonton Full durasi (57:17) menit"
            pesan_vip = "Halo Admin VIP, saya dari grup, serius mau gabung VIP, gimana caranya?"
        else:
            caption_text = (
                f"Hi {nama},\n\n"
                f"Please enjoy the video.\nYou are currently a free member.\n"
                f"If you want full-duration videos, thousands of other latest updates, and access to 6 VIP groups, please chat with the admin below👇"
            )
            btn_admin = "💬 Chat VIP Admin"
            btn_nonton = "🌐 Watch Full Duration (57:17) mins"
            pesan_vip = "Hello VIP Admin, I'm from the group, seriously want to join VIP, how do I do it?"
            
        vip_url = f"https://t.me/zonanyamanvip?text={pesan_vip.replace(' ', '%20')}"

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(btn_admin, url=vip_url)],
            [InlineKeyboardButton(btn_nonton, url=WEBSITE_URL)]
        ])
        
        for fid in file_ids:
            await client.send_video(
                chat_id=user.id,
                video=fid,
                caption=caption_text,
                reply_markup=keyboard,
                protect_content=True
            )
    else:
        pesan_gagal = "❌ Maaf sayang, videonya tidak ditemukan atau link sudah kedaluwarsa." if is_indo else "❌ Sorry dear, the video was not found or the link has expired."
        await client.send_message(user.id, pesan_gagal)

# --- HANDLER TOMBOL START ---
@app.on_message(filters.command("start") & filters.private)
async def start_handler(client, message):
    user_id = message.from_user.id
    user_data = message.from_user
    
    users_col.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id, "username": user_data.username, "first_name": user_data.first_name, "status": "active"}},
        upsert=True
    )
    
    lang = user_data.language_code
    is_indo = True if not lang else (lang.lower() in ["id", "ms"])
    
    if len(message.command) < 2:
        pesan_start = "Halo sayangku! Silakan gunakan link video yang dibagikan admin di grup ya untuk mulai menonton video." if is_indo else "Hello dear! Please use the video link shared by the admin in the group to start watching the video."
        await message.reply_text(pesan_start)
        return

    file_code = message.command[1]
    pending_users_col.update_one({"user_id": user_id}, {"$set": {"code": file_code}}, upsert=True)

    if user_data.username:
        display_name = f"@{user_data.username}"
    else:
        display_name = user_data.first_name
        if user_data.last_name:
            display_name += f" {user_data.last_name}"
        if not display_name:
            display_name = "Pengguna" if is_indo else "User"

    keyboard_buttons = []
    row = []
    for grp in REQUIRED_GROUPS:
        btn_text = f"📢 Gabung {grp['name']}" if is_indo else f"📢 Join {grp['name']}"
        row.append(InlineKeyboardButton(btn_text, url=grp['link']))
        
        if len(row) == 2:
            keyboard_buttons.append(row)
            row = []
            
    if row:
        keyboard_buttons.append(row)
    
    btn_coba_lagi = "🔄 Coba Lagi" if is_indo else "🔄 Try Again"
    keyboard_buttons.append([InlineKeyboardButton(btn_coba_lagi, callback_data=f"cek_{file_code}")])

    if is_indo:
        text_pesan = (
            f"Halo {display_name}!\n\n"
            f"⚠️ **SISTEM MENDETEKSI KAMU BELUM BERGABUNG!** ⚠️\n"
            f"Kamu **WAJIB** masuk ke grup di bawah ini sekarang juga sebelum bisa memutar video. Sistem kami akan memverifikasi keanggotaanmu secara ketat.\n\n"
            f"Jika sudah benar-benar bergabung ke semuanya, silakan klik tombol **Coba Lagi** di bawah ini untuk membuka akses."
        )
    else:
        text_pesan = (
            f"Hello {display_name}!\n\n"
            f"⚠️ **SYSTEM DETECTS YOU HAVEN'T JOINED!** ⚠️\n"
            f"You are **STRICTLY REQUIRED** to join all groups below right now before you can play the video. Our system will verify your membership.\n\n"
            f"Once you have successfully joined all of them, please click the **Try Again** button below to unlock access."
        )

    await message.reply_text(
        text_pesan,
        reply_markup=InlineKeyboardMarkup(keyboard_buttons)
    )

# --- HANDLER TOMBOL COBA LAGI ---
@app.on_callback_query(filters.regex(r"^cek_"))
async def cek_status_handler(client, callback_query):
    file_code = callback_query.data.split("_")[1]
    user_id = callback_query.from_user.id
    
    lang = callback_query.from_user.language_code
    is_indo = True if not lang else (lang.lower() in ["id", "ms"])

    pesan_sukses = "✅ Berhasil Diverifikasi! Video sedang dikirim..." if is_indo else "✅ Verification Successful! Sending video..."
    await callback_query.answer(pesan_sukses, show_alert=False)
    
    try:
        await callback_query.message.delete()
    except Exception:
        pass
        
    await send_video_to_user(client, callback_query.from_user, file_code)
    pending_users_col.delete_one({"user_id": user_id})

# --- HANDLER UNTUK ADMIN TAMBAH VIDEO ---
@app.on_message(filters.command("add") & filters.private)
async def add_video_handler(client, message):
    if message.from_user.id != ADMIN_ID:
        await message.reply_text("❌ Akses ditolak!")
        return

    if not message.reply_to_message or not message.reply_to_message.video:
        await message.reply_text("Balas (reply) video yang ingin didaftarkan dengan perintah `/add kode_unik`")
        return

    if len(message.command) < 2:
        await message.reply_text("Format salah! Gunakan: `/add kode`")
        return

    file_code = message.command[1]
    video_obj = message.reply_to_message.video
    file_id = video_obj.file_id

    videos_col.update_one({"code": file_code}, {"$addToSet": {"file_ids": file_id}}, upsert=True)

    await message.reply_text(f"✅ Video berhasil ditambahkan/ditumpuk ke kode: `{file_code}`\n🔗 Link: `https://t.me/{client.me.username}?start={file_code}`")

# --- HANDLER BROADCAST /PESAN DENGAN JEDA 30 DETIK & ESTIMASI WAKTU ---
@app.on_message(filters.command("pesan") & filters.private)
async def broadcast_handler(client, message):
    if message.from_user.id != ADMIN_ID:
        await message.reply_text("❌ Akses ditolak!")
        return

    all_users = list(users_col.find({"status": {"$ne": "inactive"}}))
    if not all_users:
        await message.reply_text("❌ Belum ada pengguna aktif yang terdaftar di database bot.")
        return

    total_users = len(all_users)
    delay_per_user = 30
    
    total_seconds = total_users * delay_per_user
    start_time = datetime.now()
    estimated_finish_time = start_time + timedelta(seconds=total_seconds)
    
    start_str = start_time.strftime('%H:%M:%S')
    finish_str = estimated_finish_time.strftime('%H:%M:%S')

    status_msg = await message.reply_text(
        f"🚀 **Memulai Broadcast...**\n\n"
        f"👥 Total Target Aktif: `{total_users}` orang\n"
        f"⏱️ Jeda per Orang: `{delay_per_user} detik`\n"
        f"🕒 Waktu Mulai: `{start_str}`\n"
        f"🏁 Estimasi Selesai: `{finish_str}`\n\n"
        f"⏳ Sedang memproses..."
    )
    
    success = 0
    failed = 0
    
    for index, user in enumerate(all_users, start=1):
        uid = user.get("user_id")
        uname = user.get("username") or user.get("first_name") or str(uid)
        
        try:
            if message.reply_to_message:
                await client.copy_message(
                    chat_id=uid,
                    from_chat_id=message.chat.id,
                    message_id=message.reply_to_message.id
                )
            else:
                text_to_send = message.text.replace("/pesan", "", 1).strip()
                if text_to_send:
                    await client.send_message(chat_id=uid, text=text_to_send)
                else:
                    await client.copy_message(
                        chat_id=uid,
                        from_chat_id=message.chat.id,
                        message_id=message.id
                    )
            success += 1
        except Exception:
            failed += 1
            users_col.update_one({"user_id": uid}, {"$set": {"status": "inactive"}})

        try:
            sisa_user = total_users - index
            sisa_detik = sisa_user * delay_per_user
            current_eta = (datetime.now() + timedelta(seconds=sisa_detik)).strftime('%H:%M:%S')
            
            await status_msg.edit_text(
                f"🚀 **Sedang Berjalan Broadcast...**\n\n"
                f"📊 Progress: `{index} / {total_users}` orang\n"
                f"👤 Mengirim ke: `{uname}`\n"
                f"🏁 Estimasi Selesai: `{current_eta}`\n\n"
                f"✅ Berhasil: `{success}` | ❌ Gagal (Di-blacklist): `{failed}`"
            )
        except Exception:
            pass

        if index < total_users:
            await asyncio.sleep(delay_per_user)

    await status_msg.edit_text(
        f"✅ **Broadcast Selesai Sepenuhnya!**\n\n"
        f"👥 Total Target: `{total_users}`\n"
        f"✅ Sukses Terkirim: `{success}`\n"
        f"❌ Gagal & Masuk Blacklist: `{failed}`\n"
        f"🕒 Waktu Selesai: `{datetime.now().strftime('%H:%M:%S')}`"
    )

print("Bot Video Utama Berjalan Normal...")
app.run()
