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
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=send_text, callback_data=f"adm:sent:{user_id}")],
            [InlineKeyboardButton(text="Удалить ❓", callback_data=f"adm:delask:{user_id}")],
        ]
    )

def admin_delete_confirm_kb(user_id: int, sent: bool = False) -> InlineKeyboardMarkup:
    # sent нужен, чтобы при "Нет" вернуть правильное состояние кнопки отправки
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"adm:delyes:{user_id}:{int(sent)}")],
            [InlineKeyboardButton(text="❌ Нет", callback_data=f"adm:delno:{user_id}:{int(sent)}")],
        ]
    )
