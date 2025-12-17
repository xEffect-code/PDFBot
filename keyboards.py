from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def ускорить_счет_kb(accelerated: bool = False) -> InlineKeyboardMarkup:
    text = "Ускоренно ✅" if accelerated else "Ускорить счет"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data="acc:do")]
        ]
    )
