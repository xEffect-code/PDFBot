from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def ускорить_счет_kb(accelerated: bool = False) -> InlineKeyboardMarkup:
    text = "Ускоренно ✅" if accelerated else "Ускорить счет"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data="acc:do")]
        ]
    )

def admin_request_kb(user_id: int, sent: bool = False) -> InlineKeyboardMarkup:
    send_text = "✅ Ушло в ДКЛ" if sent else "Отправить‼️"
    send_cb = f"adm:sent:{user_id}"
    del_cb = f"adm:del:{user_id}"

    # Если уже отправлено — кнопку оставляем, но она всё равно будет только обновлять/игнориться
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=send_text, callback_data=send_cb)],
            [InlineKeyboardButton(text="Удалить ❓", callback_data=del_cb)],
        ]
    )
