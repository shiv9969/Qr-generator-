import asyncio
import logging
import re
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
from config import BOT_TOKEN, BOT_NAME
import database as db
from qr_image import create_qr

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log=logging.getLogger("qr-studio")
bot=Bot(BOT_TOKEN); dp=Dispatcher(); pending={}


def home_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Generate QR",callback_data="generate_help"),InlineKeyboardButton(text="💳 My UPI IDs",callback_data="upis")],
        [InlineKeyboardButton(text="➕ Add UPI",callback_data="add_upi"),InlineKeyboardButton(text="🕘 QR History",callback_data="history")],
        [InlineKeyboardButton(text="ℹ️ Help",callback_data="help")]])

@dp.message(CommandStart())
async def start(m:Message):
    await m.answer(f"<b>✦ {BOT_NAME}</b>\n\nCreate beautiful, anime-wallpaper UPI QR codes in seconds.\n\n<blockquote>Fast • Personal UPI profiles • Downloadable PNG</blockquote>\n\nChoose an action below to begin.",reply_markup=home_kb(),parse_mode="HTML")

@dp.message(Command("help"))
async def help_cmd(m:Message): await m.answer("<b>How to use QR Studio</b>\n\n1. Add your UPI ID using <code>/addupi name@bank Label</code>\n2. Generate with <code>/generate 150</code>\n3. Manage profiles from <code>/upis</code>.\n\nNo payment verification or payment tracking is performed.",parse_mode="HTML",reply_markup=home_kb())

@dp.message(Command("about"))
async def about(m:Message): await m.answer("<b>QR Studio</b> — a personal UPI QR creator.\nCreates UPI payment QR images only; it does not verify payments.",parse_mode="HTML")

@dp.message(Command("addupi"))
async def addupi(m:Message):
    parts=(m.text or "").split(maxsplit=2)
    if len(parts)<2:
        pending[m.from_user.id]="upi"
        await m.answer("Send your UPI ID and optional label. Example:\n<code>name@okaxis Personal</code>",parse_mode="HTML"); return
    upi=parts[1].strip(); label=parts[2].strip() if len(parts)>2 else "My UPI"
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,256}@[A-Za-z0-9.-]{2,64}",upi): return await m.answer("That UPI ID format doesn't look right. Please check it and try again.")
    db.add_upi(m.from_user.id,upi,label[:40]); await m.answer(f"✅ <b>{label}</b> added.\n<code>{upi}</code>",parse_mode="HTML",reply_markup=home_kb())

@dp.message(Command("upis"))
async def upis(m:Message): await show_upis(m.answer,m.from_user.id)

async def show_upis(send,user_id):
    rows=db.get_upis(user_id)
    if not rows: return await send("No UPI IDs saved yet. Use /addupi to add one.",reply_markup=home_kb())
    buttons=[]
    for r in rows:
        mark="⭐ " if r["is_default"] else ""
        buttons.append([InlineKeyboardButton(text=f"{mark}{r['label']} · {r['upi_id']}",callback_data="noop")])
        buttons.append([InlineKeyboardButton(text=f"Make default: {r['label']}",callback_data="default:"+r["upi_id"]),InlineKeyboardButton(text="🗑 Delete",callback_data="delete:"+r["upi_id"])])
    buttons.append([InlineKeyboardButton(text="➕ Add another",callback_data="add_upi"),InlineKeyboardButton(text="⬅️ Menu",callback_data="menu")])
    await send("<b>Your saved UPI profiles</b>\n⭐ = Default profile",parse_mode="HTML",reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.message(Command("generate"))
async def generate(m:Message):
    parts=(m.text or "").split(maxsplit=1)
    if len(parts)<2: return await m.answer("Usage: <code>/generate 150</code>",parse_mode="HTML")
    try: amount=float(parts[1]); assert 0.01<=amount<=10000000
    except Exception: return await m.answer("Enter a valid amount between ₹0.01 and ₹1 crore.")
    rows=db.get_upis(m.from_user.id)
    if not rows: return await m.answer("Add a UPI ID first using /addupi name@bank")
    if len(rows)==1: return await send_qr(m,amount,rows[0]["upi_id"])
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"{r['label']} {'⭐' if r['is_default'] else ''}",callback_data=f"pick:{amount}:{r['upi_id']}")] for r in rows])
    await m.answer(f"Choose the UPI profile for ₹{amount:.2f}:",reply_markup=kb)

