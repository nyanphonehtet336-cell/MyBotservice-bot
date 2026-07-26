import asyncio
import os
import re
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ============================================================
# Config Setup
# ============================================================
BOT_TOKEN = "8834352354:AAG_g3p96n8sahfmnlYwZvVp_Jehd2iU0_4"
ADMIN_CHAT_ID = "7273230494"

USER_STEPS = {}
USER_DATA = {}

# 🚫 ဖျက်လို/Ban လိုသည့် ဆဲစာများနှင့် မိုက်ရိုင်းသော စာသားများ
BAD_WORDS = [
    "စပ", "စောက်", "လိုး", "ဖင်", "ကန်တော့", "မအလ", "လီး", "စောက်ခြောက်",
    "fuck", "bitch", "bastard", "cunt", "dick", "asshole"
]

def contains_bad_words(text: str) -> bool:
    """စာသားထဲတွင် ဆဲစာပါမပါ စစ်ဆေးပေးသည့် Function"""
    if not text:
        return False
    text_lower = text.lower()
    for word in BAD_WORDS:
        if word in text_lower:
            return True
    return False

# ============================================================
# Bot Handlers
# ============================================================

# 1. Start Command (/start)
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    USER_STEPS[user.id] = None
    USER_DATA[user.id] = {}

    keyboard = [
        [InlineKeyboardButton("🛒 အရောင်းအဝယ် Bot (50,000 MMK မှစ၍)", callback_data="service_trade")],
        [InlineKeyboardButton("🛡️ Group Bot (50,000 MMK မှစ၍)", callback_data="service_group")],
        [InlineKeyboardButton("📞 Admin နှင့် တိုက်ရိုက်ပြောရန်", url="https://t.me/nyanphonehtet336")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"မင်္ဂလာပါ {user.first_name}!\n\n"
        f"🤖 **Bot Development & Service** မှ ကြိုဆိုပါတယ်။\n"
        f"လူကြီးမင်း လိုအပ်သော Telegram Bot အမျိုးအစားကို အောက်ပါ Menu မှ ရွေးချယ်ပေးပါ -",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

# 2. Button Click Handler
async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id

    # Admin Approve / Reject System
    if data.startswith("approve_") or data.startswith("reject_"):
        parts = data.split("_")
        action, customer_id = parts[0], int(parts[1])

        if action == "approve":
            await context.bot.send_message(
                chat_id=customer_id,
                text="✅ သင့်ရဲ့ အော်ဒါနှင့် ငွေလွှဲပြေစာကို အတည်ပြုပြီးပါပြီ။ Bot စတင်ရေးဆွဲနေပြီဖြစ်ပါသဖြင့် ခေတ္တစောင့်ဆိုင်းပေးပါရန်။"
            )
            await query.edit_message_caption(
                caption=query.message.caption + "\n\n**[Status: အတည်ပြုပြီး ✅]**", 
                parse_mode="Markdown"
            )
        else:
            await context.bot.send_message(
                chat_id=customer_id,
                text="❌ သင့် ငွေလွှဲပြေစာ သို့မဟုတ် အချက်အလက် မမှန်ကန်ပါ။ ပြန်လည်စစ်ဆေးပေးပါ။"
            )
            await query.edit_message_caption(
                caption=query.message.caption + "\n\n**[Status: ငြင်းပယ်လိုက်ပါပြီ ❌]**", 
                parse_mode="Markdown"
            )
        return

    # Service Selection
    if data in ["service_trade", "service_group"]:
        bot_type = "အရောင်းအဝယ် Bot" if data == "service_trade" else "Group မာနဂျာ Bot"
        USER_DATA[user_id] = {"bot_type": bot_type}
        USER_STEPS[user_id] = "WAITING_FEATURES"

        await query.edit_message_text(
            f"🎯 သင်ရွေးချယ်ထားသော Bot: **{bot_type}**\n\n"
            f"📝 **ဒီ Bot ထဲမှာ ဘယ်လို Features မျိုးတွေ ထည့်ချင်တာလဲဆိုတာ အသေးစိတ် စာရိုက်ပြီး ပို့ပေးပါ -**\n"
            f"(ဥပမာ - Auto Slip စစ်ပေးရမယ်၊ Admin ဆီ စာပို့ပေးရမယ် စသဖြင့်)",
            parse_mode="Markdown"
        )

    elif data == "main_menu":
        USER_STEPS[user_id] = None
        keyboard = [
            [InlineKeyboardButton("🛒 အရောင်းအဝယ် Bot (50,000 MMK မှစ၍)", callback_data="service_trade")],
            [InlineKeyboardButton("🛡️ Group Bot (50,000 MMK မှစ၍)", callback_data="service_group")],
            [InlineKeyboardButton("📞 Admin နှင့် တိုက်ရိုက်ပြောရန်", url="https://t.me/nyanphonehtet336")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("အဓိက Menu မှ ပြန်လည်ရွေးချယ်ပါ -", reply_markup=reply_markup)

# 3. Text and Photo Handler (Bad Words Auto Ban & Warning)
async def handle_user_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    user_id = user.id
    chat_id = update.message.chat_id
    user_text = update.message.text or update.message.caption

    # 🚫 မိုက်ရိုင်းသော စာသားများပါပါက Message ဖျက်မည် + Warning ပြမည် + Auto Ban လုပ်မည်
    if contains_bad_words(user_text):
        try:
            await update.message.delete()
        except Exception:
            pass

        await context.bot.send_message(
            chat_id=chat_id,
            text=f"⚠️ **{user.first_name}**၊ မိုက်ရိုင်းသော/ဆဲဆိုသော စာသားများ သုံးစွဲခွင့် မရှိပါ။ သင့်စာကို ဖျက်လိုက်ပါသည်။",
            parse_mode="Markdown"
        )

        if update.message.chat.type in ["group", "supergroup"]:
            try:
                await context.bot.ban_chat_member(chat_id=chat_id, user_id=user_id)
            except Exception as e:
                print(f"Ban Error: {e}")

        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"🚨 **Bad Words Alert!**\n\n"
                 f"👤 **User:** {user.first_name} (@{user.username})\n"
                 f"🆔 **User ID:** `{user.id}`\n"
                 f"💬 **ရိုက်ခဲ့သော စာ:** {user_text}"
        )
        return

    current_step = USER_STEPS.get(user_id)

    # အဆင့် ၁ - Feature စာသား လက်ခံခြင်း
    if current_step == "WAITING_FEATURES" and update.message.text:
        USER_DATA[user_id]["features"] = update.message.text
        USER_STEPS[user_id] = "WAITING_BOT_PHOTO"

        await update.message.reply_text(
            "🖼️ ကျေးဇူးပြု၍ သင့် **Bot မှာ ထားချင်တဲ့ Profile ဓာတ်ပုံ (သို့မဟုတ် Logo)** ကို ဒီနေရာသို့ ဓာတ်ပုံ ပို့ပေးပါရန် -",
            parse_mode="Markdown"
        )
        return

    # အဆင့် ၂ - Bot Profile ပုံ လက်ခံခြင်း
    elif current_step == "WAITING_BOT_PHOTO" and update.message.photo:
        USER_DATA[user_id]["bot_photo"] = update.message.photo[-1].file_id
        USER_STEPS[user_id] = "WAITING_SLIP"

        await update.message.reply_text(
            f"💳 **ငွေလွှဲရန် အကောင့်များ (စတင်ဈေး - 50,000 ကျပ်) -**\n\n"
            f"• **KPay:** `09955867390` (Nyan Phone Htet)\n"
            f"• **WavePay:** `09982617243` (Nyan Phone Htet)\n\n"
            f"ကျေးဇူးပြု၍ ငွေလွှဲပြီးပါက **ငွေလွှဲပြေစာ (Slip Photo)** ကို ဤနေရာသို့ ပို့ပေးပါရန်။",
            parse_mode="Markdown"
        )
        return

    # အဆင့် ၃ - Payment Slip လက်ခံခြင်းနှင့် Admin ထံ အချက်အလက် ပို့ခြင်း
    elif current_step == "WAITING_SLIP" and update.message.photo:
        USER_DATA[user_id]["slip_photo"] = update.message.photo[-1].file_id
        
        await update.message.reply_text(
            "✅ အချက်အလက်များနှင့် ငွေလွှဲပြေစာကို လက်ခံရရှိပါပြီ။\n"
            "Admin မှ စစ်ဆေးပြီးပါက မကြာမီ ပြန်လည် ဆက်သွယ်ပေးပါမည်။"
        )

        data = USER_DATA.get(user_id, {})
        caption_text = (
            f"🚨 **Bot မှာယူသည့် အော်ဒါအသစ်!**\n\n"
            f"👤 **ဝယ်ယူသူ:** {user.first_name}\n"
            f"🔗 **Username:** @{user.username if user.username else 'မရှိပါ'}\n"
            f"🆔 **User ID:** `{user.id}`\n\n"
            f"🤖 **Bot အမျိုးအစား:** {data.get('bot_type', '-')}\n"
            f"📝 **လိုချင်သော Features:**\n{data.get('features', '-')}\n"
            f"💰 **စတင်ဈေး:** 50,000 ကျပ်\n"
        )

        keyboard = [
            [
                InlineKeyboardButton("✅ မှန်သည် (Approve)", callback_data=f"approve_{user.id}"),
                InlineKeyboardButton("❌ မမှန်ပါ (Reject)", callback_data=f"reject_{user.id}"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if "bot_photo" in data:
            await context.bot.send_photo(
                chat_id=ADMIN_CHAT_ID,
                photo=data["bot_photo"],
                caption=f"🖼️ **User ထားချင်သော Bot Profile ပုံ (User: @{user.username})**"
            )

        await context.bot.send_photo(
            chat_id=ADMIN_CHAT_ID,
            photo=data["slip_photo"],
            caption=caption_text,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

        USER_STEPS[user_id] = None
        return

    else:
        await update.message.reply_text("ကျေးဇူးပြု၍ /start ကို နှိပ်၍ အစမှ ပြန်လည်စတင်ပေးပါရန်။")

# ============================================================
# Main Runner
# ============================================================
def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_click))
    app.add_handler(MessageHandler(filters.TEXT | filters.PHOTO, handle_user_input))

    print("Bot စတင် အလုပ်လုပ်နေပါပြီ...")
    app.run_polling()

if __name__ == "__main__":
    main()
