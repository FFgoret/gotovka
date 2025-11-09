"""
Partner handlers module.
Contains all handlers for partner functionality.
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
import logging

from database.db import db
from keyboards import partner_kb
from bot.config import USER_ROLES, MODEL_STATUSES, PARTNER_HIDDEN_STATUSES, TYPE_LABELS_RU

logger = logging.getLogger(__name__)

# Create router for partners
router = Router()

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
                await callback.answer("✅ Действие выполнено", show_alert=True)
            except:
                pass

# FSM States for partner operations
class PartnerStates(StatesGroup):
    waiting_for_drop_reason = State()
    setting_custom_shifts = State()
    waiting_for_telegram_search = State()  # New: Partner search functionality

# Filter to restrict access to partners only
async def is_partner(message_or_callback):
    """Check if user is a partner"""
    user_id = message_or_callback.from_user.id
    user = await db.get_user(user_id)
    return user and user['role'] == USER_ROLES["PARTNER"]

@router.message(Command("partner"))
async def partner_start(message: Message):
    """
    Handle /partner command - show partner main menu.
    
    Args:
        message: Telegram message object
    """
    if not await is_partner(message):
        await message.answer("❌ Доступ запрещён. У вас нет прав партнёра.")
        return
    
    # TRANSLATED: Partner panel welcome
    await message.answer(
        "🤝 **Панель Партнёра**\n\n"
        "Добро пожаловать на вашу панель управления. Выберите опцию:",
        reply_markup=partner_kb.main_menu(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "partner_back_main")
async def back_to_main_menu(callback: CallbackQuery):
    """Handle back to main menu button"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # TRANSLATED: Partner main text
    main_text = (
        "🤝 **Панель Партнёра**\n\n"
        "Добро пожаловать на вашу панель управления. Выберите опцию:"
    )
    
    # Use safe editing with media removal for back to main
    await safe_edit_message(
        callback,
        main_text,
        reply_markup=partner_kb.main_menu(),
        remove_media=True  # Remove photos/videos when going back to main
    )
    
    await callback.answer()

# New Applications (Approved by admin)
@router.callback_query(F.data == "partner_new_apps")
async def show_new_applications(callback: CallbackQuery):
    """Show new applications that have been approved by admin"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    
    # Get models with status "Одобренна администратором" for this partner
    models = await db.get_models_with_approved_applications(partner_id)
    
    if not models:
        await callback.message.edit_text(
            "🆕 **Новые заявки**\n\n"
            "❌ Нет новых заявок.\n\n"
            "Новые модели появятся здесь после одобрения администратором.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        f"🆕 **Новые заявки**\n\n"
        f"**Всего:** {len(models)}\n\n"
        "Выберите модель для управления:",
        reply_markup=partner_kb.models_by_status(models, MODEL_STATUSES[6]),  # "Одобренна администратором"
        parse_mode="Markdown"
    )
    await callback.answer()

# Under Review
@router.callback_query(F.data == "partner_under_review")
async def show_under_review(callback: CallbackQuery):
    """Show models under review"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    models = await db.get_models_by_status(MODEL_STATUSES[0], partner_id)  # "На рассмотрении"
    
    if not models:
        await callback.message.edit_text(
            "👀 **На рассмотрении**\n\n"
            "❌ Нет моделей на рассмотрении.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        f"👀 **На рассмотрении**\n\n"
        f"**Всего:** {len(models)}\n\n"
        "Выберите модель для управления:",
        reply_markup=partner_kb.models_by_status(models, MODEL_STATUSES[0]),  # "На рассмотрении"
        parse_mode="Markdown"
    )
    await callback.answer()

