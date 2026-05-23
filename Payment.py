import asyncio
import logging
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# បើក Log មើលដំណើរការ
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

running_bots = {}

# Structure សម្រាប់រក្សាទុកទិន្នន័យ Config របស់ Bot នីមួយៗ
bot_configs = {}

# ជំនួយការបណ្ដោះអាសន្នសម្រាប់ចាំចាប់យកសារដែល User កំពុង Setup តាម Chat ID
user_setup_state = {}


# =====================================================================
# 1. ⚙️ មុខងាររបស់ USER BOT (SUB-BOT)
# =====================================================================

async def user_bot_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    token = context.application.bot.token
    config = bot_configs.get(token, {})
    
    start_msg = config.get("start_message", "👋 សួស្តី! ស្វាគមន៍មកកាន់ Bot របស់យើង។")
    
    # បង្កើត Inline Buttons ផ្អែកលើ Config
    keyboard = []
    buttons_dict = config.get("buttons", {})
    
    for btn_id, btn_data in buttons_dict.items():
        if not btn_data.get("is_sub", False):
            keyboard.append([InlineKeyboardButton(btn_data["text"], callback_data=f"ub_click_{btn_id}")])
            
    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await update.message.reply_text(start_msg, reply_markup=reply_markup)

async def user_bot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    token = context.application.bot.token
    config = bot_configs.get(token, {})
    buttons_dict = config.get("buttons", {})
    
    data = query.data
    if data.startswith("ub_click_"):
        btn_id = data.replace("ub_click_", "")
        btn_data = buttons_dict.get(btn_id)
        
        if btn_data:
            reply_text = btn_data.get("reply_text", "គ្មានសារឆ្លើយតប។")
            
            sub_ids = btn_data.get("sub_buttons", [])
            sub_keyboard = []
            
            for sub_id in sub_ids:
                sub_btn_data = buttons_dict.get(sub_id)
                if sub_btn_data:
                    sub_keyboard.append([InlineKeyboardButton(sub_btn_data["text"], callback_data=f"ub_click_{sub_id}")])
            
            sub_markup = InlineKeyboardMarkup(sub_keyboard) if sub_keyboard else None
            await query.message.reply_text(reply_text, reply_markup=sub_markup)


# =====================================================================
# 2. 🚀 មុខងារដំណើរការ BOT របស់ USER
# =====================================================================

async def launch_user_bot(token: str) -> str:
    if token in running_bots:
        return "Bot នេះកំពុងដំណើរការស្រាប់ហើយ! 🚀"

    try:
        user_app = Application.builder().token(token).build()
        user_app.add_handler(CommandHandler("start", user_bot_start))
        user_app.add_handler(CallbackQueryHandler(user_bot_callback))
        
        await user_app.initialize()
        await user_app.updater.initialize()
        await user_app.start()
        await user_app.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        
        running_bots[token] = user_app
        
        if token not in bot_configs:
            bot_configs[token] = {"start_message": "👋 សួស្តី! ស្វាគមន៍មកកាន់ Bot របស់យើង។", "buttons": {}}
            
        return "🎉 ជោគជ័យ! Bot របស់អ្នកកំពុងដំណើរការហើយ។"
    except Exception as e:
        logging.error(f"Error: {e}")
        return "❌ មានបញ្ហា! សូមពិនិត្យមើល Token ឡើងវិញ។"


# =====================================================================
# 3. 🛠️ ផ្ទាំងបញ្ជា (CONTROL PANEL / SETTINGS) លើ MASTER BOT
# =====================================================================

