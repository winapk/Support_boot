import asyncio,os,threading
from flask import Flask
from datetime import datetime
from aiogram import Bot,Dispatcher,types,F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton,CallbackData
from aiogram.fsm.storage.memory import MemoryStorage

app=Flask('')
@app.route('/')
def home():return"🤖OK"

BOT_TOKEN="7836628989:AAHzO_VvtE9gAEFcACnGwozsF7VFFcMD9Hk"
ADMIN_ID=8424837252
SUPPORT_CHAT_ID=-5209227988

bot=Bot(token=BOT_TOKEN)
dp=Dispatcher(storage=MemoryStorage())

class SupportCallbacks(CallbackData, prefix="sup"):
    action:str;user_id:int;message_id:int
class DelayCallbacks(CallbackData, prefix="delay"):
    user_id:int;message_id:int;minutes:int

pending_tasks={}

@dp.message(Command("start"))
async def start(message:types.Message):
    await message.answer("👋 Поддержка!")

@dp.message(F.chat.type.in_({"private"}))
async def handle_client(message:types.Message):
    user_id=message.from_user.id
    username=message.from_user.username or message.from_user.first_name
    text=f"📩 #{user_id}
👤 {username}
🕐 {datetime.now().strftime('%H:%M')}

{message.text or '[медиа]'}"
    
    kb=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton("✅ Принять",callback_data=SupportCallbacks(action="accept",user_id=user_id,message_id=message.message_id).pack()),
         InlineKeyboardButton("⏳ Отложить",callback_data=SupportCallbacks(action="delay",user_id=user_id,message_id=message.message_id).pack())]
    ])
    
    await bot.send_message(SUPPORT_CHAT_ID,text,reply_markup=kb)
    await bot.send_message(ADMIN_ID,text,reply_markup=kb)
    await message.answer("✅ Получено!")

@dp.callback_query(SupportCallbacks.filter(F.action=="accept"))
async def accept(callback:types.CallbackQuery,callback_data:SupportCallbacks):
    await callback.message.edit_reply_markup(None)
    await bot.send_message(callback_data.user_id,"✅ Рассматриваем!")
    await callback.message.reply("✅ Принято")
    await callback.answer()

@dp.callback_query(SupportCallbacks.filter(F.action=="delay"))
async def delay(callback:types.CallbackQuery,callback_data:SupportCallbacks):
    kb=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton("15 мин",callback_data=DelayCallbacks(user_id=callback_data.user_id,message_id=callback_data.message_id,minutes=15).pack()),
         InlineKeyboardButton("30 мин",callback_data=DelayCallbacks(user_id=callback_data.user_id,message_id=callback_data.message_id,minutes=30).pack())],
        [InlineKeyboardButton("❌ Отмена",callback_data="cancel")]
    ])
    await callback.message.edit_reply_markup(kb)
    await callback.answer()

@dp.callback_query(DelayCallbacks.filter())
async def set_delay(callback:types.CallbackQuery,callback_data:DelayCallbacks):
    await callback.message.edit_reply_markup(None)
    task_id=f"{callback_data.user_id}_{callback_data.message_id}"
    pending_tasks[task_id]=asyncio.create_task(remind_later(bot,callback_data.user_id,callback_data.minutes,callback.message.chat.id))
    await callback.message.reply(f"⏳ {callback_data.minutes} мин")
    await callback.answer()

async def remind_later(bot:Bot,user_id:int,minutes:int,chat_id:int):
    await asyncio.sleep(minutes*60)
    await bot.send_message(chat_id,f"🔔 #{user_id} ({minutes} мин)")

@dp.callback_query(F.data=="cancel")
async def cancel(callback:types.CallbackQuery):
    await callback.message.edit_reply_markup(None)
    await callback.answer()

async def run_bot():
    print("🤖 Бот запущен!")
    await dp.start_polling(bot)

def keep_alive():
    t=threading.Thread(target=lambda:app.run(host='0.0.0.0',port=int(os.environ.get("PORT",8080))))
    t.daemon=True
    t.start()
    print("🌐 Сервер запущен")

if __name__=="__main__":
    keep_alive()
    asyncio.run(run_bot())
