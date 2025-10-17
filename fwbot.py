import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
    CallbackQueryHandler,
    ConversationHandler,
)

# --- KONFIGURASI ---
TOKEN = "8357946870:AAGaMpyAJdn0VC0U_g6yM849sLrRzZYGUa8" 

GROUP_A_ID = -1002699211903
GROUP_A_NAME = "VIP ZONE" 
GROUP_A_TOPIC_1 = 5
GROUP_A_TOPIC_2 = 22407

GROUP_B_ID = -1002699239132
GROUP_B_NAME = "Circle 24"
GROUP_B_TOPIC_1 = 562

GROUPS = {
    "A": {"id": GROUP_A_ID, "name": GROUP_A_NAME, "topics": [GROUP_A_TOPIC_1, GROUP_A_TOPIC_2]},
    "B": {"id": GROUP_B_ID, "name": GROUP_B_NAME, "topics": [GROUP_B_TOPIC_1]},
}

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# --- State untuk ConversationHandler ---
GET_PAIR, GET_DIRECTION, GET_REASON, GET_TARGETS, CONFIRMATION, CHOOSE_GROUP = range(6)

# --- FUNGSI-FUNGSI CONVERSATION ---

async def start_signal_creation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    context.user_data['file_id'] = update.message.document.file_id
    await update.message.reply_text("✅ Gambar diterima. Sinyal untuk **PAIR** apa?\nContoh: `BTC/USDT`", parse_mode='Markdown')
    return GET_PAIR

