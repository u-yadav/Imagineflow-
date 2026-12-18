import logging

from telegram import (
    BotCommand,
    BotCommandScopeChat,
    BotCommandScopeDefault,
)
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from .config import Settings
from .handlers import admin, public
from .storage import UserStore, init_firestore

logger = logging.getLogger(__name__)


async def post_init(application: Application) -> None:
    public_commands = [
        BotCommand("img", "Generate AI image (Mini App / Chat)"),
        BotCommand("find", "Find images via @pic"),
    ]
    await application.bot.set_my_commands(
        public_commands, scope=BotCommandScopeDefault()
    )
    admin_commands = public_commands + [
        BotCommand("ads", "Publish ad broadcast (Admin)"),
        BotCommand("statistics", "View bot user stats (Admin)"),
    ]
    try:
        await application.bot.set_my_commands(
            admin_commands,
            scope=BotCommandScopeChat(chat_id=application.bot_data["settings"].admin_id),
        )
    except TelegramError:
        logger.exception("Could not register the admin command menu.")


def create_application(settings: Settings) -> Application:
    users = UserStore(init_firestore(settings))
    application = (
        Application.builder()
        .token(settings.bot_token)
        .post_init(post_init)
        .build()
    )
    application.bot_data["settings"] = settings
    application.bot_data["users"] = users

    image_conversation = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(public.img_chat_entry, pattern=r"^img_chat$")
        ],
        states={
            public.WAIT_IMG_PROMPT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, public.handle_img_prompt)
            ]
        },
        fallbacks=[CommandHandler("cancel", admin.cancel_cmd)],
        allow_reentry=True,
    )
    ads_conversation = ConversationHandler(
        entry_points=[CommandHandler("ads", admin.ads_cmd)],
        states={
            admin.WAIT_AD_CONTENT: [
                MessageHandler(
                    (filters.TEXT & ~filters.COMMAND) | filters.PHOTO,
                    admin.handle_ad_content,
                )
            ],
            admin.WAIT_AD_LINK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin.handle_ad_link)
            ],
        },
        fallbacks=[CommandHandler("cancel", admin.cancel_cmd)],
        allow_reentry=True,
    )

    application.add_handler(CommandHandler("start", public.start_cmd))
    application.add_handler(CommandHandler("img", public.img_cmd))
    application.add_handler(CommandHandler("find", public.find_cmd))
    application.add_handler(CommandHandler("statistics", admin.statistics_cmd))
    application.add_handler(image_conversation)
    application.add_handler(ads_conversation)
    application.add_handler(
        CallbackQueryHandler(public.find_callback, pattern=r"^open_find$")
    )
    return application


def webhook_configuration(settings: Settings) -> dict:
    options = {
        "listen": "0.0.0.0",
        "port": settings.port,
        "url_path": settings.webhook_path,
        "webhook_url": f"{settings.webhook_url}/{settings.webhook_path}",
        "drop_pending_updates": False,
    }
    if settings.webhook_secret:
        options["secret_token"] = settings.webhook_secret
    return options


def run(settings: Settings) -> None:
    application = create_application(settings)
    logger.info("Starting ImagineFlow webhook on port %s.", settings.port)
    application.run_webhook(**webhook_configuration(settings))