# Interview Scheduled
@router.callback_query(F.data == "partner_interview_scheduled")
async def show_interview_scheduled(callback: CallbackQuery):
    """Show models with scheduled interviews"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    models = await db.get_models_by_status(MODEL_STATUSES[1], partner_id)  # "Назначено собеседование"
    
    if not models:
        await callback.message.edit_text(
            "📅 **Назначено собеседование**\n\n"
            "❌ Нет моделей с назначенным собеседованием.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        f"📅 **Назначено собеседование**\n\n"
        f"**Всего:** {len(models)}\n\n"
        "Выберите модель для управления:",
        reply_markup=partner_kb.models_by_status(models, MODEL_STATUSES[1]),  # "Назначено собеседование"
        parse_mode="Markdown"
    )
    await callback.answer()

# Interview Passed
@router.callback_query(F.data == "partner_interview_passed")
async def show_interview_passed(callback: CallbackQuery):
    """Show models that passed interviews"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    models = await db.get_models_by_status(MODEL_STATUSES[2], partner_id)  # "Собеседование пройдено"
    
    if not models:
        await callback.message.edit_text(
            "✅ **Собеседование пройдено**\n\n"
            "❌ Нет моделей, прошедших собеседование.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        f"✅ **Собеседование пройдено**\n\n"
        f"**Всего:** {len(models)}\n\n"
        "Выберите модель для управления:",
        reply_markup=partner_kb.models_by_status(models, MODEL_STATUSES[2]),  # "Собеседование пройдено"
        parse_mode="Markdown"
    )
    await callback.answer()

# Manage Models (Working)
@router.callback_query(F.data == "partner_manage_models")
async def show_working_models(callback: CallbackQuery):
    """Show working models for management"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    models = await db.get_models_by_status(MODEL_STATUSES[3], partner_id)  # "Работает"
    
    if not models:
        await callback.message.edit_text(
            "👨‍💼 **Управление моделями**\n\n"
            "❌ Нет работающих моделей для управления.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        f"👨‍💼 **Управление моделями**\n\n"
        f"**Всего работающих:** {len(models)}\n\n"
        "Выберите модель для управления:",
        reply_markup=partner_kb.working_models_menu(models),
        parse_mode="Markdown"
    )
    await callback.answer()

# Model Details and Actions
@router.callback_query(F.data.startswith("partner_model_"))
async def show_model_details(callback: CallbackQuery):
    """Show model details with available actions"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[2])
    model = await db.get_model(model_id)
    
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    # Check if this model belongs to this partner
    if model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # Create status emoji - UPDATED: Using config constants
    status_emojis = {
        MODEL_STATUSES[0]: "👀",  # "На рассмотрении"
        MODEL_STATUSES[1]: "📅",  # "Назначено собеседование" 
        MODEL_STATUSES[2]: "✅",  # "Собеседование пройдено"
        MODEL_STATUSES[3]: "💼",  # "Работает"
        MODEL_STATUSES[4]: "❌",  # "Отчислена"
        MODEL_STATUSES[5]: "⛔",   # "⛔ Отклонена администратором"
        MODEL_STATUSES[6]: "🆕"   # "Одобренна администратором"
    }
    status_emoji = status_emojis.get(model['status'], "❓")
    partner_name = model.get('sub_partner_name', '') or 'Неизвестен'
        
    type_ru = TYPE_LABELS_RU.get(model.get('model_type','Online'), model.get('model_type','Online'))
    text = (
        f"📋 **Информация о модели**\n\n"
        f"**Партнёр:** {partner_name}\n"
        f"**Имя:** {model['name']}\n"
        f"**Возраст:** {model['age']}\n"
        f"**Тип:** {type_ru}\n"
        f"**Telegram:** @{model['telegram']}\n"
        f"**Статус:** {status_emoji} {model['status']}\n"
        f"**Отработанные смены:** {model['shifts']}\n"
    )

    if model['status'] == MODEL_STATUSES[4] and model['drop_reason']:  # "Отчислена"
        text += f"**Drop Reason:** {model['drop_reason']}\n"
    
    # Show the model photo if available
    if model['photo']:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=model['photo'],
            caption=text,
            reply_markup=partner_kb.model_actions(model_id, model['status']),
            parse_mode="Markdown"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=partner_kb.model_actions(model_id, model['status']),
            parse_mode="Markdown"
        )
    
    await callback.answer()

