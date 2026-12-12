
import os
import re
import httpx

from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.database import (
    init_db,
    add_reminder,
    get_all_reminders,
    get_user_reminders,
    delete_user_reminders
)

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")


async def send_reminder(chat_id, name, dose):

    if not BOT_TOKEN:
        print("Telegram token missing")
        return

    message = (
        "🔔 HEALTHMEMORY MEDICINE REMINDER\n\n"
        f"Medicine: {name}\n"
        f"Dose: {dose or 'Check your prescription'}\n\n"
        "It is time for your scheduled medicine. "
        "Please follow your doctor's prescription."
    )

    try:

        async with httpx.AsyncClient(timeout=20) as client:

            response = await client.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": message
                }
            )

            response.raise_for_status()

    except Exception as e:
        print("Reminder delivery error:", str(e))


def schedule_reminder(reminder):

    reminder_id = reminder["id"]

    hour, minute = map(
        int,
        reminder["reminder_time"].split(":")
    )

    scheduler.add_job(
        send_reminder,
        CronTrigger(
            hour=hour,
            minute=minute,
            timezone="Asia/Kolkata"
        ),
        args=[
            reminder["chat_id"],
            reminder["medicine_name"],
            reminder["dose"]
        ],
        id=f"medrem-{reminder_id}",
        replace_existing=True,
        misfire_grace_time=300
    )


def start_scheduler():

    init_db()

    if not scheduler.running:

        for reminder in get_all_reminders():
            schedule_reminder(reminder)

        scheduler.start()

        print("Medicine reminder scheduler started.")


def register_reminders(chat_id, medications):

    scheduled = 0
    skipped = 0

    for med in medications:

        name = med.get("name")

        if not name:
            skipped += 1
            continue

        times = med.get("reminder_times", [])

        for reminder_time in set(times):

            if not isinstance(reminder_time, str):
                skipped += 1
                continue

            if not re.fullmatch(r"\d{2}:\d{2}", reminder_time):
                skipped += 1
                continue

            hour, minute = map(int, reminder_time.split(":"))

            if hour > 23 or minute > 59:
                skipped += 1
                continue

            reminder_id = add_reminder(
                chat_id,
                name,
                med.get("dose"),
                reminder_time
            )

            reminder = {
                "id": reminder_id,
                "chat_id": str(chat_id),
                "medicine_name": name,
                "dose": med.get("dose"),
                "reminder_time": reminder_time
            }

            if scheduler.running:
                schedule_reminder(reminder)

            scheduled += 1

        if not times:
            skipped += 1

    return {
        "scheduled": scheduled,
        "skipped": skipped
    }


def list_reminders(chat_id):

    return get_user_reminders(chat_id)


def cancel_reminders(chat_id):

    reminders = get_user_reminders(chat_id)

    for reminder in reminders:

        job_id = f"medrem-{reminder['id']}"

        if scheduler.running and scheduler.get_job(job_id):
            scheduler.remove_job(job_id)

    delete_user_reminders(chat_id)

    return len(reminders)
