import hashlib
import os
import re

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandObject, CommandStart
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from aiogram.types import (MenuButtonWebApp, Message, ReplyKeyboardRemove,
                           WebAppInfo)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
URL = os.environ["WEBAPP_URL"]
HOST = os.environ["RENDER_EXTERNAL_URL"]  # Render o'zi beradi
PORT = int(os.environ.get("PORT", 10000))
SECRET = hashlib.sha256(TOKEN.encode()).hexdigest()

# Tartibi index.html dagi mahsulotlar bilan bir xil bo'lishi shart
PRODUCTS = [
    ("Smartfon 128 GB", 2490000),
    ("Noutbuk 15.6\"", 6990000),
    ("Simsiz quloqchin", 249000),
    ("Aqlli soat", 399000),
    ("Paxtali futbolka", 89000),
    ("Krossovka", 329000),
    ("Qishki kurtka", 549000),
    ("Ryukzak", 179000),
    ("Elektr choynak", 159000),
    ("Tova 28 sm", 139000),
    ("Stol chirog‘i", 99000),
    ("Changyutgich", 890000),
    ("Yumshoq ayiqcha", 119000),
    ("O‘yinchoq mashina", 75000),
    ("Konstruktor", 210000),
    ("Futbol to‘pi", 130000),
]

dp = Dispatcher()
pending = {}  # foydalanuvchi ID -> buyurtma matni


@dp.message(CommandStart())
async def start(message: Message, command: CommandObject):
    code = command.args or ""
    lines, total = [], 0
    if re.fullmatch("[0-9a-f]{32}", code):
        for i, (name, price) in enumerate(PRODUCTS):
            count = int(code[i * 2:i * 2 + 2], 16)
            if count:
                lines.append(f"{name} x {count}")
                total += price * count
    if not lines:
        await message.answer(
            f"Xush kelibsiz! Do'konni Open tugmasi orqali oching.\nSizning ID: {message.from_user.id}",
            reply_markup=ReplyKeyboardRemove(),
        )
        return
    order = "\n".join(lines) + f"\nJami: {total} so'm"
    pending[message.from_user.id] = order
    await message.answer(order + "\n\nIsmingiz, telefon raqamingiz va manzilingizni bitta xabarda yozing.")


@dp.message(F.text)
async def details(message: Message, bot: Bot):
    order = pending.pop(message.from_user.id, None)
    if order is None:
        await message.answer("Buyurtma berish uchun Open tugmasini bosing.")
        return
    await bot.send_message(ADMIN_ID, f"Yangi buyurtma\n{order}\n\nMijoz: {message.text[:500]}")
    await message.answer("Buyurtmangiz qabul qilindi. Tez orada bog'lanamiz.")


async def on_startup(bot: Bot):
    me = await bot.get_me()
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(text="Open", web_app=WebAppInfo(url=f"{URL}?bot={me.username}"))
    )
    await bot.set_webhook(f"{HOST}/webhook", secret_token=SECRET)


async def health(request):
    return web.Response(text="Bot ishlayapti")


def main():
    bot = Bot(TOKEN)
    dp.startup.register(on_startup)
    app = web.Application()
    app.router.add_get("/", health)
    SimpleRequestHandler(dp, bot, secret_token=SECRET).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