# Model for manage (working models)
@router.callback_query(F.data.startswith("partner_manage_model_"))
async def show_working_model_details(callback: CallbackQuery):
    """Show working model details with management options"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    model = await db.get_model(model_id)
    
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    # Check if this model belongs to this partner
    if model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    type_ru = TYPE_LABELS_RU.get(model.get('model_type','Online'), model.get('model_type','Online'))
    text = (
        f"💼 **Детали работающей модели**\n\n"
        f"**Имя:** {model['name']}\n"
        f"**Возраст:** {model['age']}\n"
        f"**Тип:** {type_ru}\n"
        f"**Telegram:** @{model['telegram']}\n"
        f"**Статус:** {MODEL_STATUSES[3]}\n"  # "Работает"
        f"**Всего смен:** {model['shifts']}\n"
    )
    
    # Show the model photo if available  
    if model['photo']:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=model['photo'],
            caption=text,
            reply_markup=partner_kb.model_actions(model_id, MODEL_STATUSES[3]),  # "Работает"
            parse_mode="Markdown"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=partner_kb.model_actions(model_id, MODEL_STATUSES[3]),  # "Работает"
            parse_mode="Markdown"
        )
    
    await callback.answer()

# Status Change Handlers
@router.callback_query(F.data.startswith("partner_change_status_"))
async def initiate_status_change(callback: CallbackQuery):
    """Initiate status change for a model with validation (using status index)"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    parts = callback.data.split("_")
    model_id = int(parts[3])
    new_status_index = int(parts[4])  # Now using index instead of full status name
    
    # Validate that new status index is valid
    if new_status_index < 0 or new_status_index >= len(MODEL_STATUSES):
        await callback.answer("❌ Неверный статус.", show_alert=True)
        logger.warning(f"Invalid status index: {new_status_index}")
        return
    
    new_status = MODEL_STATUSES[new_status_index]
    
    model = await db.get_model(model_id)
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    # Check if this model belongs to this partner
    if model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # Create status emoji mapping
    status_emojis = {
        MODEL_STATUSES[0]: "👀",  # "На рассмотрении"
        MODEL_STATUSES[1]: "📅",  # "Назначено собеседование"
        MODEL_STATUSES[2]: "✅",  # "Собеседование пройдено"
        MODEL_STATUSES[3]: "💼",  # "Работает"
        MODEL_STATUSES[4]: "❌",  # "Отчислена"
        MODEL_STATUSES[5]: "⛔",  # "⛔ Отклонена администратором"
        MODEL_STATUSES[6]: "🆕"   # "Одобренна администратором"
    }
    
    current_emoji = status_emojis.get(model['status'], "❓")
    new_emoji = status_emojis.get(new_status, "❓")
    
    confirmation_text = (
        f"⚠️ **Подтвердите смену статуса**\n\n"
        f"**Модель:** {model['name']}\n"
        f"**Текущий статус:** {current_emoji} {model['status']}\n"
        f"**Новый статус:** {new_emoji} {new_status}\n\n"
        "Вы уверены, что хотите изменить статус?"
    )
    
    await safe_edit_message(
        callback,
        confirmation_text,
        reply_markup=partner_kb.confirm_status_change(model_id, new_status_index)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("partner_confirm_status_"))
