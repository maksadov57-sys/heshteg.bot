import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import yt_dlp

# --- SOZLAMALAR ---
API_TOKEN = '8683125717:AAGKi8Ai6IsZcBNqb00q8kTjtLh1F5rult0'
ADMIN_ID = 6385063814 

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

class SearchState(StatesGroup):
    waiting_for_hashtag = State()
    waiting_for_video = State()
    waiting_for_music = State()

# --- KLAVIATURA (Faqat siz so'ragan tugmalar bilan) ---
def get_main_menu(user_id):
    buttons = [
        [
            InlineKeyboardButton(text="🎬 Video topish", callback_data="find_video"),
            InlineKeyboardButton(text="🎵 Musiqa topish", callback_data="find_music")
        ],
        [
            InlineKeyboardButton(text="🔍 Heshteg qidirish", callback_data="find_hashtag")
        ],
        [
            InlineKeyboardButton(text="🎁 Sovg'ani olish", callback_data="get_prize")
        ]
    ]
    
    # Faqat sizga (Admin) ko'rinadigan qism
    if int(user_id) == ADMIN_ID:
        buttons.append([InlineKeyboardButton(text="➕ Admin qo'shish", callback_data="add_admin")])
        buttons.append([InlineKeyboardButton(text="📊 Statistika", callback_data="stats")])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# --- START VA ID LOG ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user = message.from_user
    await message.answer(f"Salom {user.first_name}! Kerakli bo'limni tanlang:", 
                         reply_markup=get_main_menu(user.id))
    
    # Sizga (Adminga) yangi foydalanuvchi ID-sini yuborish
    if user.id != ADMIN_ID:
        log_text = f"👤 **Yangi user start bosdi:**\n🆔 ID: `{user.id}`\n👤 Ism: {user.full_name}\n🔗 @{user.username if user.username else 'yo\'q'}"
        await bot.send_message(ADMIN_ID, log_text, parse_mode="Markdown")

# --- TUGMALAR UCHUN HANDLERLAR ---
@dp.callback_query(F.data == "get_prize")
async def prize_call(call: types.CallbackQuery):
    await call.answer("Tez kunda sovg'alar qo'shiladi! 🎁", show_alert=True)

@dp.callback_query(F.data == "add_admin")
async def add_admin_call(call: types.CallbackQuery):
    await call.answer("Yangi admin qo'shish paneli (Tez kunda...)", show_alert=True)

@dp.callback_query(F.data.in_(["find_video", "find_music", "find_hashtag"]))
async def set_mode(call: types.CallbackQuery, state: FSMContext):
    if call.data == "find_video":
        await state.set_state(SearchState.waiting_for_video)
        await call.message.edit_text("🎬 **Video yuklash rejimi:** Silkani yuboring (Video to'liq yuklanadi):")
    elif call.data == "find_music":
        await state.set_state(SearchState.waiting_for_music)
        await call.message.edit_text("🎵 **Musiqa yuklash rejimi:** Silkani yuboring:")
    elif call.data == "find_hashtag":
        await state.set_state(SearchState.waiting_for_hashtag)
        await call.message.edit_text("🔍 **Heshteg olish rejimi:** Silkani yuboring (Tezkor tahlil):")

# --- ASOSIY ISHLOVCHI QISM ---
@dp.message(F.text.regexp(r'(https?://\S+)'))
async def handle_urls(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    url = message.text
    
    if not current_state:
        await message.answer("⚠️ Avval tugmalardan birini tanlang!", reply_markup=get_main_menu(message.from_user.id))
        return

    m = await message.answer("⏳ Jarayon bajarilmoqda...")
    try:
        # Uzun videolarni ham yuklash uchun universal sozlama
        ydl_opts = {
            'format': 'best',
            'outtmpl': 'downloads/%(id)s.%(ext)s',
            'quiet': True,
            'no_warnings': True
        }
        
        if not os.path.exists('downloads'): os.makedirs('downloads')

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Heshteg rejimi bo'lsa videoni yuklamaymiz (tezroq bo'ladi)
            is_hashtag = (current_state == SearchState.waiting_for_hashtag)
            info = ydl.extract_info(url, download=(not is_hashtag))
            
            if is_hashtag:
                tags = [w for w in (info.get('title','') + " " + (info.get('description','') or '')).split() if w.startswith('#')]
                await m.edit_text(f"✅ **Topilgan heshteglar:**\n\n`{' '.join(tags[:15]) if tags else 'Topilmadi'}`", parse_mode="Markdown")
            else:
                path = ydl.prepare_filename(info)
                if current_state == SearchState.waiting_for_video:
                    await message.answer_video(video=FSInputFile(path), caption="🎬 Video tayyor!")
                else:
                    await message.answer_audio(audio=FSInputFile(path), caption="🎵 Musiqa tayyor!")
                
                if os.path.exists(path): os.remove(path)
                await m.delete()
                
    except Exception as e:
        await m.edit_text("❌ Xatolik yuz berdi. Iltimos, silkani tekshiring.")
    
    await state.clear()

async def main():
    print("Bot muvaffaqiyatli ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot to'xtatildi")