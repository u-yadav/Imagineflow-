import html
import logging
import random

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import ContextTypes, ConversationHandler

from ..config import Settings
from ..images import DEFAULT_HEIGHT, DEFAULT_MODEL, DEFAULT_WIDTH, build_pollinations_url
from ..storage import UserStore

logger = logging.getLogger(__name__)
WAIT_IMG_PROMPT = 1


def services(context: ContextTypes.DEFAULT_TYPE) -> tuple[Settings, UserStore]:
    return context.application.bot_data["settings"], context.application.bot_data["users"]


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if not user or not message:
        return
    _, users = services(context)
    users.upsert_user(user)
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "🎨 Open Image Studio (Mini App)",
                    web_app=WebAppInfo(url=context.application.bot_data["settings"].mini_app_url),
                )
            ],
            [
                InlineKeyboardButton("🖼 Generate in Chat", callback_data="img_chat"),
                InlineKeyboardButton("🔎 Find Image (/find)", callback_data="open_find"),
            ],
        ]
    )
    text = (
        f"Hey {html.escape(user.first_name or 'there')}! 👋\n\n"
        "<b>ImagineFlow Bot</b> me aapka swagat hai:\n"
        "• /img — AI image banao (Mini App ya seedha chat me)\n"
        "• /find — Free image search (@pic se)"
    )
    await message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=keyboard)


async def img_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if not message:
        return
    if user:
        _, users = services(context)
        users.upsert_user(user)
    settings, _ = services(context)
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "✨ Generate Image in Mini App",
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            ],
            [InlineKeyboardButton("💬 Generate Image in Chat", callback_data="img_chat")],
        ]
    )
    await message.reply_text(
        "Image kaise generate karni hai? Neeche se option choose karo:",
        reply_markup=keyboard,
    )


async def img_chat_entry(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    query = update.callback_query
    if not query:
        return ConversationHandler.END
    await query.answer()
    await query.message.reply_text(
        "✍️ Apna image prompt bhejo (cancel karne ke liye /cancel likho):"
    )
    return WAIT_IMG_PROMPT


async def handle_img_prompt(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> int:
    message = update.effective_message
    user = update.effective_user
    if not message or not user:
        return ConversationHandler.END
    prompt = (message.text or "").strip()
    if not prompt:
        await message.reply_text("Prompt khali nahi ho sakta. Dobara likho.")
        return WAIT_IMG_PROMPT

    settings, users = services(context)
    seed = random.randint(1000, 99999999)
    image_url = build_pollinations_url(prompt=prompt, seed=seed)
    status_message = await message.reply_text("⏳ Image generate ho rahi hai...")
    safe_prompt = html.escape(prompt)
    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔗 Open Full Image", url=image_url)],
            [
                InlineKeyboardButton(
                    "✨ Open in Mini App",
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            ],
        ]
    )

    try:
        await message.reply_photo(
            photo=image_url,
            caption=(
                f"🎨 <b>Prompt:</b> {safe_prompt}\n"
                f"<code>model: {DEFAULT_MODEL} | {DEFAULT_WIDTH}x{DEFAULT_HEIGHT} | seed: {seed}</code>"
            ),
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
        users.increment_user_images(user.id)
        try:
            await status_message.delete()
        except TelegramError:
            logger.debug("Could not remove the image-generation status message.")
    except TelegramError as exc:
        logger.warning("Sending generated image as a photo failed: %s", exc)
        try:
            await status_message.edit_text(
                "⚠️ Image direct load nahi hui (Pollinations slow ya rate-limited ho sakta hai).\n"
                "Neeche link par click karke image dekh lo:\n\n"
                f"🎨 <b>Prompt:</b> {safe_prompt}\n"
                f'<a href="{html.escape(image_url, quote=True)}">Generated image</a>',
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard,
            )
        except TelegramError:
            logger.exception("Could not send generated-image fallback to user %s.", user.id)

    return ConversationHandler.END


async def send_find_message(message) -> None:
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔎 Open @pic Bot", url="https://t.me/pic")]]
    )
    await message.reply_text(
        "Click on the button to find an image, ya message box me tap-to-copy karke type karo:\n\n"
        "<code>@pic </code><i>apna search topic</i>",
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
    )


async def find_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.effective_message
    if user:
        _, users = services(context)
        users.upsert_user(user)
    if message:
        await send_find_message(message)


async def find_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query:
        await query.answer()
        await send_find_message(query.message)