async def confirm_status_change(callback: CallbackQuery):
    """Confirm and execute status change with validation (using status index)"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    parts = callback.data.split("_")
    model_id = int(parts[3])
    new_status_index = int(parts[4])  # Now using index instead of full status name
    
    # Validate that new status index is valid
    if new_status_index < 0 or new_status_index >= len(MODEL_STATUSES):
        await callback.answer("❌ Неверный статус.", show_alert=True)
        logger.warning(f"Invalid status index: {new_status_index}")
        return
    
    new_status = MODEL_STATUSES[new_status_index]
    
    # Get model to verify ownership
    model = await db.get_model(model_id)
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    if model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # Update status in database
    success = await db.update_model_status(model_id, new_status)
    
    if success:
        # Get updated model data to show new buttons
        updated_model = await db.get_model(model_id)
        
        # Create status emoji mapping
        status_emojis = {
            MODEL_STATUSES[0]: "👀",
            MODEL_STATUSES[1]: "📅",
            MODEL_STATUSES[2]: "✅",
            MODEL_STATUSES[3]: "💼",
            MODEL_STATUSES[4]: "❌",
            MODEL_STATUSES[5]: "⛔",
            MODEL_STATUSES[6]: "🆕"
        }
        new_emoji = status_emojis.get(new_status, "❓")
        
        # Show updated model details with new buttons
        success_text = (
            f"✅ Статус модели успешно изменён на: {new_status}\n\n"
            f"Модель: {model['name']}\n"
            f"Возраст: {model['age']}\n"
            f"Telegram: @{model['telegram']}"
        )
        
        # Show the updated model with new action buttons based on new status
        await safe_edit_message(
            callback,
            success_text,
            reply_markup=partner_kb.model_actions(model_id, new_status)
        )
        
        # Notify the agent about the decision
        try:
            await callback.bot.send_message(
                chat_id=model['agent_id'],
                text=(
                    "📢 Обновление по вашей модели\n\n"
                    f"Модель: {model['name']} @{model['telegram']}\n"
                    f"Новый статус: {new_status}"
                )
            )
        except Exception:
            pass
        
        logger.info(f"Model {model_id} status changed to '{new_status}' by partner {callback.from_user.id}")
    else:
        error_text = (
            "❌ **Ошибка обновления**\n\n"
            "Не удалось обновить статус модели. Попробуйте снова."
        )
        await safe_edit_message(
            callback,
            error_text,
            reply_markup=partner_kb.back_to_main()
        )
    
    await callback.answer()

# Dropout with reason
@router.callback_query(F.data.startswith("partner_confirm_dropout_"))
async def start_dropout_process(callback: CallbackQuery, state: FSMContext):
    """Start the dropout process - ask for reason"""
    # Fix: handled TelegramBadRequest for photo messages
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    await state.update_data(model_id=model_id)
    await state.set_state(PartnerStates.waiting_for_drop_reason)
    
    dropout_text = (
        "📝 **Причина отчисления**\n\n"
        "Пожалуйста, укажите причину, по которой эта модель отчисляется:"
    )
    
    await safe_edit_message(
        callback,
        dropout_text,
        reply_markup=partner_kb.cancel_operation()
    )
    await callback.answer()

@router.message(PartnerStates.waiting_for_drop_reason)
async def receive_drop_reason(message: Message, state: FSMContext):
    """Receive and process drop reason"""
    if not await is_partner(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    data = await state.get_data()
    model_id = data['model_id']
    drop_reason = message.text
    
    success = await db.update_model_status(model_id, MODEL_STATUSES[4], drop_reason)  # "Отчислена"
    
    if success:
        await message.answer(
            "❌ Модель отклонена.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
        # Notify the agent
        try:
            model = await db.get_model(model_id)
            await message.bot.send_message(
                chat_id=model['agent_id'],
                text=(
                    "📢 Обновление по вашей модели\n\n"
                    f"Модель: {model['name']} @{model['telegram']}\n"
                    f"Статус: Отчислена\n"
                    f"Причина: {drop_reason}"
                )
            )
        except Exception:
            pass
        logger.info(f"Model {model_id} dropped out with reason: {drop_reason}")
    else:
        await message.answer(
            "❌ **Update Failed**\n\n"
            "Failed to update model status. Please try again.",
            reply_markup=partner_kb.back_to_main(),
            parse_mode="Markdown"
        )
    
    await state.clear()

# Shifts Management
@router.callback_query(F.data.startswith("partner_edit_shifts_"))
async def show_edit_shifts_menu(callback: CallbackQuery):
    """Show shift editing options"""
    # Fix: handled TelegramBadRequest for photo messages
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    model = await db.get_model(model_id)
    
    if not model or model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    shifts_text = (
        f"📊 **Редактирование смен**\n\n"
        f"**Модель:** {model['name']}\n"
        f"**Текущие смены:** {model['shifts']}\n\n"
        "Выберите, как изменить количество смен:"
    )
    
    await safe_edit_message(
        callback,
        shifts_text,
        reply_markup=partner_kb.edit_shifts_actions(model_id)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("partner_add_shifts_"))
async def add_shifts(callback: CallbackQuery):
    """Add shifts to model"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    parts = callback.data.split("_")
    model_id = int(parts[3])
    add_amount = int(parts[4])
    
    model = await db.get_model(model_id)
    if not model or model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    new_shifts = model['shifts'] + add_amount
    success = await db.update_model_shifts(model_id, new_shifts)
    
    # Fix: handled TelegramBadRequest for photo messages
    if success:
        success_text = (
            f"✅ **Смены обновлены**\n\n"
            f"**Модель:** {model['name']}\n"
            f"**Предыдущее число смен:** {model['shifts']}\n"
            f"**Новое число смен:** {new_shifts}\n"
            f"**Добавлено:** +{add_amount}"
        )
        await safe_edit_message(
            callback,
            success_text,
            reply_markup=partner_kb.back_to_main()
        )
        logger.info(f"Added {add_amount} shifts to model {model_id}")
    else:
        error_text = (
            "❌ **Не удалось обновить**\n\n"
            "Не удалось обновить смены. Попробуйте снова."
        )
        await safe_edit_message(
            callback,
            error_text,
            reply_markup=partner_kb.back_to_main()
        )
    
    await callback.answer()

