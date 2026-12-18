from urllib.parse import urlsplit

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes, ConversationHandler

from ..broadcasts import run_broadcast_and_report
from ..storage import UserStore

WAIT_AD_CONTENT = 2
WAIT_AD_LINK = 3


def is_admin(user_id: int | None, admin_id: int) -> bool:
    return bool(user_id and admin_id and user_id == admin_id)


def _admin_id(context: ContextTypes.DEFAULT_TYPE) -> int:
    return context.application.bot_data["settings"].admin_id


def _users(context: ContextTypes.DEFAULT_TYPE) -> UserStore:
    return context.application.bot_data["users"]


async def statistics_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if not message or not is_admin(user.id if user else None, _admin_id(context)):
        return
    stats = _users(context).get_stats()
    text = (
        "📊 <b>Bot Statistics</b>\n\n"
        f"• Active Users: <b>{stats['active_users']}</b>\n"
        f"• Inactive/Blocked: <b>{stats['inactive_users']}</b>\n"
        f"• Total Users: <b>{stats['total_users']}</b>\n"
        f"• Images Generated (Chat): <b>{stats['total_images']}</b>\n"
        f"• Ads Broadcasted: <b>{stats['total_ads']}</b>"
    )
    await message.reply_text(text, parse_mode=ParseMode.HTML)


async def ads_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    message = update.effective_message
    if not message or not is_admin(user.id if user else None, _admin_id(context)):
        return ConversationHandler.END
    await message.reply_text(
        "📢 Send ads content (text ya photo with caption bhejo — cancel ke liye /cancel):"
    )
    return WAIT_AD_CONTENT


async def handle_ad_content(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    message = update.effective_message
    if not message:
        return WAIT_AD_CONTENT
    if message.photo:
        context.user_data["ad_photo_id"] = message.photo[-1].file_id
        context.user_data["ad_text"] = (message.caption or "").strip()
    else:
        context.user_data["ad_photo_id"] = None
        context.user_data["ad_text"] = (message.text or "").strip()

    if not context.user_data["ad_text"] and not context.user_data["ad_photo_id"]:
        await message.reply_text("Ad content khali nahi ho sakta. Text ya photo bhejo.")
        return WAIT_AD_CONTENT

    await message.reply_text(
        "🔗 Ab button ke liye link bhejo (<code>https://...</code>)\n"
        "Agar button nahi lagana ho to <code>skip</code> likho:",
        parse_mode=ParseMode.HTML,
    )
    return WAIT_AD_LINK


def _valid_link(value: str) -> bool:
    try:
        parsed = urlsplit(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False


async def handle_ad_link(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    message = update.effective_message
    chat = update.effective_chat
    if not message or not chat:
        return ConversationHandler.END
    raw_link = (message.text or "").strip()
    ad_link = None
    if raw_link.lower() != "skip":
        if not _valid_link(raw_link):
            await message.reply_text(
                "Valid URL bhejo (<code>https://...</code>) ya <code>skip</code> likho:",
                parse_mode=ParseMode.HTML,
            )
            return WAIT_AD_LINK
        ad_link = raw_link

    ad_text = context.user_data.pop("ad_text", "")
    ad_photo_id = context.user_data.pop("ad_photo_id", None)
    await message.reply_text("🚀 Ad sabhi active users ko publish ho raha hai...")

    context.application.create_task(
        run_broadcast_and_report(
            application=context.application,
            users=_users(context),
            admin_chat_id=chat.id,
            ad_text=ad_text,
            ad_link=ad_link,
            photo_file_id=ad_photo_id,
        ),
        name="imagineflow-ad-broadcast",
    )
    return ConversationHandler.END


async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("ad_text", None)
    context.user_data.pop("ad_photo_id", None)
    message = update.effective_message
    if message:
        await message.reply_text("Action cancelled.")
    return ConversationHandler.END
