import asyncio
import logging
from datetime import datetime, timezone

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import Forbidden, RetryAfter, TelegramError
from telegram.ext import Application

from .storage import UserStore

logger = logging.getLogger(__name__)


async def _send_ad(
    bot,
    user_id: int,
    text: str,
    link: str | None,
    photo_file_id: str | None,
) -> None:
    keyboard = (
        InlineKeyboardMarkup([[InlineKeyboardButton("🔗 Open Link", url=link)]])
        if link
        else None
    )
    if photo_file_id:
        await bot.send_photo(
            chat_id=user_id,
            photo=photo_file_id,
            caption=text or None,
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
    else:
        await bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
            disable_web_page_preview=False,
        )


async def broadcast_ad(
    bot,
    users: UserStore,
    ad_text: str,
    ad_link: str | None,
    photo_file_id: str | None = None,
) -> tuple[int, int]:
    sent = failed = 0
    for user_id in users.get_active_user_ids():
        try:
            await _send_ad(bot, user_id, ad_text, ad_link, photo_file_id)
            sent += 1
        except Forbidden:
            users.mark_user_inactive(user_id)
            failed += 1
        except RetryAfter as exc:
            await asyncio.sleep(float(exc.retry_after) + 0.5)
            try:
                await _send_ad(bot, user_id, ad_text, ad_link, photo_file_id)
                sent += 1
            except TelegramError:
                logger.warning("Retry failed for broadcast recipient %s.", user_id)
                failed += 1
        except TelegramError:
            logger.warning("Broadcast failed for recipient %s.", user_id)
            failed += 1

        # Stay below Telegram's approximate per-chat broadcast throughput.
        await asyncio.sleep(0.04)
    return sent, failed


async def run_broadcast_and_report(
    application: Application,
    users: UserStore,
    admin_chat_id: int,
    ad_text: str,
    ad_link: str | None,
    photo_file_id: str | None,
) -> None:
    try:
        sent, failed = await broadcast_ad(
            bot=application.bot,
            users=users,
            ad_text=ad_text,
            ad_link=ad_link,
            photo_file_id=photo_file_id,
        )
        users.save_ad(
            {
                "text": ad_text,
                "link": ad_link,
                "has_photo": bool(photo_file_id),
                "delivered_count": sent,
                "failed_count": failed,
                "published_at": datetime.now(timezone.utc),
            }
        )
        await application.bot.send_message(
            chat_id=admin_chat_id,
            text=(
                "✅ <b>Ad Published!</b>\n"
                f"• Delivered: <b>{sent}</b>\n"
                f"• Skipped/Blocked: <b>{failed}</b>"
            ),
            parse_mode=ParseMode.HTML,
        )
    except Exception:
        logger.exception("Broadcast background task failed.")
        await application.bot.send_message(
            chat_id=admin_chat_id,
            text="⚠️ Broadcast mein error aaya. Server logs check karein.",
        )
