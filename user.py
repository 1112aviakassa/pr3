import os
import logging
import asyncio
from aiogram import Router, F, Bot
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, FSInputFile
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

import config
from parser import process_file
from generator import generate_ticket
from storage import save_ticket_data, search_tickets_by_name

router = Router()

class BotStates(StatesGroup):
    WAITING_FOR_TICKET = State()
    WAITING_FOR_SEARCH_NAME = State()

def get_main_keyboard():
    kb = [
        [KeyboardButton(text="🔍 Bilet qidirish"), KeyboardButton(text="📤 Bilet yuborish")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    if not config.ALLOWED_USERS or message.from_user.id in config.ALLOWED_USERS:
        text = (
            "<b>Assalomu alaykum!</b>\n\n"
            "Chiptalarni saqlash va qidirish tizimiga xush kelibsiz.\n"
            "Foydalanish uchun quyidagi tugmalardan birini tanlang."
        )
        await message.answer(text, reply_markup=get_main_keyboard(), parse_mode="HTML")
    else:
        await message.answer("⚠️ Kechirasiz, ushbu botdan foydalanish huquqingiz yo'q.")

@router.message(F.text == "📤 Bilet yuborish")
async def process_upload_request(message: Message, state: FSMContext):
    await message.answer("Iltimos, bilet PDF faylini yuboring", reply_markup=get_main_keyboard())
    await state.set_state(BotStates.WAITING_FOR_TICKET)

@router.message(F.text == "🔍 Bilet qidirish")
async def process_search_request(message: Message, state: FSMContext):
    await message.answer("Iltimos, familiya va ismingizni kiriting", reply_markup=get_main_keyboard())
    await state.set_state(BotStates.WAITING_FOR_SEARCH_NAME)

@router.message(BotStates.WAITING_FOR_SEARCH_NAME, F.text)
async def handle_search(message: Message, state: FSMContext):
    query = message.text.strip()
    if len(query) < 3:
        await message.answer("Iltimos, kamida 3 ta harf kiriting.")
        return
        
    results = await asyncio.to_thread(search_tickets_by_name, query)
    
    if not results:
        await message.answer("Kechirasiz, bu ism bo‘yicha chipta topilmadi")
        await state.clear()
        return

    # Send found tickets
    for ticket in results[:3]: # Limit to 3 results to avoid spam
        psg_name = ticket['passenger_name']
        pnr = ticket['pnr'] or "NOMA'LUM"
        route = ticket['route'] or "NOMA'LUM"
        pdf_path = ticket['pdf_path']
        docx_path = ticket['docx_path']
        
        caption = construct_uz_caption(psg_name, route)
        await message.answer(caption, parse_mode="Markdown")
        
        if pdf_path and os.path.exists(pdf_path):
            await message.answer_document(document=FSInputFile(pdf_path))
        if docx_path and os.path.exists(docx_path):
            await message.answer_document(document=FSInputFile(docx_path))
        
    await state.clear()

@router.message(BotStates.WAITING_FOR_TICKET, F.document | F.photo)
async def handle_ticket_upload(message: Message, state: FSMContext, bot: Bot):
    wait_msg = await message.answer("🔍 Chipta tahlil qilinmoqda...")
    
    file_id = None
    file_name = "ticket"
    if message.document:
        file_id = message.document.file_id
        file_name = message.document.file_name or "ticket.pdf"
    elif message.photo:
        file_id = message.photo[-1].file_id
        file_name = "ticket.jpg"
        
    file_path = os.path.join(config.TEMP_DIR, f"{message.from_user.id}_{file_name}")
    try:
        await bot.download(file=file_id, destination=file_path)
        parsed_data = await asyncio.to_thread(process_file, file_path)
    except Exception as e:
        await wait_msg.edit_text(f"❌ Xato yuz berdi: {e}")
        return

    if parsed_data.get("ERROR") == "QUOTA_EXCEEDED":
        await wait_msg.edit_text("⚠️ Limit tugadi. Birozdan so'ng urinib ko'ring.")
        return

    passengers = parsed_data.get("PASSENGERS", [])
    if not passengers and parsed_data.get("PASSENGER_NAME") != "Topilmadi":
         passengers = [{"NAME": parsed_data["PASSENGER_NAME"], "TICKET_NUMBER": parsed_data.get("TICKET_NUMBER", "Topilmadi")}]

    if not passengers:
        await wait_msg.edit_text("❌ Chipta ma'lumotlarini o'qib bo'lmadi.")
        return

    for psg in passengers:
        psg_name = psg.get("NAME", "Mijoz")
        try:
            doc_path, pdf_path = await asyncio.to_thread(generate_ticket, parsed_data, psg)
            route = f"{parsed_data.get('FROM')} → {parsed_data.get('TO')}"
            
            # Save to Search Storage
            await asyncio.to_thread(save_ticket_data, psg_name, parsed_data.get('PNR'), route, doc_path, pdf_path)
            
            caption = construct_uz_caption(psg_name, route)
            await message.answer(caption, parse_mode="Markdown")
            
            if pdf_path and os.path.exists(pdf_path):
                await message.answer_document(document=FSInputFile(pdf_path))
            if doc_path and os.path.exists(doc_path):
                await message.answer_document(document=FSInputFile(doc_path))
                
            # Cleanup temp files (the storage.py copies them)
            if doc_path and os.path.exists(doc_path): os.remove(doc_path)
            if pdf_path and os.path.exists(pdf_path): os.remove(pdf_path)
        except Exception as e:
            logging.error(f"Error handling passenger {psg_name}: {e}")
            
    await wait_msg.delete()
    await state.clear()
    if os.path.exists(file_path): os.remove(file_path)

@router.message()
async def default_handler(message: Message):
    await message.answer("Iltimos, menudan foydalaning.", reply_markup=get_main_keyboard())

def construct_uz_caption(psg_name, route):
    return (
        "✈️ *Chipta tayyor*\n\n"
        f"👤 Yo‘lovchi: {psg_name}\n"
        f"🛫 Yo‘nalish: {route}\n\n"
        "━━━━━━━━━━━━━━━\n"
        "⚠️ *MUHIM OGOHLANTIRISH*\n\n"
        "✔ Aeroportga uchishdan kamida **3 soat oldin** yetib boring\n"
        "✔ Ro‘yxatdan o‘tish (check-in) jarayonidan o‘z vaqtida o‘ting\n"
        "✔ Hujjatlaringizni oldindan tayyorlab qo‘ying\n\n"
        "❗ Kechikkan yo‘lovchilar reysga qo‘yilmasligi mumkin\n"
        "━━━━━━━━━━━━━━━\n\n"
        "📎 Chipta fayllari quyida biriktirilgan"
    )
