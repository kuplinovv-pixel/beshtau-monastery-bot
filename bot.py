import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from db import init_db, get_text, set_text, list_admins, add_admin, is_admin

TOKEN = os.getenv('BOT_TOKEN', '').strip()

SECTIONS = {
    'schedule': ('Расписание богослужений', 'Расписание пока не опубликовано.'),
    'history': ('История обители', 'Информация об истории монастыря готовится.'),
    'pilgrims': ('Паломникам', 'Информация для паломников готовится.'),
    'calendar': ('Православный календарь', 'Раздел календаря готовится.'),
    'route': ('Как добраться', 'Информация о маршруте готовится.'),
    'contacts': ('Контакты', 'Контактная информация готовится.'),
}


def main_keyboard():
    b = InlineKeyboardBuilder()
    for key, (title, _) in SECTIONS.items():
        b.button(text=title, callback_data=f'section:{key}')
    b.adjust(2)
    return b.as_markup()


def admin_keyboard():
    b = InlineKeyboardBuilder()
    for key, (title, _) in SECTIONS.items():
        b.button(text=f'Изменить: {title}', callback_data=f'edit:{key}')
    b.adjust(1)
    return b.as_markup()

async def main():
    if not TOKEN:
        raise RuntimeError('Не задана переменная окружения BOT_TOKEN')
    await init_db()
    # Bootstrap the main administrator from ADMIN_IDS (comma-separated Telegram IDs).
    admin_ids = [part.strip() for part in os.getenv('ADMIN_IDS', '').split(',') if part.strip().isdigit()]
    for admin_id in admin_ids:
        await add_admin(int(admin_id))
    bot = Bot(TOKEN)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def start(message: Message):
        await message.answer(
            'Добро пожаловать в информационный бот Бештаугорского монастыря.\n\nВыберите интересующий раздел:',
            reply_markup=main_keyboard()
        )

    @dp.message(Command('myid'))
    async def myid(message: Message):
        await message.answer(f'Ваш Telegram ID: {message.from_user.id}')

    @dp.message(Command('admin'))
    async def admin(message: Message):
        if not await is_admin(message.from_user.id):
            await message.answer('У вас нет доступа к управлению ботом.')
            return
        await message.answer('Панель управления. Выберите раздел для редактирования:', reply_markup=admin_keyboard())

    @dp.message(Command('addadmin'))
    async def addadmin_cmd(message: Message):
        if not await is_admin(message.from_user.id):
            await message.answer('Недостаточно прав.')
            return
        parts = (message.text or '').split()
        if len(parts) != 2 or not parts[1].isdigit():
            await message.answer('Формат: /addadmin TELEGRAM_ID')
            return
        await add_admin(int(parts[1]))
        await message.answer('Администратор добавлен.')

    @dp.callback_query(F.data.startswith('section:'))
    async def show_section(call: CallbackQuery):
        key = call.data.split(':', 1)[1]
        if key not in SECTIONS:
            await call.answer('Раздел не найден', show_alert=True)
            return
        title, default = SECTIONS[key]
        content = await get_text(key, default)
        await call.message.answer(f'<b>{title}</b>\n\n{content}', parse_mode='HTML')
        await call.answer()

    @dp.callback_query(F.data.startswith('edit:'))
    async def edit_section(call: CallbackQuery):
        if not await is_admin(call.from_user.id):
            await call.answer('Нет доступа', show_alert=True)
            return
        key = call.data.split(':', 1)[1]
        if key not in SECTIONS:
            await call.answer('Раздел не найден', show_alert=True)
            return
        await call.message.answer(
            f'Отправьте следующим сообщением новый текст раздела «{SECTIONS[key][0]}».\n'
            f'Для отмены отправьте /cancel.'
        )
        # Keep a lightweight per-user editing state in memory.
        editing[call.from_user.id] = key
        await call.answer()

    @dp.message(Command('cancel'))
    async def cancel(message: Message):
        editing.pop(message.from_user.id, None)
        await message.answer('Редактирование отменено.')

    @dp.message()
    async def save_edit(message: Message):
        key = editing.get(message.from_user.id)
        if not key:
            return
        if not await is_admin(message.from_user.id):
            editing.pop(message.from_user.id, None)
            return
        if not message.text:
            await message.answer('Пока можно сохранить только текст. Пришлите текстовое сообщение или /cancel.')
            return
        await set_text(key, message.text)
        editing.pop(message.from_user.id, None)
        await message.answer('Текст раздела обновлён.')

    await dp.start_polling(bot)

editing = {}

if __name__ == '__main__':
    asyncio.run(main())
