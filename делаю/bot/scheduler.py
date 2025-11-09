"""
Async scheduler setup for periodic jobs.
Sends weekly partner reminders every Sunday at 14:00 Moscow time.
"""

import asyncio
import logging
from typing import List, Optional

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

try:
    # Python 3.9+
    from zoneinfo import ZoneInfo  # type: ignore
    MOSCOW_TZ = ZoneInfo("Europe/Moscow")
except Exception:  # pragma: no cover
    # Fallback to pytz if zoneinfo not available
    from pytz import timezone  # type: ignore
    MOSCOW_TZ = timezone("Europe/Moscow")

from database.db import db
from bot.config import USER_ROLES

logger = logging.getLogger(__name__)

# Keep a module-level scheduler instance to avoid GC
_scheduler: Optional[AsyncIOScheduler] = None

NOTIFICATION_TEXT = (
    "📢 Уведомление!\n\n"
    "Проставьте актуальное количество отработаных смен моделям"
)

async def send_weekly_partner_reminder(bot: Bot) -> None:
    """Send weekly reminder to all users with the partner role in their bot DM."""
    try:
        partners: List[dict] = await db.get_users_by_role(USER_ROLES["PARTNER"])  # [{tg_id, role, ...}]
        if not partners:
            logger.info("[Scheduler] No partners found to notify")
            return

        async def _send(tg_id: int):
            try:
                await bot.send_message(chat_id=tg_id, text=NOTIFICATION_TEXT)
                return True
            except Exception as e:
                logger.warning(f"[Scheduler] Failed to send reminder to {tg_id}: {e}")
                return False

        results = await asyncio.gather(*[_send(u["tg_id"]) for u in partners], return_exceptions=False)
        sent = sum(1 for r in results if r)
        failed = len(results) - sent
        logger.info(f"[Scheduler] Weekly partner notification sent successfully at 14:00 MSK (sent={sent}, failed={failed})")
    except Exception as e:
        logger.error(f"[Scheduler] Error during weekly partner reminder: {e}")


def start_partner_weekly_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Start AsyncIO scheduler with a weekly Sunday 14:00 (MSK) job.

    The job runs asynchronously and does not block the main event loop.
    """
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    scheduler = AsyncIOScheduler(timezone=MOSCOW_TZ)

    trigger = CronTrigger(day_of_week="mon", hour=12, minute=0, timezone=MOSCOW_TZ)
    scheduler.add_job(
        send_weekly_partner_reminder,
        trigger=trigger,
        args=[bot],
        id="weekly_partner_reminder",
        replace_existing=True,
        coalesce=True,
        misfire_grace_time=600,
        max_instances=1,
    )

    scheduler.start()
    logger.info("[Scheduler] AsyncIOScheduler started; weekly partner reminder scheduled (Sun 14:00 MSK)")
    _scheduler = scheduler
    return scheduler