async def get_pair(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['pair'] = update.message.text
    keyboard = [[
        InlineKeyboardButton("🔼 LONG", callback_data="LONG"),
        InlineKeyboardButton("🔽 SHORT", callback_data="SHORT"),
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Oke. **Direction**-nya apa?", reply_markup=reply_markup)
    return GET_DIRECTION

async def get_direction(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data['direction'] = query.data
    await query.edit_message_text(text=f"Direction: {query.data} 🟢\n\nSiap. Apa **Reason/Analisa** singkatnya?", parse_mode='Markdown')
    return GET_REASON

async def get_reason(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['reason'] = update.message.text
    await update.message.reply_text(
        "Sip. Terakhir, kirimkan detail **Entry, TP, dan SL**.\n\n"
        "Formatnya bebas, contoh:\n"
        "`Entry: 65000, TP1: 67000, TP2: 69000, SL: 63500`",
        parse_mode='Markdown'
    )
    return GET_TARGETS

async def show_preview(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data['targets_text'] = update.message.text
    ud = context.user_data
    direction_emoji = "🟢" if ud['direction'] == 'LONG' else "🔴"
    
    targets_list = [t.strip() for t in ud['targets_text'].replace(':', ',').split(',')]
    formatted_targets = ""
    for item in targets_list:
        if "entry" in item.lower():
            formatted_targets += f"💰 **Entry Point :**\n`{item.split()[-1]}`\n\n"
        elif "tp" in item.lower():
            num = ''.join(filter(str.isdigit, item)) or ' '
            formatted_targets += f"🎯 **Take Profit {num.strip()}:**\n`{item.split()[-1]}`\n"
        elif "sl" in item.lower():
            formatted_targets += f"🛑 **Stop Loss :**\n`{item.split()[-1]}`"

    # INI BAGIAN YANG DIUBAH
    final_caption = (
        f"🚀 **24Trade Signal** 🚀\n\n"
        f"▪️ **Pair :** {ud['pair']}\n"
        f"▪️ **Jenis :** {ud['direction']} {direction_emoji}\n\n"
        f"💡 **Analisa :**\n{ud['reason']}\n\n"
        f"{formatted_targets}\n\n"
        f"----------------------------------------\n"
        f"Signal by @Tuan_Mrvl"
    )
    
    context.user_data['final_caption'] = final_caption
    
    keyboard = [[
        InlineKeyboardButton("✅ Kirim Sinyal Ini", callback_data="confirm_send"),
        InlineKeyboardButton("❌ Batal", callback_data="confirm_cancel"),
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await context.bot.send_document(
        chat_id=update.effective_chat.id,
        document=ud['file_id'],
        caption=f"--- PREVIEW ---\n\n{final_caption}",
        reply_markup=reply_markup,
    )
    return CONFIRMATION

async def show_group_choices(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_caption(caption="✅ Preview dikonfirmasi. Proses pengiriman...")
    keyboard = [
        [InlineKeyboardButton(f"Grup: {GROUP_A_NAME}", callback_data="selectgroup_A")],
        [InlineKeyboardButton(f"Grup: {GROUP_B_NAME}", callback_data="selectgroup_B")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await context.bot.send_message(chat_id=update.effective_chat.id, text="Sekarang pilih grup tujuan:", reply_markup=reply_markup)
    return CHOOSE_GROUP

async def send_signal_final(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    callback_data = query.data.split("_")
    action = callback_data[0]
    
    if action == "selectgroup":
        group_key = callback_data[1]
        context.user_data['selected_group_key'] = group_key
        keyboard_buttons = []
        for i, topic_id in enumerate(GROUPS[group_key]["topics"]):
            keyboard_buttons.append([InlineKeyboardButton(f"Sub-room {i + 1}", callback_data=f"share_{i}")])
        reply_markup = InlineKeyboardMarkup(keyboard_buttons)
        await query.edit_message_text(text=f"Grup '{GROUPS[group_key]['name']}' dipilih. Pilih sub-room:", reply_markup=reply_markup)
        return CHOOSE_GROUP

    elif action == "share":
        topic_index = int(callback_data[1])
        ud = context.user_data
        group_key = ud['selected_group_key']
        target_group_id = GROUPS[group_key]["id"]
        target_topic_id = GROUPS[group_key]["topics"][topic_index]
        
        try:
            await context.bot.send_document(
                chat_id=target_group_id,
                document=ud['file_id'],
                caption=ud['final_caption'],
                parse_mode='Markdown',
                message_thread_id=target_topic_id,
            )
            await query.edit_message_text(text=f"✅ Sinyal berhasil dikirim!")
        except Exception as e:
            logger.error(f"Error sending final signal: {e}")
            await query.edit_message_text(text=f"❌ Gagal mengirim! Pastikan bot admin.")
        
        context.user_data.clear()
        return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Proses pembuatan sinyal dibatalkan.")
    return ConversationHandler.END
    
async def cancel_from_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    await query.edit_message_caption(caption="❌ Proses dibatalkan.")
    return ConversationHandler.END

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Halo, bro! Kirim gambar sebagai DOKUMEN/FILE untuk membuat sinyal. Gunakan /batal untuk stop.")

def main() -> None:
    application = Application.builder().token(TOKEN).build()
    conv_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Document.IMAGE, start_signal_creation)],
        states={
            GET_PAIR: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_pair)],
            GET_DIRECTION: [CallbackQueryHandler(get_direction)],
            GET_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_reason)],
            GET_TARGETS: [MessageHandler(filters.TEXT & ~filters.COMMAND, show_preview)],
            CONFIRMATION: [
                CallbackQueryHandler(show_group_choices, pattern="^confirm_send$"),
                CallbackQueryHandler(cancel_from_button, pattern="^confirm_cancel$"),
            ],
            CHOOSE_GROUP: [CallbackQueryHandler(send_signal_final)],
        },
        fallbacks=[CommandHandler("batal", cancel)],
    )
    application.add_handler(CommandHandler("start", start))
    application.add_handler(conv_handler)
    print("Bot Asisten Sinyal (Opsi 3 + Footer) sedang berjalan... Tekan Ctrl+C untuk berhenti.")
    application.run_polling()

if __name__ == "__main__":
    main()