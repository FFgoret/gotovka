"""
Main application entry point for the Telegram bot.
Handles bot initialization, router setup, and startup logic.
"""

import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.types import Message

# Import configuration and modules
from bot.config import BOT_TOKEN, validate_config, SUPER_ADMIN_ID
from database.db import db
from handlers import super_admin, agent, partner
from bot.scheduler import start_partner_weekly_scheduler  # Scheduler for weekly partner reminders
from keyboards import super_admin_kb, agent_kb, partner_kb
from keyboards.common_kb import show_panel_keyboard, SHOW_PANEL_TEXT
from bot.config import USER_ROLES

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Initialize bot and dispatcher
bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
)
dp = Dispatcher()

async def on_startup():
    """
    Bot startup event handler.
    Initializes database and performs startup tasks.
    """
    logger.info("Bot is starting up...")
    
    # Initialize database
    try:
        await db.init_db()
        logger.info("Database initialized successfully")
        
        # Ensure super admin exists in database
        await db.add_user(SUPER_ADMIN_ID, "super_admin")
        logger.info(f"Super admin user {SUPER_ADMIN_ID} ensured in database")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    # Start weekly scheduler for partner reminders (runs Sun 14:00 MSK)
    try:
        start_partner_weekly_scheduler(bot)
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")
        raise
    
    logger.info("Bot startup completed successfully")

async def on_shutdown():
    """
    Bot shutdown event handler.
    Performs cleanup tasks.
    """
    logger.info("Bot is shutting down...")
    logger.info("Bot shutdown completed")

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """
    Handle /start command - show role-based welcome message.
    
    Args:
        message: Telegram message object
    """
    user_id = message.from_user.id
    user = await db.get_user(user_id)
    
    # TRANSLATED: Welcome message to Russian
    welcome_text = (
        ""
    )
    
    if not user:
        # TRANSLATED: Access denied message to Russian
        welcome_text += (
            "❌ **Требуется доступ**\n\n"
            "У вас ещё нет доступа к этому боту. "
            "Пожалуйста, обратитесь к администратору для назначения роли.\n\n"
            f"Ваш Telegram ID: `{user_id}`"
        )
    else:
        role = user['role']
        
        # TRANSLATED: Super Admin access message to Russian
        if role == "super_admin":
            welcome_text += (
                "**Доступные команды:**\n"
                " /admin - Доступ к панели администратора\n"
                " /start - Показать это приветствие\n\n"
            )
        # TRANSLATED: Agent access message to Russian
        elif role == "agent":
            welcome_text += (
                "**Доступные команды:**\n"
                " /agent - Доступ к панели агента\n"
                " /start - Показать это приветствие\n\n"
            )
        # TRANSLATED: Partner access message to Russian
        elif role == "partner":
            welcome_text += (
                "**Доступные команды:**\n"
                " /partner - Доступ к панели партнёра\n"
                " /start - Показать это приветствие\n\n"
            )
        # TRANSLATED: Unknown role message to Russian
        else:
            welcome_text += (
                f"❓ **Неизвестная роль: {role}**\n\n"
                "Ваша роль не распознана. Пожалуйста, обратитесь к администратору.\n\n"
                f"Ваш Telegram ID: `{user_id}`"
            )
    
    await message.answer(welcome_text, parse_mode="Markdown", reply_markup=show_panel_keyboard())

@dp.message(Command("help"))
async def cmd_help(message: Message):
    """
    Handle /help command - show help information.
    
    Args:
        message: Telegram message object
    """
    # TRANSLATED: Help message to Russian
    help_text = (
        "**Основные команды:**\n"
        "• /start - Приветственное сообщение и информация о роли\n"
        "• /help - Показать это сообщение помощи\n\n"
        "**Команды по ролям:**\n"
        "• /admin - Панель супер админа (только для админа)\n"
        "• /agent - Панель агента (только для агентов)\n"
        "• /partner - Панель партнёра (только для партнёров)\n\n"
        "Если вы столкнулись с какими-либо проблемами, обратитесь к администратору."
    )
    
    await message.answer(help_text, parse_mode="Markdown", reply_markup=show_panel_keyboard())

from aiogram import F

@dp.message(F.text == SHOW_PANEL_TEXT)
async def show_panel_button(message: Message):
    """
    Handle the persistent reply keyboard button "📋 Показать панель".
    Opens the correct panel based on user role.
    """
    user_id = message.from_user.id
    user = await db.get_user(user_id)

    if not user:
        await message.answer("❌ У вас ещё нет роли. Обратитесь к администратору.", reply_markup=show_panel_keyboard())
        return

    role = user.get("role")

    if role == USER_ROLES["SUPER_ADMIN"]:
        await message.answer("📋 Ваша панель:", reply_markup=super_admin_kb.main_menu())
    elif role == USER_ROLES["AGENT"]:
        await message.answer("📋 Ваша панель:", reply_markup=agent_kb.main_menu())
    elif role == USER_ROLES["PARTNER"]:
        await message.answer("📋 Ваша панель:", reply_markup=partner_kb.main_menu())
    else:
        await message.answer("❌ У вас ещё нет роли. Обратитесь к администратору.", reply_markup=show_panel_keyboard())


def setup_routers():
    """
    Setup and register all routers with the dispatcher.
    """
    # Include routers in order of priority
    dp.include_router(super_admin.router)
    dp.include_router(agent.router)
    dp.include_router(partner.router)
    
    logger.info("All routers registered successfully")

async def main():
    """
    Main application function.
    Sets up the bot and starts polling.
    """
    logger.info("Starting Model Management Bot...")
    
    # Validate configuration
    if not validate_config():
        logger.error("Configuration validation failed")
        sys.exit(1)
    
    # Setup routers
    setup_routers()
    
    # Setup startup/shutdown handlers
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    try:
        # Start polling
        logger.info("Bot is ready and starting to poll...")
        await dp.start_polling(bot, skip_updates=True)
    except Exception as e:
        logger.error(f"Error during bot execution: {e}")
        raise
    finally:
        # Cleanup
        await bot.session.close()
        logger.info("Bot session closed")

if __name__ == "__main__":
    """
    Application entry point.
    """
    print("🤖 Model Management Bot")
    print("=" * 50)
    print("Starting application...")
    
    try:
        # Run the bot
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        print("\n👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)