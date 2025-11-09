"""
Super admin handlers module.
Contains all handlers for super admin functionality.
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder
import logging
import asyncio

from database.db import db
from keyboards import super_admin_kb, partner_kb
from bot.config import USER_ROLES, SUPER_ADMIN_ID, MODEL_STATUSES, OPERATOR_STATUSES, ADMIN_IDS, TYPE_LABELS_RU

# Localized role names for user notifications
ROLE_NAMES_RU = {
    USER_ROLES["SUPER_ADMIN"]: "Администратор",
    USER_ROLES["AGENT"]: "Агент",
    USER_ROLES["PARTNER"]: "Партнёр",
}

logger = logging.getLogger(__name__)

# Create router for super admin
router = Router()

# FSM States for super admin operations
class AdminStates(StatesGroup):
    waiting_for_agent_id = State()
    waiting_for_partner_id = State()
    waiting_for_partner_type = State()
    waiting_for_partner_name = State()
    waiting_for_partner_description = State()
    editing_partner_description = State()

# FSM for announcements
class AnnouncementStates(StatesGroup):
    waiting_for_photo = State()
    waiting_for_text = State()
    confirming = State()

# FSM for info updates
class InfoStates(StatesGroup):
    waiting_for_photo = State()
    waiting_for_text = State()
    confirming = State()

# Helper function for safe message editing
async def safe_edit_message(callback: CallbackQuery, text: str, reply_markup=None, parse_mode="Markdown", remove_media=False):
    """Safely edit a message, handling text, photo, video, and media messages"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    try:
        # Always remove old buttons first to prevent inactive buttons
        if callback.message.reply_markup:
            try:
                await callback.message.edit_reply_markup(reply_markup=None)
            except TelegramBadRequest:
                pass  # Ignore if we can't remove buttons
        
        # If we need to remove media (e.g., going back to main menu), delete and send new message
        if remove_media and (callback.message.photo or callback.message.video or callback.message.media_group_id):
            try:
                await callback.message.delete()
                await callback.message.answer(
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode
                )
                return
            except TelegramBadRequest:
                pass  # Fallback to editing if deletion fails
        
        # Update the message based on its type
        if callback.message.text:
            await callback.message.edit_text(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        elif callback.message.photo or callback.message.video or callback.message.media_group_id:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        else:
            # For other message types, send a new message
            await callback.message.answer(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message: {e}")
        # Fallback: delete old message and send new one
        try:
            await callback.message.delete()
            await callback.message.answer(
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode
            )
        except Exception as fallback_error:
            logger.error(f"Failed to send fallback message: {fallback_error}")
            try:
                await callback.answer("✅ Действие выполнено (интерфейс не обновился из-за технической проблемы)", show_alert=True)
            except:
                pass

# Filter to restrict access to super admin only
def is_super_admin(message_or_callback):
    """Check if user is super admin"""
    user_id = message_or_callback.from_user.id
    return user_id in set(ADMIN_IDS)

@router.message(Command("admin"))
async def admin_start(message: Message):
    """
    Handle /admin command - show super admin main menu.
    
    Args:
        message: Telegram message object
    """
    if not is_super_admin(message):
        # TRANSLATED: Access denied message
        await message.answer("❌ Доступ запрещён. У вас нет прав администратора.")
        return
    
    # TRANSLATED: Super Admin panel welcome
    await message.answer(
        "🔑 **Панель Супер Админа**\n\n"
        "Добро пожаловать в панель управления. Выберите опцию:",
        reply_markup=super_admin_kb.main_menu(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "admin_back_main")
async def back_to_main_menu(callback: CallbackQuery):
    """Handle back to main menu button"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # TRANSLATED: Main admin text
    main_text = (
        "🔑 **Панель Супер Админа**\n\n"
        "Добро пожаловать в панель управления. Выберите опцию:"
    )
    
    # Use safe editing with media removal for back to main
    await safe_edit_message(
        callback,
        main_text,
        reply_markup=super_admin_kb.main_menu(),
        remove_media=True  # Remove photos/videos when going back to main
    )
    
    await callback.answer()

# Users management handlers
@router.callback_query(F.data == "admin_new_operators")
async def admin_new_operators(callback: CallbackQuery):
    """Show all operators with status 'На рассмотрении'"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    pending = await db.get_operators_by_status(OPERATOR_STATUSES[0])
    if not pending:
        await safe_edit_message(
            callback,
            "🆕 Новые операторы\n\n✅ Нет новых заявок.",
            reply_markup=super_admin_kb.back_to_main(),
            remove_media=True
        )
        await callback.answer()
        return
    # Edit current message to header, then send each operator card
    await safe_edit_message(
        callback,
        f"🆕 Новые операторы\n\nВсего: {len(pending)}",
        reply_markup=super_admin_kb.back_to_main(),
        remove_media=True
    )
    for op in pending:
        text = (
            f"👤 Оператор @{op['telegram_username']}\n\n"
            f"Возраст: {op['age']}\n"
            f"Английский: {op['english_level']}\n"
            f"ПК: {op['pc_config']}\n"
            f"Опыт: {op['experience']}\n"
            f"Доступность: {op['available']}\n"
            f"Статус: {op['status']}\n"
        )
        await callback.message.answer(text, reply_markup=super_admin_kb.operator_actions_for(op), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data == "admin_all_operators")
async def admin_all_operators(callback: CallbackQuery):
    """Show list of all operators (username — status) as buttons"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    ops = await db.get_all_operators()
    text = "👥 Операторы\n\nВыберите оператора для подробностей:"
    await safe_edit_message(
        callback,
        text,
        reply_markup=super_admin_kb.operators_list(ops),
        remove_media=True
    )
    await callback.answer()
    return

@router.callback_query(F.data.startswith("admin_view_operator_"))
async def admin_view_operator(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    op_id = int(callback.data.split("_")[-1])
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    text = (
        f"👤 Оператор: @{op['telegram_username']}\n"
        f"📅 Возраст: {op['age']}\n"
        f"💬 Английский: {op['english_level']}\n"
        f"💻 ПК: {op['pc_config']}\n"
        f"⚙️ Опыт: {op['experience']}\n"
        f"🔗 Юзернейм Telegram: @{op['telegram_username']}\n"
        f"⏰ График работы: {op['available']}\n"
        f"📍 Статус: {op['status']}\n"
    )
    await safe_edit_message(
        callback,
        text,
        reply_markup=super_admin_kb.operator_detail_actions(op)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_operator_process_"))
async def admin_operator_process(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    op_id = int(callback.data.split("_")[-1])
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[1])  # Обрабатывается
    # Update admin message
    # Re-render full profile after status update
    op = await db.get_operator(op_id)
    text = (
        f"👤 Оператор: @{op['telegram_username']}\n"
        f"📅 Возраст: {op['age']}\n"
        f"💬 Английский: {op['english_level']}\n"
        f"💻 ПК: {op['pc_config']}\n"
        f"⚙️ Опыт: {op['experience']}\n"
        f"🔗 Юзернейм Telegram: @{op['telegram_username']}\n"
        f"⏰ График работы: {op['available']}\n"
        f"📍 Статус: {op['status']}\n"
    )
    try:
        await callback.message.edit_text(text, reply_markup=super_admin_kb.operator_detail_actions(op), parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    # Notify agent
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text=f"ℹ️ Ваш оператор @{op['telegram_username']} сейчас обрабатывается."
        )
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("admin_accept_operator_"))
async def admin_accept_operator(callback: CallbackQuery):
    """
    Accept newly submitted operator: set status to "Обрабатывается" and notify the agent.
    """
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    try:
        op_id = int(callback.data.split("_")[-1])
    except Exception:
        await callback.answer("❌ Некорректный идентификатор оператора.", show_alert=True)
        return
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[1])  # Обрабатывается
    # Update admin message UI (optional)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    # Notify agent per requirement
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text="✅ Ваш оператор принят на обработку администратором."
        )
    except Exception:
        pass
    await callback.answer("✅ Принято на обработку")


@router.callback_query(F.data.startswith("admin_reject_operator_"))
async def admin_reject_operator(callback: CallbackQuery):
    """
    Reject newly submitted operator: set status to "Отклонён" and notify the agent.
    """
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    try:
        op_id = int(callback.data.split("_")[-1])
    except Exception:
        await callback.answer("❌ Некорректный идентификатор оператора.", show_alert=True)
        return
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[3])  # ⛔ Отклонён
    # Update admin message UI (optional)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
    # Notify agent per requirement
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text="❌ Ваша заявка на оператора была отклонена администратором."
        )
    except Exception:
        pass
    await callback.answer("❌ Отклонено")

@router.callback_query(F.data.startswith("admin_operator_reject_"))
async def admin_operator_reject(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    op_id = int(callback.data.split("_")[-1])
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[3])  # ⛔ Отклонён
    # Re-render full profile after status update
    op = await db.get_operator(op_id)
    text = (
        f"👤 Operator: @{op['telegram_username']}\n"
        f"📅 Age: {op['age']}\n"
        f"💬 English Level: {op['english_level']}\n"
        f"💻 PC Config: {op['pc_config']}\n"
        f"⚙️ Experience: {op['experience']}\n"
        f"🔗 Telegram Username: @{op['telegram_username']}\n"
        f"⏰ Work Schedule: {op['available']}\n"
        f"📍 Status: {op['status']}\n"
    )
    try:
        await callback.message.edit_text(text, reply_markup=super_admin_kb.operator_detail_actions(op), parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text=f"❌ Ваш оператор @{op['telegram_username']} отклонён Супер Админом.",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("admin_operator_pending_"))
async def admin_operator_pending(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    op_id = int(callback.data.split("_")[-1])
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[0])  # На рассмотрении
    # Re-render full profile after status update
    op = await db.get_operator(op_id)
    text = (
        f"👤 Оператор: @{op['telegram_username']}\n"
        f"📅 Возраст: {op['age']}\n"
        f"💬 Английский: {op['english_level']}\n"
        f"💻 ПК: {op['pc_config']}\n"
        f"⚙️ Опыт: {op['experience']}\n"
        f"🔗 Юзернейм Telegram: @{op['telegram_username']}\n"
        f"⏰ График работы: {op['available']}\n"
        f"📍 Статус: {op['status']}\n"
    )
    try:
        await callback.message.edit_text(text, reply_markup=super_admin_kb.operator_detail_actions(op), parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    # Optional notify agent
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text=f"ℹ️ Ваш оператор @{op['telegram_username']} снова на рассмотрении.",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await callback.answer()

@router.callback_query(F.data.startswith("admin_operator_working_"))
async def admin_operator_working(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    op_id = int(callback.data.split("_")[-1])
    op = await db.get_operator(op_id)
    if not op:
        await callback.answer("❌ Оператор не найден.", show_alert=True)
        return
    await db.update_operator_status(op_id, OPERATOR_STATUSES[2])  # Работает
    # Re-render full profile after status update
    op = await db.get_operator(op_id)
    text = (
        f"👤 Оператор: @{op['telegram_username']}\n"
        f"📅 Возраст: {op['age']}\n"
        f"💬 Английский: {op['english_level']}\n"
        f"💻 ПК: {op['pc_config']}\n"
        f"⚙️ Опыт: {op['experience']}\n"
        f"🔗 Юзернейм Telegram: @{op['telegram_username']}\n"
        f"⏰ График работы: {op['available']}\n"
        f"📍 Статус: {op['status']}\n"
    )
    try:
        await callback.message.edit_text(text, reply_markup=super_admin_kb.operator_detail_actions(op), parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    try:
        await callback.bot.send_message(
            chat_id=op['agent_id'],
            text=f"✅ Ваш оператор @{op['telegram_username']} одобрен и теперь работает!",
            parse_mode="Markdown"
        )
    except Exception:
        pass
    await callback.answer()

@router.callback_query(F.data == "admin_users")
async def show_users_menu(callback: CallbackQuery):
    """Show users management menu"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await callback.message.edit_text(
        "👥 **Управление пользователями**\n\n"
        "Выберите тип пользователей для просмотра:",
        reply_markup=super_admin_kb.users_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data == "admin_view_agents")
async def view_agents(callback: CallbackQuery):
    """Show all agents"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    agents = await db.get_users_by_role(USER_ROLES["AGENT"])
    
    if not agents:
        text = "👨‍💼 **Список агентов**\n\n❌ Агенты не найдены."
    else:
        text = "👨‍💼 **Список агентов**\n\n"
        for i, agent in enumerate(agents, 1):
            text += f"{i}. ID: `{agent['tg_id']}`\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=super_admin_kb.back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data == "admin_view_partners_list")
async def view_partners_list(callback: CallbackQuery):
    """Show all partners (simple list)"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partners = await db.get_partners()
    
    if not partners:
        text = "🤝 **Список партнёров**\n\n❌ Партнёры не найдены."
    else:
        text = "🤝 **Список партнёров**\n\n"
        for i, partner in enumerate(partners, 1):
            type_ru = TYPE_LABELS_RU.get(partner.get('partner_type','Online'), partner.get('partner_type','Online'))
            text += f"{i}. **{type_ru} | {partner['name']}** (ID: `{partner['tg_id']}`)\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=super_admin_kb.back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

# Applications management handlers
@router.callback_query(F.data == "admin_applications")
async def show_applications_menu(callback: CallbackQuery):
    """Show applications management menu"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    menu_text = (
        "📋 **Управление заявками**\n\n"
        "Выберите статус заявок для просмотра:"
    )
    try:
        await callback.message.edit_text(
            text=menu_text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        await callback.message.answer(
            text=menu_text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    await callback.answer()

@router.callback_query(F.data == "admin_pending_apps")
async def show_pending_applications(callback: CallbackQuery):
    """Show pending applications"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    applications = await db.get_applications_by_status("pending_admin")
    
    if not applications:
        empty_text = (
            "⏳ **Заявки на рассмотрении**\n\n"
            "✅ Нет незавершенных заявок."
        )
        try:
            await callback.message.edit_text(
                text=empty_text or ".",
                reply_markup=super_admin_kb.applications_menu(),
                parse_mode="Markdown"
            )
        except TelegramBadRequest:
            await callback.message.answer(
                text=empty_text or ".",
                reply_markup=super_admin_kb.applications_menu(),
                parse_mode="Markdown"
            )
        await callback.answer()
        return
    
    # Show first application
    app = applications[0]
    text = (
        "🆕 Новая заявка от агента\n\n"
        "📸 Фото\n"
        f"👩 Имя: {app['name']}\n"
        f"🎂 Возраст: {app['age']}\n"
        f"💬 Telegram: @{app['telegram']}\n"
        f"📝 Доп. инфа: {app.get('additional_info', '') or '—'}\n\n"
        f"Agent ID: {app['agent_id']}\n"
        f"Partner ID: {app['partner_id']}"
    )
    
    # Show the model photo if available
    if app['photo']:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=app['photo'],
            caption=text,
            reply_markup=super_admin_kb.application_actions(app['id']),
            parse_mode="Markdown"
        )
    else:
        safe_text = text or "."
        try:
            await callback.message.edit_text(
                text=safe_text,
                reply_markup=super_admin_kb.application_actions(app['id']),
                parse_mode="Markdown"
            )
        except TelegramBadRequest:
            await callback.message.answer(
                text=safe_text,
                reply_markup=super_admin_kb.application_actions(app['id']),
                parse_mode="Markdown"
            )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_approve_app_"))
async def approve_application(callback: CallbackQuery):
    """Approve a model application"""
    # Fix: improved callback handling and DB updates
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    try:
        app_id = int(callback.data.split("_")[3])
        logger.info(f"Processing approval for application {app_id}")
        
        # Get application and model data first
        app_data = await db.get_application_with_model_data(app_id)
        if not app_data:
            await callback.answer("❌ Заявка не найдена.", show_alert=True)
            return
        
        # Update application status to approved
        app_success = await db.update_application_status(app_id, "approved")
        logger.info(f"Application database update result for app {app_id}: {app_success}")
        
        # Update model status to 'Одобренна администратором' (Accepted by admin)
        model_id = app_data['model_id']
        model_success = await db.update_model_status(model_id, MODEL_STATUSES[6])  # "Одобренна администратором"
        logger.info(f"Model status database update result for model {model_id}: {model_success}")
        
        if app_success and model_success:
            # Edit the current message (handle both text and photo messages)
            confirmation_text = (
                "✅ Заявка обработана.\n\n"
                f"Модель: {app_data['name']}\n"
                f"Возраст: {app_data['age']}\n"
                f"Партнёр ID: {app_data['partner_id']}\n\n"
                "Одобрено администратором и передано партнёру."
            )
            
            try:
                if callback.message.photo:
                    await callback.message.edit_caption(
                        caption=confirmation_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
                else:
                    await callback.message.edit_text(
                        text=confirmation_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
            except TelegramBadRequest as edit_error:
                logger.warning(f"Failed to edit message: {edit_error}")
                await callback.message.answer(
                    text=confirmation_text or ".",
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            
            # Notify the partner with photo if available
            try:
                type_ru = TYPE_LABELS_RU.get(app_data.get('model_type','Online'), app_data.get('model_type','Online'))
                sub_partner_name = app_data.get('sub_partner_name', '')
                type_display = f"{type_ru} | {sub_partner_name}" if sub_partner_name else type_ru
                partner_notification = (
                    "🆕 Новая модель одобрена администратором!\n\n"

                    f"👩 Имя: {app_data['name']}\n"
                    f"🎂 Возраст: {app_data['age']}\n"
                    f"🏷️ Тип: {type_display}\n"
                    f"💬 Telegram: @{app_data['telegram']}\n"
                    f"📝 Доп. инфа: {app_data.get('additional_info', '') or '—'}\n\n"
                    "Выберите действие ниже:"
                )
                
                if app_data.get('photo'):
                    await callback.bot.send_photo(
                        chat_id=app_data['partner_id'],
                        photo=app_data['photo'],
                        caption=partner_notification,
                        reply_markup=partner_kb.model_actions(app_data['model_id'], MODEL_STATUSES[6]),
                        parse_mode="Markdown"
                    )
                else:
                    await callback.bot.send_message(
                        chat_id=app_data['partner_id'],
                        text=partner_notification,
                        reply_markup=partner_kb.model_actions(app_data['model_id'], MODEL_STATUSES[6]),
                        parse_mode="Markdown"
                    )
                
                logger.info(f"Application {app_id} approved and partner {app_data['partner_id']} notified")
            except Exception as notify_error:
                logger.warning(f"Failed to notify partner {app_data['partner_id']}: {notify_error}")
                # Don't fail the whole operation if notification fails
            
            # Notify the agent
            try:
                await callback.bot.send_message(
                    chat_id=app_data['agent_id'],
                    text="✅ Ваша модель была одобрена администратором и передана партнёру.",
                    parse_mode="Markdown"
                )
            except Exception as agent_notify_error:
                logger.warning(f"Failed to notify agent {app_data['agent_id']}: {agent_notify_error}")
                
        else:
            error_text = (
                "❌ **Ошибка**\n\n"
                "Не удалось одобрить заявку. Попробуйте снова."
            )
            try:
                if callback.message.photo:
                    await callback.message.edit_caption(
                        caption=error_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
                else:
                    await callback.message.edit_text(
                        text=error_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
            except TelegramBadRequest as edit_error:
                logger.warning(f"Failed to edit error message: {edit_error}")
                await callback.message.answer(
                    text=error_text or ".",
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            
    except Exception as e:
        logger.error(f"Error in approve_application: {e}")
        error_text = (
            "❌ **Ошибка**\n\n"
            "Произошла ошибка при обработке одобрения. Попробуйте снова."
        )
        try:
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=error_text,
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            else:
                await callback.message.edit_text(
                    text=error_text,
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
        except TelegramBadRequest as edit_error:
            logger.warning(f"Failed to edit error message: {edit_error}")
            await callback.message.answer(
                text=error_text or ".",
                reply_markup=super_admin_kb.applications_menu(),
                parse_mode="Markdown"
            )
    
    # Always answer the callback to prevent hanging
    await callback.answer()

@router.callback_query(F.data.startswith("admin_reject_app_"))
async def reject_application(callback: CallbackQuery):
    """Reject a model application"""
    # Fix: improved callback handling and DB updates + model status update + agent notification
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    try:
        app_id = int(callback.data.split("_")[3])
        logger.info(f"Processing rejection for application {app_id}")
        
        # Get application data first for logging and notifications
        app_data = await db.get_application_with_model_data(app_id)
        
        if not app_data:
            await callback.answer("❌ Заявка не найдена.")
            return
        
        # Update application status to rejected
        app_success = await db.update_application_status(app_id, "rejected")
        logger.info(f"Application database update result for app {app_id}: {app_success}")
        
        # Update model status to rejected
        model_id = app_data['model_id']
        model_success = await db.update_model_status(model_id, "⛔ Отклонена администратором")
        logger.info(f"Model status database update result for model {model_id}: {model_success}")
        
        if app_success and model_success:
            model_name = app_data['name']
            agent_id = app_data['agent_id']
            
            # TRANSLATED: Rejection confirmation message for admin
            rejection_text = (
                "✅ Заявка обработана.\n\n"
                "❌ Заявка отклонена\n\n"
                f"Модель: {model_name}\n\n"
                "Модель не будет видна партнёрам. Агент получил уведомление."
            )
            
            try:
                if callback.message.photo:
                    await callback.message.edit_caption(
                        caption=rejection_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
                else:
                    await callback.message.edit_text(
                        text=rejection_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
            except TelegramBadRequest as edit_error:
                logger.warning(f"Failed to edit message: {edit_error}")
                await callback.message.answer(
                    text=rejection_text or ".",
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            
            # Send notification to the agent
            try:
                # TRANSLATED: Agent notification message for rejection
                agent_notification = (
                    "❌ Ваша модель была отклонена администратором."
                )
                
                await callback.bot.send_message(
                    chat_id=agent_id,
                    text=agent_notification,
                    parse_mode="Markdown"
                )
                
                logger.info(f"Agent {agent_id} notified about rejection of model {model_name}")
            except Exception as notify_error:
                logger.warning(f"Failed to notify agent {agent_id} about rejection: {notify_error}")
                # Don't fail the whole operation if notification fails
                
            logger.info(f"Application {app_id} and model {model_id} rejected by admin")
        else:
            error_text = (
                "❌ **Ошибка**\n\n"
                "Не удалось отклонить заявку. Попробуйте снова."
            )
            try:
                if callback.message.photo:
                    await callback.message.edit_caption(
                        caption=error_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
                else:
                    await callback.message.edit_text(
                        text=error_text,
                        reply_markup=super_admin_kb.applications_menu(),
                        parse_mode="Markdown"
                    )
            except TelegramBadRequest as edit_error:
                logger.warning(f"Failed to edit error message: {edit_error}")
                await callback.message.answer(
                    text=error_text or ".",
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            
    except Exception as e:
        logger.error(f"Error in reject_application: {e}")
        error_text = (
            "❌ **Ошибка**\n\n"
            "Произошла ошибка при обработке отклонения. Попробуйте снова."
        )
        try:
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=error_text,
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
            else:
                await callback.message.edit_text(
                    text=error_text,
                    reply_markup=super_admin_kb.applications_menu(),
                    parse_mode="Markdown"
                )
        except TelegramBadRequest as edit_error:
            logger.warning(f"Failed to edit error message: {edit_error}")
            await callback.message.answer(
                text=error_text or ".",
                reply_markup=super_admin_kb.applications_menu(),
                parse_mode="Markdown"
            )
    
    # Always answer the callback to prevent hanging
    await callback.answer()

@router.callback_query(F.data == "admin_approved_apps")
async def show_approved_applications(callback: CallbackQuery):
    """Show approved applications"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    applications = await db.get_applications_by_status("approved")
    
    text = "✅ **Одобренные заявки**\n\n"
    if not applications:
        text += "Нет одобренных заявок."
    else:
        for i, app in enumerate(applications, 1):
            text += f"{i}. **{app['name']}** (Age: {app['age']})\n"
    
    try:
        await callback.message.edit_text(
            text=text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        await callback.message.answer(
            text=text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    await callback.answer()

@router.callback_query(F.data == "admin_agent_applications")
async def admin_agent_applications(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    apps = await db.get_agent_applications_by_status('pending')
    if not apps:
        await safe_edit_message(
            callback,
            "🧾 Заявки агентов\n\n✅ Нет заявок на рассмотрении.",
            reply_markup=super_admin_kb.back_to_main(),
            remove_media=True
        )
        await callback.answer()
        return
    await safe_edit_message(
        callback,
        f"🧾 Заявки агентов\n\nВсего: {len(apps)}",
        reply_markup=super_admin_kb.back_to_main(),
        remove_media=True
    )
    for a in apps:
        text = (
            "🆕 Новая заявка агента!\n\n"
            f"👤 Имя: {(await callback.bot.get_chat(a['tg_id'])).full_name if True else ''}\n"
            f"🔗 Username: @{a['username']}\n"
            f"🆔 Telegram ID: {a['tg_id']}\n"
            f"🎂 Возраст: {a['age']}\n"
            f"📍 Источник: {a['found_us']}\n"
        )
        try:
            await callback.message.answer(text, reply_markup=super_admin_kb.agent_application_actions(a['tg_id']), parse_mode="Markdown")
        except Exception:
            # Fallback without name if get_chat fails
            text = (
                "🆕 Новая заявка агента!\n\n"
                f"🔗 Username: @{a['username']}\n"
                f"🆔 Telegram ID: {a['tg_id']}\n"
                f"🎂 Возраст: {a['age']}\n"
                f"📍 Источник: {a['found_us']}\n"
            )
            await callback.message.answer(text, reply_markup=super_admin_kb.agent_application_actions(a['tg_id']), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data.startswith("admin_approve_agent_"))
async def admin_approve_agent(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    tg_id = int(callback.data.split("_")[-1])
    app = await db.get_agent_application_by_tg_id(tg_id)
    if not app or app.get('status') != 'pending':
        await callback.answer("❌ Заявка не найдена или уже обработана.", show_alert=True)
        return
    ok1 = await db.update_agent_application_status(tg_id, 'approved')
    ok2 = await db.add_user(tg_id, USER_ROLES["AGENT"])
    if ok1 and ok2:
        try:
            await callback.message.edit_text(
                "✅ Заявка агента одобрена. Роль присвоена.",
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        except TelegramBadRequest:
            pass
        # Notify the applicant
        try:
            await callback.bot.send_message(
                chat_id=tg_id,
                text=(
                    "🎉 Поздравляем!\n"
                    "Вам присвоена роль Агента. Используйте /agent для доступа к панели."
                )
            )
        except Exception:
            pass
    else:
        await callback.answer("❌ Ошибка присвоения роли.", show_alert=True)
    await callback.answer()

@router.callback_query(F.data.startswith("admin_reject_agent_"))
async def admin_reject_agent(callback: CallbackQuery):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    tg_id = int(callback.data.split("_")[-1])
    app = await db.get_agent_application_by_tg_id(tg_id)
    if not app or app.get('status') != 'pending':
        await callback.answer("❌ Заявка не найдена или уже обработана.", show_alert=True)
        return
    ok = await db.update_agent_application_status(tg_id, 'rejected')
    if ok:
        try:
            await callback.message.edit_text(
                "❌ Заявка агента отклонена.",
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        except TelegramBadRequest:
            pass
        try:
            await callback.bot.send_message(
                chat_id=tg_id,
                text="❌ Ваша заявка агента была отклонена администратором."
            )
        except Exception:
            pass
    else:
        await callback.answer("❌ Не удалось обновить статус заявки.", show_alert=True)
    await callback.answer()

@router.callback_query(F.data == "admin_rejected_apps")
async def show_rejected_applications(callback: CallbackQuery):
    """Show rejected applications"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    applications = await db.get_applications_by_status("rejected")
    
    text = "❌ **Отклонённые заявки**\n\n"
    if not applications:
        text += "Нет отклонённых заявок."
    else:
        for i, app in enumerate(applications, 1):
            text += f"{i}. **{app['name']}** (Возраст: {app['age']})\n"
    
    try:
        await callback.message.edit_text(
            text=text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        await callback.message.answer(
            text=text or ".",
            reply_markup=super_admin_kb.applications_menu(),
            parse_mode="Markdown"
        )
    await callback.answer()

# Partners management handlers
@router.callback_query(F.data == "admin_partners")
async def show_partners_menu(callback: CallbackQuery):
    """Show partners management menu"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещен.")
        return
    
    partners = await db.get_partners()
    
    if not partners:
        await callback.message.edit_text(
            "🤝 **Управление партнерами**\n\n"
            "❌ Партнеров не найдено.\n"
            "Используйте функцию «Добавить партнера», чтобы создать новых партнеров.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        "🤝 **Управление партнерами**\n\n"
        "Выберите партнера, чтобы просмотреть информацию или удалить:",
        reply_markup=super_admin_kb.partners_menu(partners),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_partner_info_"))
async def show_partner_info(callback: CallbackQuery):
    """Show partner information"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещен.")
        return
    
    partner_id = int(callback.data.split("_")[3])
    partner = await db.get_partner(partner_id)
    
    if not partner:
        await callback.answer("❌ Партнер не найден.")
        return
    
    type_ru = TYPE_LABELS_RU.get(partner.get('partner_type','Online'), partner.get('partner_type','Online'))
    text = (
        f"🤝 **Информация о партнёре**\n\n"
        f"**Имя:** {type_ru} | {partner['name']}\n"
        f"**Telegram ID:** `{partner['tg_id']}`\n"
        f"**Описание:**\n{partner['description'] or 'Описание не задано.'}"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=super_admin_kb.edit_partner_info(partner_id),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_edit_partner_desc_"))
async def edit_partner_description(callback: CallbackQuery, state: FSMContext):
    """Start editing partner description"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещен.")
        return
    
    partner_id = int(callback.data.split("_")[4])
    await state.update_data(partner_id=partner_id)
    await state.set_state(AdminStates.editing_partner_description)
    
    await callback.message.edit_text(
        "✏️ **Редактировать описание партнера**\n\n"
        "Отправить новое описание для этого партнера:",
        reply_markup=super_admin_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AdminStates.editing_partner_description)
async def save_partner_description(message: Message, state: FSMContext):
    """Save new partner description"""
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещен.")
        return
    
    data = await state.get_data()
    partner_id = data['partner_id']
    new_description = message.text
    
    success = await db.update_partner_description(partner_id, new_description)
    
    if success:
        await message.answer(
            "✅ **Описание Обновлено**\n\n"
            "Описание партнера успешно обновлено.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
    else:
        await message.answer(
            "❌ **Ошибка**\n\n"
            "Не удалось обновить описание. Повторите попытку.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
    
    await state.clear()

@router.callback_query(F.data.startswith("admin_delete_partner_"))
async def confirm_delete_partner(callback: CallbackQuery):
    """Confirm partner deletion"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещен.")
        return
    
    partner_id = int(callback.data.split("_")[3])
    partner = await db.get_partner(partner_id)
    
    if not partner:
        await callback.answer("❌ Партнер не найден.")
        return
    
    await callback.message.edit_text(
        f"⚠️ **Подтвердить удаление**\n\n"
        f"Вы уверены, что хотите удалить партнера? **{partner['name']}**?\n"
        f"Это действие нельзя отменить.",
        reply_markup=super_admin_kb.confirm_delete_partner(partner_id),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("admin_confirm_delete_partner_"))
async def delete_partner(callback: CallbackQuery):
    """Delete partner"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = int(callback.data.split("_")[4])
    success = await db.delete_partner(partner_id)
    
    if success:
        await callback.message.edit_text(
            "✅ **Партнёр удалён**\n\n"
            "Партнёр был успешно удалён.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
    else:
        await callback.message.edit_text(
            "❌ **Ошибка**\n\n"
            "Не удалось удалить партнёра. Попробуйте снова.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
    
    await callback.answer()

# Announcement and Info features
@router.callback_query(F.data == "admin_make_announcement")
async def start_announcement(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    await state.set_state(AnnouncementStates.waiting_for_photo)
    await safe_edit_message(
        callback,
        "📢 Создание объявления\n\nОтправьте фото для объявления или введите 1, чтобы пропустить.",
        reply_markup=super_admin_kb.cancel_operation(),
        remove_media=True
    )
    await callback.answer()

@router.message(AnnouncementStates.waiting_for_photo)
async def announcement_get_photo(message: Message, state: FSMContext):
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.text and message.text.strip() == "1":
        photo_id = None
    else:
        await message.answer("Отправьте фото или введите 1 для пропуска.")
        return
    await state.update_data(announce_photo_id=photo_id)
    await state.set_state(AnnouncementStates.waiting_for_text)
    await message.answer("Теперь отправьте текст объявления:", reply_markup=super_admin_kb.cancel_operation())

@router.message(AnnouncementStates.waiting_for_text)
async def announcement_get_text(message: Message, state: FSMContext):
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    text = message.text or ""
    if not text.strip():
        await message.answer("Текст не может быть пустым. Введите текст объявления:")
        return
    await state.update_data(announce_text=text)
    data = await state.get_data()
    photo_id = data.get("announce_photo_id")
    preview = f"📢 Предпросмотр объявления:\n\n{text}"
    if photo_id:
        await message.answer_photo(photo=photo_id, caption=preview, reply_markup=super_admin_kb.confirm_broadcast(), parse_mode="Markdown")
    else:
        await message.answer(preview, reply_markup=super_admin_kb.confirm_broadcast(), parse_mode="Markdown")
    await state.set_state(AnnouncementStates.confirming)

@router.callback_query(F.data == "admin_announce_confirm")
async def announcement_confirm(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    data = await state.get_data()
    text = data.get("announce_text", "")
    photo_id = data.get("announce_photo_id")

    # Broadcast to all agents
    agents = await db.get_users_by_role(USER_ROLES["AGENT"])
    sent = 0
    errors = 0
    for idx, agent in enumerate(agents, 1):
        try:
            if photo_id:
                await callback.bot.send_photo(chat_id=agent['tg_id'], photo=photo_id, caption=text, parse_mode="Markdown")
            else:
                await callback.bot.send_message(chat_id=agent['tg_id'], text=text, parse_mode="Markdown")
            sent += 1
        except Exception:
            errors += 1
        # Basic throttling to avoid flood limits
        if idx % 20 == 0:
            await asyncio.sleep(1.0)
    await state.clear()
    await safe_edit_message(
        callback,
        "✅ Объявление успешно отправлено всем агентам.",
        reply_markup=super_admin_kb.back_to_main(),
        remove_media=True
    )
    await callback.answer()

@router.callback_query(F.data == "admin_update_info")
async def start_update_info(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    await state.set_state(InfoStates.waiting_for_photo)
    await safe_edit_message(
        callback,
        "📝 Обновление информации\n\nОтправьте фото для раздела или введите 1, чтобы пропустить.",
        reply_markup=super_admin_kb.cancel_operation(),
        remove_media=True
    )
    await callback.answer()

@router.message(InfoStates.waiting_for_photo)
async def info_get_photo(message: Message, state: FSMContext):
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.text and message.text.strip() == "1":
        photo_id = None
    else:
        await message.answer("Отправьте фото или введите 1 для пропуска.")
        return
    await state.update_data(info_photo_id=photo_id)
    await state.set_state(InfoStates.waiting_for_text)
    await message.answer("Теперь отправьте текст информации:", reply_markup=super_admin_kb.cancel_operation())

@router.message(InfoStates.waiting_for_text)
async def info_get_text(message: Message, state: FSMContext):
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    text = message.text or ""
    if not text.strip():
        await message.answer("Текст не может быть пустым. Введите текст:")
        return
    await state.update_data(info_text=text)
    data = await state.get_data()
    photo_id = data.get("info_photo_id")
    preview = f"📝 Предпросмотр информации:\n\n{text}"
    if photo_id:
        await message.answer_photo(photo=photo_id, caption=preview, reply_markup=super_admin_kb.confirm_update_info(), parse_mode="Markdown")
    else:
        await message.answer(preview, reply_markup=super_admin_kb.confirm_update_info(), parse_mode="Markdown")
    await state.set_state(InfoStates.confirming)

@router.callback_query(F.data == "admin_info_confirm")
async def info_confirm(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    data = await state.get_data()
    text = data.get("info_text", "")
    photo_id = data.get("info_photo_id")
    ok = await db.save_info(text=text, photo_id=photo_id)
    await state.clear()
    if ok:
        await safe_edit_message(
            callback,
            "✅ Информация сохранена и будет отображаться у агентов в разделе ℹ️ Информация.",
            reply_markup=super_admin_kb.back_to_main(),
            remove_media=True
        )
    else:
        await safe_edit_message(
            callback,
            "❌ Не удалось сохранить информацию. Попробуйте ещё раз.",
            reply_markup=super_admin_kb.back_to_main(),
            remove_media=True
        )
    await callback.answer()

# Statistics handler
@router.callback_query(F.data == "admin_statistics")
async def show_statistics(callback: CallbackQuery):
    """Show bot statistics"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    stats = await db.get_statistics()
    
    text = (
        "📊 **Статистика бота**\n\n"
        f"👨‍💼 **Агенты:** {stats['agents']}\n"
        f"📦 **Модели:** {stats['models']}\n"
        f"🤝 **Партнёры:** {stats['partners']}\n"
        f"📋 **Всего заявок:** {stats['total_applications']}\n"
        f"⏳ **Ожидают рассмотрения:** {stats['pending_applications']}"
    )

    
    await callback.message.edit_text(
        text,
        reply_markup=super_admin_kb.back_to_main(),
        parse_mode="Markdown"
    )
    await callback.answer()

# Add agent handler
@router.callback_query(F.data == "admin_add_agent")
async def add_agent_start(callback: CallbackQuery, state: FSMContext):
    """Start adding new agent"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.set_state(AdminStates.waiting_for_agent_id)
    
    await callback.message.edit_text(
        "➕ **Добавить нового агента**\n\n"
        "Отправьте Telegram ID пользователя, которому нужно выдать роль агента:",
        reply_markup=super_admin_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_agent_id)
async def add_agent_finish(message: Message, state: FSMContext):
    """Finish adding new agent"""
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    try:
        user_id = int(message.text)
        success = await db.add_user(user_id, USER_ROLES["AGENT"])
        
        if success:
            await message.answer(
                f"✅ **Агент добавлен**\n\n"
                f"Пользователь `{user_id}` назначен агентом.",
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
            # Notify the target user about their new role
            try:
                await message.bot.send_message(
                    chat_id=user_id,
                    text=(
                        "🏅 Ваша роль была обновлена!\n\n"
                        f"Ваша новая роль: {ROLE_NAMES_RU.get(USER_ROLES['AGENT'], USER_ROLES['AGENT'])}\n\n"
                        f"Воспользуйтесь /agent для показа меню"
                    )
                )
            except Exception as e:
                logger.warning(f"Failed to notify user {user_id} about role change: {e}")
        else:
            await message.answer(
                "❌ **Ошибка**\n\n"
                "Не удалось добавить агента. Попробуйте снова.",
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
    except ValueError:
        await message.answer(
            "❌ **Некорректный ввод**\n\n"
            "Пожалуйста, отправьте корректный Telegram ID (только цифры).",
            reply_markup=super_admin_kb.cancel_operation(),
            parse_mode="Markdown"
        )
        return
    
    await state.clear()

# Add partner handlers
@router.callback_query(F.data == "admin_add_partner")
async def add_partner_start(callback: CallbackQuery, state: FSMContext):
    """Start adding new partner"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.set_state(AdminStates.waiting_for_partner_id)
    
    await callback.message.edit_text(
        "🆕 **Добавить нового партнёра**\n\n"
        "Отправьте Telegram ID пользователя, которому нужно выдать роль партнёра:",
        reply_markup=super_admin_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_partner_id)
async def add_partner_get_name(message: Message, state: FSMContext):
    """Get partner ID and then ask for partner type"""
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    try:
        user_id = int(message.text)
        await state.update_data(partner_id=user_id)
        await state.set_state(AdminStates.waiting_for_partner_type)
        
        await message.answer(
            "📍 Выберите тип партнёра:\n\n",
            reply_markup=super_admin_kb.partner_type_selection(),
            parse_mode="Markdown"
        )
    except ValueError:
        await message.answer(
            "❌ **Invalid Input**\n\n"
            "Please send a valid Telegram ID (numbers only).",
            reply_markup=super_admin_kb.cancel_operation(),
            parse_mode="Markdown"
        )

@router.callback_query(F.data.startswith("admin_partner_type_"))
async def admin_select_partner_type(callback: CallbackQuery, state: FSMContext):
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    partner_type = callback.data.split("_")[-1]
    await state.update_data(partner_type=partner_type)
    await state.set_state(AdminStates.waiting_for_partner_name)
    await safe_edit_message(
        callback,
        "✏️ **Имя партнёра**\n\nТеперь отправьте имя для этого партнёра:",
        reply_markup=super_admin_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_partner_name)
async def add_partner_get_description(message: Message, state: FSMContext):
    """Get partner description"""
    if not is_super_admin(message):
        await message.answer("❌ Access denied.")
        return
    
    await state.update_data(partner_name=message.text)
    await state.set_state(AdminStates.waiting_for_partner_description)
    
    await message.answer(
        "📝 **Описание партнёра**\n\n"
        "Отправьте описание для этого партнёра (или отправьте 'skip' чтобы пропустить):",
        reply_markup=super_admin_kb.cancel_operation(),
        parse_mode="Markdown"
    )

@router.message(AdminStates.waiting_for_partner_description)
async def add_partner_finish(message: Message, state: FSMContext):
    """Finish adding new partner"""
    if not is_super_admin(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    data = await state.get_data()
    partner_id = data['partner_id']
    partner_name = data['partner_name']
    partner_description = message.text if message.text.lower() != 'skip' else ''
    partner_type = data.get('partner_type', 'Online')
    
    success = await db.add_partner(partner_id, partner_name, partner_description, partner_type)
    
    if success:
        type_ru = TYPE_LABELS_RU.get(partner_type, partner_type)
        await message.answer(
            f"✅ **Партнёр добавлен**\n\n"
            f"**Название:** {type_ru} | {partner_name}\n"
            f"**Telegram ID:** `{partner_id}`\n"
            f"**Описание:** {partner_description or 'Без описания'}\n\n"
            f"Партнёр успешно создан!",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
        # Notify the partner about their new role
        try:
            await message.bot.send_message(
                chat_id=partner_id,
                text=(
                    "🏅 Ваша роль была обновлена!\n\n"
                    f"Ваша новая роль: {ROLE_NAMES_RU.get(USER_ROLES['PARTNER'], USER_ROLES['PARTNER'])}\n\n"
                    f"Воспользуйтесь /partner для показа меню"
                )
            )
        except Exception as e:
            logger.warning(f"Failed to notify user {partner_id} about role change: {e}")
    else:
        await message.answer(
            "❌ **Ошибка**\n\n"
            "Не удалось добавить партнёра. Попробуйте снова.",
            reply_markup=super_admin_kb.back_to_main(),
            parse_mode="Markdown"
        )
    
    await state.clear()

# New features handlers
@router.callback_query(F.data == "admin_agents_stats")
async def show_agents_list(callback: CallbackQuery):
    """Show agents list with delete functionality"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    try:
        # Get all agents
        agents = await db.get_users_by_role(USER_ROLES["AGENT"])
        
        if not agents:
            text = "👨‍💼 **Агенты**\n\n❌ Не найдено агентов."
            await safe_edit_message(
                callback,
                text,
                reply_markup=super_admin_kb.back_to_main(),
                remove_media=True  # Remove photos when going back to agents list
            )
        else:
            # Enhance agents with username info
            enhanced_agents = []
            for agent in agents:
                try:
                    user_info = await callback.bot.get_chat(agent['tg_id'])
                    agent['username'] = user_info.username or 'no_username'
                    agent['full_name'] = user_info.full_name or 'Unknown'
                except:
                    agent['username'] = 'no_username'
                    agent['full_name'] = 'Unknown'
                enhanced_agents.append(agent)
            
            text = f"👨‍💼 **Агенты** ({len(enhanced_agents)})\n\nНажмите на агента для просмотра статистики:"
            
            await safe_edit_message(
                callback,
                text,
                reply_markup=super_admin_kb.agents_list(enhanced_agents),
                remove_media=True  # Remove photos when going back to agents list
            )
            
    except Exception as e:
        logger.error(f"Error in show_agents_list: {e}")
        await callback.answer("❌ Ошибка получения списка агентов", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_agent_stats_"))
async def show_agent_statistics(callback: CallbackQuery):
    """Show detailed statistics for a specific agent"""
    if not is_super_admin(callback):
        await callback.answer("❌ Access denied.")
        return
    
    agent_id = int(callback.data.split("_")[3])
    
    try:
        # Get agent info and statistics
        agents_stats = await db.get_agent_statistics()
        agent_stats = next((a for a in agents_stats if a['tg_id'] == agent_id), None)
        
        if not agent_stats:
            await callback.answer("❌ Агент не найден", show_alert=True)
            return
        
        # Get user info from Telegram
        try:
            user_info = await callback.bot.get_chat(agent_id)
            name = user_info.full_name or "Unknown"
            username = f"@{user_info.username}" if user_info.username else "No username"
        except:
            name = "Unknown"
            username = "No username"
        
        # Display ID + username format
        text = (
            f"👨‍💼 **Агент: {agent_id} ({username})**\n\n"
            f"**Имя:** {name}\n"
            f"**Username:** {username}\n"
            f"**Telegram ID:** `{agent_id}`\n\n"
            f"📊 **Статистика:**\n"
            f"• Всего моделей: {agent_stats['total_models']}\n"
            f"• Моделей за неделю: {agent_stats['models_last_week']}\n"
            f"• Моделей за месяц: {agent_stats['models_last_month']}"
        )
        
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in agent stats: {e}")
        await callback.answer("✅ Статистика получена, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in show_agent_statistics: {e}")
        await callback.answer("❌ Ошибка получения статистики", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data == "admin_models_overview")
async def show_models_overview(callback: CallbackQuery):
    """Show models list without photos/details initially"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    try:
        models = await db.get_all_models_with_details()
        
        if not models:
            text = "📏 **Модели**\n\n❌ Модели не найдены."
        else:
            text = (
                f"📊 **Статистика моделей**\n\n"
                f"Всего моделей: {len(models)}\n\n"
                f"Нажмите на модель, чтобы увидеть подробности:"
            )
        
        await safe_edit_message(
            callback,
            text,
            reply_markup=super_admin_kb.models_list(models) if models else super_admin_kb.back_to_main(),
            remove_media=True  # Remove photos when going back to models list
        )
            
    except Exception as e:
        logger.error(f"Error in show_models_overview: {e}")
        await callback.answer("❌ Ошибка получения моделей", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_model_details_"))
async def show_model_details(callback: CallbackQuery):
    """Show detailed information for a specific model"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    
    try:
        model = await db.get_model(model_id)
        if not model:
            await callback.answer("❌ Модель не найдена", show_alert=True)
            return
        
        # Use sub_partner_name from the model
        partner_name = model.get('sub_partner_name', '') or 'Неизвестен'
        
        # Display ID + username format for partner and agent
        try:
            partner_info = await callback.bot.get_chat(model['partner_id'])
            partner_username = f"@{partner_info.username}" if partner_info.username else "no_username"
            partner_display = f"{model['partner_id']} ({partner_username})"
        except:
            partner_display = f"{model['partner_id']} (no_username)"
        
        try:
            agent_info = await callback.bot.get_chat(model['agent_id'])
            agent_username = f"@{agent_info.username}" if agent_info.username else "no_username"
            agent_display = f"{model['agent_id']} ({agent_username})"
        except:
            agent_display = f"{model['agent_id']} (no_username)"
        
        text = (
            f"📋 **Модель: {model['name']}**\n\n"
            f"**Партнёр:** {partner_name}\n"
            f"**Имя:** {model['name']}\n"
            f"**Возраст:** {model['age']}\n"
            f"**Telegram:** @{model['telegram']}\n"
            f"**Партнёр:** {partner_name} ({partner_display})\n"
            f"**Агент:** {agent_display}\n"
            f"**Статус:** {model['status']}\n"
            f"**Смен отработано:** {model['shifts']}"
        )
        
        # Show photo with details
        if model.get('photo'):
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=model['photo'],
                caption=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        else:
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=text,
                    reply_markup=super_admin_kb.back_to_main(),
                    parse_mode="Markdown"
                )
            else:
                await callback.message.edit_text(
                    text=text,
                    reply_markup=super_admin_kb.back_to_main(),
                    parse_mode="Markdown"
                )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in model details: {e}")
        await callback.answer("✅ Детали модели получены, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in show_model_details: {e}")
        await callback.answer("❌ Ошибка получения деталей модели", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_delete_agent_"))
async def delete_agent_confirm(callback: CallbackQuery):
    """Confirm agent deletion"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    agent_id = int(callback.data.split("_")[3])
    
    try:
        # Get agent info for confirmation
        try:
            user_info = await callback.bot.get_chat(agent_id)
            name = user_info.full_name or "Unknown"
            username = f"@{user_info.username}" if user_info.username else "no_username"
        except:
            name = "Unknown"
            username = "no_username"
        
        text = (
            f"⚠️ **Подтвердить удаление агента**\n\n"
            f"**Агент:** {name}\n"
            f"**Username:** {username}\n"
            f"**ID:** {agent_id}\n\n"
            f"Вы уверены, что хотите удалить этого агента?\n"
            f"Это действие нельзя отменить."
        )
        
        # Create confirmation keyboard
        builder = InlineKeyboardBuilder()
        builder.button(text="✅ Да, удалить", callback_data=f"admin_confirm_delete_agent_{agent_id}")
        builder.button(text="❌ Отмена", callback_data="admin_agents_stats")
        builder.adjust(1, 1)
        
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in delete agent confirm: {e}")
        await callback.answer("✅ Подтверждение получено, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in delete_agent_confirm: {e}")
        await callback.answer("❌ Ошибка подтверждения удаления", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_confirm_delete_agent_"))
async def delete_agent_execute(callback: CallbackQuery):
    """Execute agent deletion"""
    if not is_super_admin(callback):
        await callback.answer("❌ Access denied.")
        return
    
    agent_id = int(callback.data.split("_")[4])
    
    try:
        # Delete the agent
        success = await db.delete_user(agent_id)
        
        if success:
            text = (
                f"✅ **Агент удалён**\n\n"
                f"Агент {agent_id} был успешно удалён из системы."
            )
            logger.info(f"Agent {agent_id} deleted by admin")
        else:
            text = (
                f"❌ **Ошибка удаления**\n\n"
                f"Не удалось удалить агента {agent_id}. Попробуйте снова."
            )
        
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in delete agent execute: {e}")
        await callback.answer("✅ Агент удален, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in delete_agent_execute: {e}")
        await callback.answer("❌ Ошибка удаления агента", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data == "admin_partners_stats")
async def show_partners_list(callback: CallbackQuery):
    """Show partners list with delete functionality"""
    # New: Super Admin "Партнёры" with delete and stats
    if not is_super_admin(callback):
        await callback.answer("❌ Access denied.")
        return
    
    try:
        # Get all partners
        partners = await db.get_partners()
        
        if not partners:
            text = "🤝 **Партнёры**\n\n❌ Партнёры не найдены."
            
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=text,
                    reply_markup=super_admin_kb.back_to_main(),
                    parse_mode="Markdown"
                )
            else:
                await callback.message.edit_text(
                    text=text,
                    reply_markup=super_admin_kb.back_to_main(),
                    parse_mode="Markdown"
                )
        else:
            # Enhance partners with username info
            enhanced_partners = []
            for partner in partners:
                try:
                    user_info = await callback.bot.get_chat(partner['tg_id'])
                    partner['username'] = user_info.username or 'no_username'
                    partner['full_name'] = user_info.full_name or 'Unknown'
                except:
                    partner['username'] = 'no_username'
                    partner['full_name'] = 'Unknown'
                enhanced_partners.append(partner)
            
            text = f"🤝 **Партнёры** ({len(enhanced_partners)})\n\nНажмите на партнёра для просмотра статистики:"
            
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=text,
                    reply_markup=super_admin_kb.partners_list(enhanced_partners),
                    parse_mode="Markdown"
                )
            else:
                await callback.message.edit_text(
                    text=text,
                    reply_markup=super_admin_kb.partners_list(enhanced_partners),
                    parse_mode="Markdown"
                )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in partners list: {e}")
        await callback.answer("✅ Партнёры получены, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in show_partners_list: {e}")
        await callback.answer("❌ Ошибка получения списка партнёров", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data.startswith("admin_partner_stats_"))
async def show_partner_statistics(callback: CallbackQuery):
    """Show detailed statistics for a specific partner"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = int(callback.data.split("_")[3])
    
    try:
        # Get partner info and statistics
        partners_stats = await db.get_partner_statistics()
        partner_stats = next((p for p in partners_stats if p['tg_id'] == partner_id), None)
        
        if not partner_stats:
            await callback.answer("❌ Партнёр не найден", show_alert=True)
            return
        
        # Get user info from Telegram
        try:
            user_info = await callback.bot.get_chat(partner_id)
            name = user_info.full_name or "Unknown"
            username = f"@{user_info.username}" if user_info.username else "No username"
        except:
            name = "Unknown"
            username = "No username"
        
        # Get partner type for label
        p = await db.get_partner(partner_id)
        type_ru = TYPE_LABELS_RU.get(p.get('partner_type','Online') if p else 'Online', (p.get('partner_type') if p else 'Online'))
        # Display ID + username format
        text = (
            f"🤝 **Партнёр: {partner_id} ({username})**\n\n"
            f"**Telegram имя:** {name}\n"
            f"**Username:** {username}\n"
            f"**Telegram ID:** `{partner_id}`\n"
            f"**Название:** {type_ru} | {partner_stats['name']}\n"
            f"**Описание:** {partner_stats['description'] or 'Нет описания'}\n\n"
            f"📊 **Статистика:**\n"
            f"• Всего моделей: {partner_stats['total_models']}\n"
            f"• Моделей за неделю: {partner_stats['models_last_week']}\n"
            f"• Моделей за месяц: {partner_stats['models_last_month']}"
        )
        
        if callback.message.photo:
            await callback.message.edit_caption(
                caption=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
        else:
            await callback.message.edit_text(
                text=text,
                reply_markup=super_admin_kb.back_to_main(),
                parse_mode="Markdown"
            )
            
    except TelegramBadRequest as e:
        logger.warning(f"Failed to edit message in partner stats: {e}")
        await callback.answer("✅ Статистика получена, но UI не обновился", show_alert=True)
    except Exception as e:
        logger.error(f"Error in show_partner_statistics: {e}")
        await callback.answer("❌ Ошибка получения статистики", show_alert=True)
    
    await callback.answer()

# Cancel operation handler
@router.callback_query(F.data == "admin_cancel")
async def cancel_operation(callback: CallbackQuery, state: FSMContext):
    """Cancel current operation"""
    if not is_super_admin(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.clear()
    
    await callback.message.edit_text(
        "❌ **Операция отменена**\n\n"
        "Возврат в главное меню.",
        reply_markup=super_admin_kb.main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()