def get_master_settings_keyboard(token: str):
    keyboard = [
        [InlineKeyboardButton("📝 កែសារ /start", callback_data=f"set_msg_{token}")],
        [InlineKeyboardButton("➕ បន្ថែមប៊ូតុងមេ (Main Button)", callback_data=f"add_btn_{token}")],
        [InlineKeyboardButton("🔗 បន្ថែមប៊ូតុងកូន (Sub-Button)", callback_data=f"add_sub_{token}")],
        [InlineKeyboardButton("❌ បិទម៉ឺនុយ", callback_data="close_master_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

async def master_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 សួស្តី! ខ្ញុំជាប្រព័ន្ធគ្រប់គ្រង និងបង្កើត Bot ទំនើប។\n\n"
        "👉 ផ្ញើ **Bot Token** ដើម្បីដំណើរការ Bot ថ្មី\n"
        "⚙️ វាយ `/settings តាមដោយ_Token` ដើម្បីចូលទៅដំឡើងប៊ូតុង និងសារ។"
    )

async def master_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("⚠️ សូមប្រើប្រាស់ទម្រង់៖ `/settings តាមដោយ_Bot_Token_របស់អ្នក`", parse_mode="Markdown")
        return
    token = context.args[0].strip()
    if token not in bot_configs:
        await update.message.reply_text("❌ មិនរកឃើញ Bot នេះក្នុងប្រព័ន្ធឡើយ។ សូមផ្ញើ Token ឱ្យវា Run មុនសិន។")
        return
        
    await update.message.reply_text(
        f"⚙️ **ផ្ទាំងគ្រប់គ្រងការកំណត់ Bot:** `{token[:10]}...`\n\nសូមជ្រើសរើសផ្នែកដែលចង់កំណត់៖",
        reply_markup=get_master_settings_keyboard(token),
        parse_mode="Markdown"
    )

async def master_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.message.chat_id
    data = query.data
    await query.answer()
    
    if data == "close_master_menu":
        await query.edit_message_text("💾 រក្សាទុកការកំណត់រួចរាល់។")
        return
        
    if data.startswith("set_msg_"):
        token = data.replace("set_msg_", "")
        user_setup_state[chat_id] = {"action": "waiting_for_start_msg", "token": token}
        await query.message.reply_text("✍️ សូមផ្ញើសារថ្មីដែលអ្នកចង់បង្ហាញនៅពេលមានគេចុច `/start` លើ Bot របស់អ្នក៖")

    elif data.startswith("add_btn_"):
        token = data.replace("add_btn_", "")
        user_setup_state[chat_id] = {"action": "waiting_for_btn_name", "token": token, "is_sub": False}
        await query.message.reply_text("🏷️ សូមផ្ញើ **ឈ្មោះប៊ូតុង** (ឧទាហរណ៍៖ `ℹ️ អំពីយើង`):")

    elif data.startswith("add_sub_"):
        token = data.replace("add_sub_", "")
        buttons = bot_configs.get(token, {}).get("buttons", {})
        
        main_buttons = [[InlineKeyboardButton(b["text"], callback_data=f"select_parent_{token}_{bid}")] for bid, b in buttons.items() if not b.get("is_sub", False)]
        
        if not main_buttons:
            await query.message.reply_text("❌ អ្នកត្រូវបង្កើតប៊ូតុងមេយ៉ាងហោចណាស់មួយសិន មុននឹងអាចបង្កើតប៊ូតុងកូនបាន។")
            return
            
        await query.message.reply_text("🎯 សូមជ្រើសរើសប៊ូតុងមេមួយ ដែលអ្នកចង់យកប៊ូតុងកូនទៅដាក់បង្កប់៖", reply_markup=InlineKeyboardMarkup(main_buttons))

    elif data.startswith("select_parent_"):
        _, _, token, parent_id = data.split("_")
        user_setup_state[chat_id] = {"action": "waiting_for_btn_name", "token": token, "is_sub": True, "parent_id": parent_id}
        await query.message.reply_text("🏷️ ល្អណាស់! ឥឡូវនេះសូមផ្ញើ **ឈ្មោះប៊ូតុងកូន** មក៖")


# =====================================================================
# 4. ⌨️ មុខងារទទួលអក្សរចម្រុះពី USER
# =====================================================================

async def handle_master_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    text = update.message.text.strip()
    
    if chat_id in user_setup_state:
        state = user_setup_state[chat_id]
        token = state["token"]
        action = state["action"]
        
        if action == "waiting_for_start_msg":
            bot_configs[token]["start_message"] = text
            del user_setup_state[chat_id]
            await update.message.reply_text(f"✅ បានប្ដូរសារស្វាគមន៍ជោគជ័យ!")
            return
            
        elif action == "waiting_for_btn_name":
            state["btn_name"] = text
            state["action"] = "waiting_for_reply_text"
            await update.message.reply_text(f"💬 ឥឡូវសូមផ្ញើ **សារឆ្លើយតប** នៅពេលគេចុចលើប៊ូតុង `{text}` នេះ៖")
            return
            
        elif action == "waiting_for_reply_text":
            btn_name = state["btn_name"]
            is_sub = state["is_sub"]
            
            btn_id = f"btn_{len(bot_configs[token]['buttons']) + 1}"
            
            bot_configs[token]["buttons"][btn_id] = {
                "text": btn_name,
                "reply_text": text,
                "is_sub": is_sub,
                "sub_buttons": []
            }
            
            if is_sub:
                parent_id = state["parent_id"]
                bot_configs[token]["buttons"][parent_id]["sub_buttons"].append(btn_id)
                await update.message.reply_text(f"🔗 រួចរាល់! ប៊ូតុងកូន `{btn_name}` ត្រូវបានដាក់បង្កប់រួចរាល់។")
            else:
                await update.message.reply_text(f"✨ រួចរាល់! បានបង្កើតប៊ូតុងមេឈ្មោះ `{btn_name}`។")
                
            del user_setup_state[chat_id]
            return

    token_pattern = r'^[0-9]{8,10}:[a-zA-Z0-9_-]{35}$'
    if re.match(token_pattern, text):
        await update.message.reply_text("⏳ កំពុងដំឡើង និងដំណើរការ Bot... សូមរង់ចាំមួយភ្លែត។")
        response_msg = await launch_user_bot(text)
        await update.message.reply_text(f"{response_msg}\n\n⚙️ ដើម្បីរៀបចំប៊ូតុង និងកែសារ សូមវាយបញ្ជា៖\n`/settings {text}`", parse_mode="Markdown")
    else:
        await update.message.reply_text("⚠️ ទម្រង់ Token ឬពាក្យបញ្ជាមិនត្រឹមត្រូវឡើយ។")


def main():
    # Token របស់ Master Bot
    MASTER_TOKEN = "8305696297:AAF3zoYEBga-sI0OlPvm7JWodpd99eTmQS0"
    master_app = Application.builder().token(MASTER_TOKEN).build()

    master_app.add_handler(CommandHandler("start", master_start))
    master_app.add_handler(CommandHandler("settings", master_settings))
    master_app.add_handler(CallbackQueryHandler(master_callback_handler))
    
    # 🛠️ ជួសជុលត្រង់ចំណុចនេះ៖ ហៅប្រើ handle_master_text ត្រង់ៗដោយមិនប្រើ handle_text=
    master_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_master_text))

    print("Master Bot Advanced Cloner Is Running Without Errors... 🚀")
    master_app.run_polling()

if __name__ == '__main__':
    main()