@router.callback_query(F.data.startswith("partner_set_shifts_"))
async def set_custom_shifts(callback: CallbackQuery, state: FSMContext):
    """Start setting custom shift count"""
    # Fix: handled TelegramBadRequest for photo messages
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    model = await db.get_model(model_id)
    
    if not model or model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.update_data(model_id=model_id)
    await state.set_state(PartnerStates.setting_custom_shifts)
    
    custom_shifts_text = (
        f"✏️ **Установить количество смен вручную**\n\n"
        f"**Модель:** {model['name']}\n"
        f"**Текущие смены:** {model['shifts']}\n\n"
        "Отправьте новое общее количество смен:"
    )
    
    await safe_edit_message(
        callback,
        custom_shifts_text,
        reply_markup=partner_kb.cancel_operation()
    )
    await callback.answer()

@router.message(PartnerStates.setting_custom_shifts)
async def receive_custom_shifts(message: Message, state: FSMContext):
    """Receive and set custom shift count"""
    if not await is_partner(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    try:
        new_shifts = int(message.text)
        if new_shifts < 0:
            await message.answer(
                "❌ **Некорректный ввод**\n\n"
                "Количество смен не может быть отрицательным. Введите корректное число:",
                reply_markup=partner_kb.cancel_operation(),
                parse_mode="Markdown"
            )
            return
        
        data = await state.get_data()
        model_id = data['model_id']
        
        model = await db.get_model(model_id)
        success = await db.update_model_shifts(model_id, new_shifts)
        
        if success:
            await message.answer(
                f"✅ **Смены обновлены**\n\n"
                f"**Модель:** {model['name']}\n"
                f"**Предыдущее число смен:** {model['shifts']}\n"
                f"**Новое число смен:** {new_shifts}",
                reply_markup=partner_kb.back_to_main(),
                parse_mode="Markdown"
            )
            logger.info(f"Set custom shifts {new_shifts} for model {model_id}")
        else:
            await message.answer(
                "❌ **Не удалось обновить**\n\n"
                "Не удалось обновить смены. Попробуйте снова.",
                reply_markup=partner_kb.back_to_main(),
                parse_mode="Markdown"
            )
    except ValueError:
        await message.answer(
            "❌ **Некорректный ввод**\n\n"
            "Пожалуйста, отправьте только числа для количества смен:",
            reply_markup=partner_kb.cancel_operation(),
            parse_mode="Markdown"
        )
        return
    
    await state.clear()

# Navigation handlers
@router.callback_query(F.data == "partner_back_to_status")
async def back_to_status_menu(callback: CallbackQuery):
    """Handle back to status-specific menu"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # Default back to main menu
    await back_to_main_menu(callback)

# Cancel operation handler
@router.callback_query(F.data == "partner_cancel")
async def cancel_operation(callback: CallbackQuery, state: FSMContext):
    """Cancel current operation"""
    # Fix: handled TelegramBadRequest for photo messages
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.clear()
    
    cancel_text = (
        "❌ **Операция отменена**\n\n"
        "Возврат в главное меню."
    )
    
    await safe_edit_message(
        callback,
        cancel_text,
        reply_markup=partner_kb.main_menu()
    )
    await callback.answer()

# New Partner Models functionality
@router.callback_query(F.data == "partner_all_models")
async def show_all_models(callback: CallbackQuery):
    """Show partner models list without photos/details initially - only approved models"""
    # UPDATED: Model list → select → details workflow - Filter out under review and rejected models
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_id = callback.from_user.id
    
    try:
        # Get only approved models for this partner (excludes under review and rejected)
        models = await db.get_approved_models_by_partner(partner_id)
        
        if not models:
            # TRANSLATED: Updated message to clarify what models are shown
            text = (
                "📏 **Модели**\n\n"
                "❌ У вас нет доступных моделей.\n\n"
                "Здесь отображаются только модели, прошедшие модерацию администратора."
            )
        else:
            # TRANSLATED: Updated message to clarify filtering
            text = (
                f"📏 **Модели**\n\n"
                f"**Доступно моделей:** {len(models)}\n\n"
                f"Нажмите на модель, чтобы увидеть подробности:"
            )
        
        await safe_edit_message(
            callback,
            text,
            reply_markup=partner_kb.partner_models_list(models) if models else partner_kb.back_to_main()
        )
            
    except Exception as e:
        logger.error(f"Error in show_all_models: {e}")
        await callback.answer("❌ Ошибка получения моделей", show_alert=True)
    
    await callback.answer()

@router.callback_query(F.data == "partner_search_telegram")
async def start_telegram_search(callback: CallbackQuery, state: FSMContext):
    """Start Telegram username search"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.set_state(PartnerStates.waiting_for_telegram_search)
    
    await safe_edit_message(
        callback,
        "🔍 **Поиск модели**\n\n"
        "Введите Telegram username модели (без @ или с @):",
        reply_markup=partner_kb.cancel_operation()
    )
    await callback.answer()

@router.message(PartnerStates.waiting_for_telegram_search)
async def process_telegram_search(message: Message, state: FSMContext):
    """Process Telegram username search"""
    if not await is_partner(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    partner_id = message.from_user.id
    search_term = message.text.strip()
    
    try:
        models = await db.search_models_by_telegram(partner_id, search_term)
        
        if not models:
            await message.answer(
                f"🔍 **Поиск завершен**\n\n"
                f"❌ Модели с Telegram '{search_term}' не найдены.\n\n"
                f"Попробуйте другой запрос.",
                reply_markup=partner_kb.all_models_menu(),
                parse_mode="Markdown"
            )
        elif len(models) == 1:
            # Single model found - show details with photo
            model = models[0]
            partner_name = model.get('sub_partner_name', '') or 'Неизвестен'
            text = (
                f"🔍 **Модель найдена**\n\n"
                f"**Партнёр:** {partner_name}\n"
                f"**Имя:** {model['name']}\n"
                f"**Возраст:** {model['age']}\n"
                f"**Telegram:** @{model['telegram']}\n"
                f"**Статус:** {model['status']}\n"
                f"**Смен отработано:** {model['shifts']}"
            )
            
            if model.get('photo'):
                await message.answer_photo(
                    photo=model['photo'],
                    caption=text,
                    reply_markup=partner_kb.model_actions(model['id'], model['status']),
                    parse_mode="Markdown"
                )
            else:
                await message.answer(
                    text,
                    reply_markup=partner_kb.model_actions(model['id'], model['status']),
                    parse_mode="Markdown"
                )
        else:
            # Multiple models found - show list
            text = (
                f"🔍 **Найдено моделей: {len(models)}**\n\n"
                f"По запросу '{search_term}':\n\n"
            )
            
            for i, model in enumerate(models[:5], 1):  # Show max 5 results
                text += f"{i}. **{model['name']}** ({model['age']}) - @{model['telegram']} - {model['status']}\n"
            
            if len(models) > 5:
                text += f"\n... и ещё {len(models) - 5} моделей"
            
            await message.answer(
                text,
                reply_markup=partner_kb.partner_models_list(models),
                parse_mode="Markdown"
            )
            
    except Exception as e:
        logger.error(f"Error in process_telegram_search: {e}")
        await message.answer(
            "❌ Ошибка поиска. Попробуйте снова.",
            reply_markup=partner_kb.all_models_menu(),
            parse_mode="Markdown"
        )
    
    await state.clear()

@router.callback_query(F.data.startswith("partner_select_model_"))
async def select_model_from_list(callback: CallbackQuery):
    """Select and show model details from models list"""
    if not await is_partner(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    model_id = int(callback.data.split("_")[3])
    model = await db.get_model(model_id)
    
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    # Check if this model belongs to this partner
    if model['partner_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # Show model details similar to existing model details handler
    status_emojis = {
        MODEL_STATUSES[0]: "👀",  # "На рассмотрении"
        MODEL_STATUSES[1]: "📅",  # "Назначено собеседование" 
        MODEL_STATUSES[2]: "✅",  # "Собеседование пройдено"
        MODEL_STATUSES[3]: "💼",  # "Работает"
        MODEL_STATUSES[4]: "❌",  # "Отчислена"
        MODEL_STATUSES[5]: "⛔",   # "⛔ Отклонена администратором"
        MODEL_STATUSES[6]: "🆕"   # "Одобренна администратором"
    }
    status_emoji = status_emojis.get(model['status'], "❓")
    partner_name = model.get('sub_partner_name', '') or 'Неизвестен'
    
    type_ru = TYPE_LABELS_RU.get(model.get('model_type','Online'), model.get('model_type','Online'))
    text = (
        f"📋 **Модель**\n\n"
        f"**Партнёр:** {partner_name}\n"
        f"**Имя:** {model['name']}\n"
        f"**Возраст:** {model['age']}\n"
        f"**Тип:** {type_ru}\n"
        f"**Telegram:** @{model['telegram']}\n"
        f"**Статус:** {status_emoji} {model['status']}\n"
        f"**Смен отработано:** {model['shifts']}\n"
    )
    
    if model['status'] == MODEL_STATUSES[4] and model['drop_reason']:  # "Отчислена"
        text += f"**Причина отказа:** {model['drop_reason']}\n"
    
    # Show the model photo if available
    try:
        if model['photo']:
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=model['photo'],
                caption=text,
                reply_markup=partner_kb.model_actions(model_id, model['status']),
                parse_mode="Markdown"
            )
        else:
            await safe_edit_message(
                callback,
                text,
                reply_markup=partner_kb.model_actions(model_id, model['status'])
            )
    except Exception as e:
        logger.error(f"Error in select_model_from_list: {e}")
        await callback.answer("❌ Ошибка отображения модели", show_alert=True)
    
    await callback.answer()