async def send_qr(target,amount,upi):
    msg=await target.answer("<b>Creating your QR…</b>\n< i>Preparing the artwork and QR code</i>",parse_mode="HTML") if isinstance(target,Message) else None
    try:
        photo=await create_qr(upi,amount)
        db.save_history(target.from_user.id,amount,upi)
        await target.answer_photo(BufferedInputFile(photo.getvalue(),filename="payment_qr.png"),caption=f"<b>✦ Payment QR Ready</b>\n\nAmount: <b>₹{amount:.2f}</b>\nUPI: <code>{upi}</code>\n\nScan with any UPI app. Payment status is not checked.",parse_mode="HTML")
        if msg: await msg.delete()
    except Exception:
        log.exception("QR generation failed");
        if msg: await msg.edit_text("QR generation failed temporarily. Please try again.")
        elif isinstance(target,CallbackQuery): await target.message.answer("QR generation failed temporarily. Please try again.")

@dp.callback_query(F.data=="menu")
async def menu(c:CallbackQuery): await c.message.edit_text("<b>QR Studio</b>\nChoose an action:",parse_mode="HTML",reply_markup=home_kb()); await c.answer()
@dp.callback_query(F.data=="help")
async def help_cb(c:CallbackQuery): await c.message.answer("Use /addupi to save a UPI ID, then /generate 150 to create a QR."); await c.answer()
@dp.callback_query(F.data=="generate_help")
async def gen_help(c:CallbackQuery): await c.message.answer("Send <code>/generate 150</code> with your amount.",parse_mode="HTML"); await c.answer()
@dp.callback_query(F.data=="upis")
async def upis_cb(c:CallbackQuery): await show_upis(c.message.answer,c.from_user.id); await c.answer()
@dp.callback_query(F.data=="add_upi")
async def add_cb(c:CallbackQuery): pending[c.from_user.id]="upi"; await c.message.answer("Send your UPI ID and optional label. Example:\n<code>name@okaxis Personal</code>",parse_mode="HTML"); await c.answer()
@dp.callback_query(F.data.startswith("default:"))
async def default_cb(c:CallbackQuery): db.set_default(c.from_user.id,c.data.split(":",1)[1]); await c.answer("Default UPI updated ⭐"); await show_upis(c.message.answer,c.from_user.id)
@dp.callback_query(F.data.startswith("delete:"))
async def delete_cb(c:CallbackQuery): db.delete_upi(c.from_user.id,c.data.split(":",1)[1]); await c.answer("UPI profile deleted"); await show_upis(c.message.answer,c.from_user.id)
@dp.callback_query(F.data.startswith("pick:"))
async def pick_cb(c:CallbackQuery):
    _,amount,upi=c.data.split(":",2); await c.answer("Generating QR…"); await send_qr(c,float(amount),upi)
@dp.callback_query(F.data=="history")
async def history_cb(c:CallbackQuery):
    rows=db.get_history(c.from_user.id)
    if not rows: text="No QR history yet. Generate your first QR with /generate 100."
    else: text="<b>Recent QR history</b>\n"+"\n".join(f"• ₹{r['amount']:.2f} — <code>{r['upi_id']}</code> · {r['created_at']}" for r in rows)
    await c.message.answer(text,parse_mode="HTML"); await c.answer()
@dp.callback_query(F.data=="noop")
async def noop(c:CallbackQuery): await c.answer()

@dp.message()
async def pending_input(m:Message):
    if pending.get(m.from_user.id)!="upi": return
    pending.pop(m.from_user.id,None); parts=(m.text or "").split(maxsplit=1); upi=parts[0].strip(); label=parts[1].strip() if len(parts)>1 else "My UPI"
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,256}@[A-Za-z0-9.-]{2,64}",upi): return await m.answer("Invalid UPI ID format. Try /addupi again.")
    db.add_upi(m.from_user.id,upi,label[:40]); await m.answer(f"✅ Saved <b>{label}</b>\n<code>{upi}</code>",parse_mode="HTML",reply_markup=home_kb())

async def main():
    if not BOT_TOKEN: raise RuntimeError("Set BOT_TOKEN environment variable")
    db.init_db(); log.info("Starting %s",BOT_NAME)
    await dp.start_polling(bot)

if __name__=="__main__": asyncio.run(main())
