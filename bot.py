import asyncio
import os
from zoneinfo import ZoneInfo
from datetime import datetime

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
USER_ID = int(os.getenv("USER_ID"))

LAST_HOURLY_INFO = 0
LAST_YEARLY_INFO = 0


def get_tz_date():
    return datetime.now(ZoneInfo("Asia/Tashkent"))


def get_remaining_time():
    now = get_tz_date()

    elapsed_minutes = now.hour * 60 + now.minute
    remaining_minutes = 24 * 60 - elapsed_minutes

    hours, minutes = divmod(remaining_minutes, 60)

    return hours, minutes


async def send_hourly(bot: Bot):
    now = get_tz_date()

    remaining_hours, remaining_minutes = get_remaining_time()

    elapsed_seconds = (
        now.hour * 3600
        + now.minute * 60
        + now.second
    )

    remaining_percentage = (86400 - elapsed_seconds) / 86400 * 100

    loading_bar =  "+" * (24 - now.hour) + "-" * now.hour
    loading_bar = "\n".join([loading_bar[i:i+6] for i in range(0, len(loading_bar), 6)])
    loading_bar = loading_bar.replace("+", "🟢").replace("-", "⚪️")

    sent_message = await bot.send_message(
        USER_ID,
        loading_bar + f"  <b>{remaining_percentage:.1f}%</b> left."
        f"\n\n<b>{remaining_hours}</b> hours {remaining_minutes} minutes left.\n"
        f"<b>{now.hour}</b> hours {now.minute} minutes of today are wasted."
        "\n<b>#today</b>"
    )

    global LAST_HOURLY_INFO
    try:
        await bot.delete_message(
            chat_id=USER_ID,
            message_id=LAST_HOURLY_INFO
        )
    except:
        pass

    LAST_HOURLY_INFO = sent_message.message_id


async def send_daily(bot: Bot):
    now = get_tz_date()

    start_of_year = datetime(now.year, 1, 1, tzinfo=now.tzinfo)
    start_of_next_year = datetime(now.year + 1, 1, 1, tzinfo=now.tzinfo)

    days_wasted = (now.date() - start_of_year.date()).days
    total_days = (start_of_next_year.date() - start_of_year.date()).days
    days_left = total_days - days_wasted - 1

    loading_bar =  "+" * round(24 / total_days * days_left) + "-" * round(24 / total_days * days_wasted)
    loading_bar = "\n".join([loading_bar[i:i+6] for i in range(0, len(loading_bar), 6)])
    loading_bar = loading_bar.replace("+", "🔵").replace("-", "⚪️")

    sent_message = await bot.send_message(
        USER_ID,
        f"{loading_bar}  <b>{int(100 / total_days * days_left)}%</b> left."
        f"\n\n<b>{days_left}</b> days left.\n"
        f"<b>{days_wasted}</b> days of this year are wasted."
        "\n<b>#thisyear</b>"
    )

    global LAST_YEARLY_INFO
    try:
        await bot.delete_message(
            chat_id=USER_ID,
            message_id=LAST_YEARLY_INFO
        )
    except:
        pass

    LAST_YEARLY_INFO = sent_message.message_id


async def test_schedules(message):
    await send_hourly(message.bot)
    await send_daily(message.bot)
    await message.bot.delete_message(
        chat_id=USER_ID,
        message_id=message.message_id
    )


async def main():
    bot = Bot(
        BOT_TOKEN,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        ),
    )

    dp = Dispatcher()

    dp.message.register(test_schedules, F.text)

    scheduler = AsyncIOScheduler(
        timezone="Asia/Tashkent"
    )

    scheduler.add_job(
        send_hourly,
        "cron",
        minute=0,
        args=[bot],
    )

    scheduler.add_job(
        send_daily,
        "cron",
        hour=7,
        minute=0,
        args=[bot],
    )

    scheduler.add_job(
        send_daily,
        "cron",
        hour=0,
        minute=0,
        args=[bot],
    )

    scheduler.start()

    print("Bot is running.")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())