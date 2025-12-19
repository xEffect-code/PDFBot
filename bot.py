import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

from config import load_config
from states import RequestForm
from keyboards import (
    ускорить_счет_kb,
    admin_request_kb,
    admin_delete_confirm_kb,
)

WARNING_TEXT = (
    "Уважаемые партнеры! С 1 Декабря компания ДКЛ начинает выборочно  "
    "производить контроль по кубам.  На охранных постах будет выборочно "
    "фотографироваться случайная машина с поставляемым материалом. Если мы "
    "обнаружим недовес у какой либо компании-поставщика, Вам поступит  "
    "предупреждение. После трех таких предупреждений мы будем вынуждены "
    "прекратить сотрудничество. Следите за вашими загрузками."
)

ALLOWED_STATUSES = {"member", "administrator", "creator"}
ADMIN_STATUSES = {"administrator", "creator"}

USERS_FILE = Path("users.json")
_users_lock = asyncio.Lock()


def _is_pdf(msg: Message) -> bool:
    if not msg.document:
        return False
    doc = msg.document
    return (
        doc.mime_type == "application/pdf"
        or (doc.file_name or "").lower().endswith(".pdf")
    )


async def user_has_access(bot: Bot, channel_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
        return member.status in ALLOWED_STATUSES
    except Exception:
        return False


async def is_forum_admin(bot: Bot, forum_chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=forum_chat_id, user_id=user_id)
        return member.status in ADMIN_STATUSES
    except Exception:
        return False


def _read_users_sync() -> Dict[str, Any]:
    if not USERS_FILE.exists():
        return {}
    try:
        with USERS_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_users_sync(data: Dict[str, Any]) -> None:
    with USERS_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


async def get_company_name(user_id: int) -> Optional[str]:
    async with _users_lock:
        data = await asyncio.to_thread(_read_users_sync)
        rec = data.get(str(user_id))
        if isinstance(rec, dict):
            name = (rec.get("company_name") or "").strip()
            return name or None
        return None


async def set_company_name(user_id: int, company_name: str) -> None:
    async with _users_lock:
        data = await asyncio.to_thread(_read_users_sync)
        data[str(user_id)] = {"company_name": company_name.strip()}
        await asyncio.to_thread(_write_users_sync, data)


async def main():
    cfg = load_config()
    bot = Bot(token=cfg.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    @dp.message(CommandStart())
    async def start(message: Message, state: FSMContext):
        if not await user_has_access(bot, cfg.access_channel_id, message.from_user.id):
            await state.clear()
            await message.answer("⛔ Доступ к боту только для подписчиков закрытого канала.")
            return

        await state.clear()

        saved_company = await get_company_name(message.from_user.id)
        if saved_company:
            await state.update_data(company_name=saved_company)
            await state.set_state(RequestForm.site)
            await message.answer(
                f"✅ Компания сохранена: {saved_company}\n\n"
                "2) Подпишите площадку (Томилино, Горки, Подольск или другая):"
            )
            return

        await state.set_state(RequestForm.company_name)
        await message.answer("1) Напишите название вашей компании:")

    @dp.message(RequestForm.company_name)
    async def step_company(message: Message, state: FSMContext):
        if not await user_has_access(bot, cfg.access_channel_id, message.from_user.id):
            await state.clear()
            await message.answer("⛔ Доступ закрыт.")
            return

        text = (message.text or "").strip()
        if len(text) < 2:
            await message.answer("Введите корректное название компании.")
            return

        await set_company_name(message.from_user.id, text)

        await state.update_data(company_name=text)
        await state.set_state(RequestForm.site)
        await message.answer("2) Подпишите площадку (Томилино, Горки, Подольск или другая):")

    @dp.message(RequestForm.site)
    async def step_site(message: Message, state: FSMContext):
        if not await user_has_access(bot, cfg.access_channel_id, message.from_user.id):
            await state.clear()
            await message.answer("⛔ Доступ закрыт.")
            return

        text = (message.text or "").strip()
        if len(text) < 2:
            await message.answer("Укажите площадку текстом.")
            return

        await state.update_data(site=text)
        await state.set_state(RequestForm.material)
        await message.answer(
            "3) За что ваш счёт?\n"
            "(щебень 5-20 / 40-70, отсев, грунт, песок, кирпич или другое)\n\n"
            "Напишите материал:"
        )

    @dp.message(RequestForm.material)
    async def step_material(message: Message, state: FSMContext):
        if not await user_has_access(bot, cfg.access_channel_id, message.from_user.id):
            await state.clear()
            await message.answer("⛔ Доступ закрыт.")
            return

        text = (message.text or "").strip()
        if len(text) < 2:
            await message.answer("Укажите материал.")
            return

        await state.update_data(material=text)
        await state.set_state(RequestForm.pdf)
        await message.answer("4) Пришлите счёт на оплату в PDF:")

    @dp.message(RequestForm.pdf)
    async def step_pdf(message: Message, state: FSMContext):
        if not await user_has_access(bot, cfg.access_channel_id, message.from_user.id):
            await state.clear()
            await message.answer("⛔ Доступ закрыт.")
            return

        if not _is_pdf(message):
            await message.answer("❗ Нужен именно PDF файл.")
            return

        data = await state.get_data()
        company = data.get("company_name") or await get_company_name(message.from_user.id) or "—"

        dt = datetime.now().strftime("%d.%m.%Y %H:%M")
        request_text = (
            f"📄 Заявка\n"
            f"🏢 Компания: {company}\n"
            f"📍 Площадка: {data.get('site', '—')}\n"
            f"🧱 Материал: {data.get('material', '—')}\n"
            f"🕒 Время: {dt}"
        )

        await bot.send_document(
            chat_id=cfg.forum_chat_id,
            message_thread_id=cfg.forum_thread_id,
            document=message.document.file_id,
            caption=request_text,
            reply_markup=admin_request_kb(user_id=message.from_user.id, sent=False),
        )

        await message.answer(WARNING_TEXT, reply_markup=ускорить_счет_kb(False))
        await state.clear()

    @dp.callback_query(F.data == "acc:do")
    async def accelerate_callback(call: CallbackQuery):
        try:
            await call.message.edit_reply_markup(reply_markup=ускорить_счет_kb(True))
        except Exception:
            pass
        await call.answer("Ускоренно")

    # ----- ADMIN: SENT -----
    @dp.callback_query(F.data.startswith("adm:sent:"))
    async def admin_sent(call: CallbackQuery):
        if not await is_forum_admin(bot, cfg.forum_chat_id, call.from_user.id):
            await call.answer("Нет прав", show_alert=True)
            return

        parts = call.data.split(":")
        if len(parts) != 3:
            await call.answer("Ошибка данных", show_alert=True)
            return

        try:
            uid = int(parts[2])
        except ValueError:
            await call.answer("Ошибка uid", show_alert=True)
            return

        try:
            await call.message.edit_reply_markup(reply_markup=admin_request_kb(user_id=uid, sent=True))
        except Exception:
            pass

        await call.answer("✅ Отмечено: ушло в ДКЛ")

    # ----- ADMIN: DELETE ASK (confirm) -----
    @dp.callback_query(F.data.startswith("adm:delask:"))
    async def admin_delete_ask(call: CallbackQuery):
        if not await is_forum_admin(bot, cfg.forum_chat_id, call.from_user.id):
            await call.answer("Нет прав", show_alert=True)
            return

        parts = call.data.split(":")
        if len(parts) != 3:
            await call.answer("Ошибка данных", show_alert=True)
            return

        try:
            uid = int(parts[2])
        except ValueError:
            await call.answer("Ошибка uid", show_alert=True)
            return

        # Определим, была ли уже пометка "ушло" (по текущей кнопке)
        sent_now = False
        try:
            kb = call.message.reply_markup.inline_keyboard if call.message.reply_markup else []
            if kb and kb[0] and "Ушло" in (kb[0][0].text or ""):
                sent_now = True
        except Exception:
            sent_now = False

        # Покажем подтверждение (и обновим разметку)
        try:
            await call.message.edit_reply_markup(
                reply_markup=admin_delete_confirm_kb(user_id=uid, sent=sent_now)
            )
        except Exception:
            pass

        await call.answer("Подтверди удаление")

    # ----- ADMIN: DELETE NO -----
    @dp.callback_query(F.data.startswith("adm:delno:"))
    async def admin_delete_no(call: CallbackQuery):
        if not await is_forum_admin(bot, cfg.forum_chat_id, call.from_user.id):
            await call.answer("Нет прав", show_alert=True)
            return

        parts = call.data.split(":")
        if len(parts) != 4:
            await call.answer("Ошибка данных", show_alert=True)
            return

        try:
            uid = int(parts[2])
            sent_flag = bool(int(parts[3]))
        except Exception:
            await call.answer("Ошибка", show_alert=True)
            return

        # Возвращаем обычные кнопки
        try:
            await call.message.edit_reply_markup(reply_markup=admin_request_kb(user_id=uid, sent=sent_flag))
        except Exception:
            pass

        await call.answer("Ок, не удаляем")

    # ----- ADMIN: DELETE YES -----
    @dp.callback_query(F.data.startswith("adm:delyes:"))
    async def admin_delete_yes(call: CallbackQuery):
        if not await is_forum_admin(bot, cfg.forum_chat_id, call.from_user.id):
            await call.answer("Нет прав", show_alert=True)
            return

        parts = call.data.split(":")
        if len(parts) != 4:
            await call.answer("Ошибка данных", show_alert=True)
            return

        try:
            uid = int(parts[2])
        except ValueError:
            await call.answer("Ошибка uid", show_alert=True)
            return

        # Пользователю сообщение
        try:
            await bot.send_message(uid, "Данный счёт отклонен и удален!")
        except Exception:
            pass

        # Удаляем заявку (сообщение с PDF)
        try:
            await bot.delete_message(chat_id=call.message.chat.id, message_id=call.message.message_id)
        except Exception:
            pass

        await call.answer("🗑️ Удалено")

    print("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
