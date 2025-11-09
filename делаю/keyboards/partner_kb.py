"""
Keyboard module for partner functionality.
Contains all keyboards and inline buttons for partner role.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Dict, Any
from bot.config import MODEL_STATUSES

def main_menu() -> InlineKeyboardMarkup:
    """
    Create main menu keyboard for partner.
    
    Returns:
        InlineKeyboardMarkup: Main menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Partner menu buttons to Russian
    buttons = [
        ("🆕 Новые заявки", "partner_new_apps"),  # New Applications
        ("📅 Назначено собеседование", "partner_interview_scheduled"),  # Interview Scheduled
        ("✅ Собеседование пройдено", "partner_interview_passed"),  # Interview Passed
        ("👨‍💼 Управление моделями", "partner_manage_models"),  # Manage Models
        ("📏 Модели", "partner_all_models")  # Models
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2, 2, 2)  # 2-2-2 layout
    return builder.as_markup()

def models_by_status(models: List[Dict[str, Any]], status: str) -> InlineKeyboardMarkup:
    """
    Create keyboard showing models with a specific status.
    
    Args:
        models: List of model dictionaries
        status: Current status filter
        
    Returns:
        InlineKeyboardMarkup: Models list keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for model in models:
        builder.button(
            text=f"{model['name']} (Возраст: {model['age']})",
            callback_data=f"partner_model_{model['id']}"
        )
    
    # TRANSLATED: "Back to Menu" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="partner_back_main")
    
    # Adjust layout: 1 model per row, back button on separate row
    model_count = len(models)
    if model_count > 0:
        builder.adjust(*([1] * model_count + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def model_actions(model_id: int, current_status: str) -> InlineKeyboardMarkup:
    """
    Create action buttons for model management based on current status.
    Uses Russian status names from MODEL_STATUSES config.
    
    Args:
        model_id: Model ID
        current_status: Current model status (Russian)
        
    Returns:
        InlineKeyboardMarkup: Model actions keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # Determine next possible statuses based on current status (using status indices to avoid callback_data length limits)
    if current_status == MODEL_STATUSES[6]:  # "Одобренна администратором"
        builder.button(
            text="📅 Назначить собеседование",
            callback_data=f"partner_change_status_{model_id}_1"  # Index 1
        )
        builder.button(
            text="❌ Отклонить",
            callback_data=f"partner_change_status_{model_id}_4"  # Index 4
        )
        
    elif current_status == MODEL_STATUSES[1]:  # "Назначено собеседование"
        builder.button(
            text="✅ Собеседование прошла",
            callback_data=f"partner_change_status_{model_id}_2"  # Index 2
        )
        builder.button(
            text="❌ Не прошла собеседование",
            callback_data=f"partner_change_status_{model_id}_4"  # Index 4
        )
        
    elif current_status == MODEL_STATUSES[2]:  # "Собеседование пройдено"
        builder.button(
            text="🚀 Начать работать",
            callback_data=f"partner_change_status_{model_id}_3"  # Index 3
        )
        builder.button(
            text="❌ Отчислена",
            callback_data=f"partner_change_status_{model_id}_4"  # Index 4
        )
    
    elif current_status == MODEL_STATUSES[3]:  # "Работает"
        builder.button(
            text="📊 Редактировать смены",
            callback_data=f"partner_edit_shifts_{model_id}"
        )
        builder.button(
            text="❌ Прекратить работу",
            callback_data=f"partner_change_status_{model_id}_4"  # Index 4
        )
    
    # Add back button
    builder.button(text="🔙 Назад", callback_data="partner_back_to_status")
    
    # Adjust layout based on number of buttons
    button_count = len(builder.export()) - 1  # Exclude back button
    if button_count == 2:
        builder.adjust(2, 1)
    elif button_count == 1:
        builder.adjust(1, 1)
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def confirm_status_change(model_id: int, new_status_index: int) -> InlineKeyboardMarkup:
    """
    Create confirmation keyboard for status change.
    Uses status index instead of full name to avoid callback_data length limits.
    
    Args:
        model_id: Model ID
        new_status_index: Index of the new status in MODEL_STATUSES
        
    Returns:
        InlineKeyboardMarkup: Confirmation keyboard
    """
    builder = InlineKeyboardBuilder()
    
    if new_status_index == 4:  # "Отчислена"
        # For dropped out status, we need to ask for reason first
        builder.button(
            text="✅ Да, указать причину",
            callback_data=f"partner_confirm_dropout_{model_id}"
        )
    else:
        builder.button(
            text="✅ Подтвердить",
            callback_data=f"partner_confirm_status_{model_id}_{new_status_index}"
        )
    
    builder.button(
        text="❌ Отмена",
        callback_data=f"partner_model_{model_id}"
    )
    
    builder.adjust(1, 1)
    return builder.as_markup()

def working_models_menu(models: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create menu for managing working models.
    
    Args:
        models: List of working models
        
    Returns:
        InlineKeyboardMarkup: Working models menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for model in models:
        # TRANSLATED: "shifts" -> "смен"
        builder.button(
            text=f"{model['name']} ({model['shifts']} смен)",
            callback_data=f"partner_manage_model_{model['id']}"
        )
    
    # TRANSLATED: "Back to Menu" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="partner_back_main")
    
    # Adjust layout: 1 model per row, back button on separate row
    model_count = len(models)
    if model_count > 0:
        builder.adjust(*([1] * model_count + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def edit_shifts_actions(model_id: int) -> InlineKeyboardMarkup:
    """
    Create keyboard for editing model shifts.
    
    Args:
        model_id: Model ID
        
    Returns:
        InlineKeyboardMarkup: Edit shifts keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # Quick increment buttons
    increments = ["+1", "+5", "+10"]
    for inc in increments:
        builder.button(
            text=inc,
            callback_data=f"partner_add_shifts_{model_id}_{inc[1:]}"
        )
    
    # Manual edit button - TRANSLATED: "Set Custom" -> "Установить вручную"
    builder.button(
        text="✏️ Установить вручную",
        callback_data=f"partner_set_shifts_{model_id}"
    )
    
    # Back button - TRANSLATED: "Back" -> "Назад"
    builder.button(
        text="🔙 Назад",
        callback_data=f"partner_manage_model_{model_id}"
    )
    
    builder.adjust(3, 1, 1)
    return builder.as_markup()

def back_to_main() -> InlineKeyboardMarkup:
    """
    Create simple back to main menu button.
    
    Returns:
        InlineKeyboardMarkup: Back button keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Back to Menu" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="partner_back_main")
    return builder.as_markup()

def cancel_operation() -> InlineKeyboardMarkup:
    """
    Create cancel operation keyboard.
    
    Returns:
        InlineKeyboardMarkup: Cancel keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Cancel" -> "Отмена"
    builder.button(text="❌ Отмена", callback_data="partner_cancel")
    return builder.as_markup()

def all_models_menu() -> InlineKeyboardMarkup:
    """
    Create keyboard for all models view with search option.
    
    Returns:
        InlineKeyboardMarkup: All models menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("🔍 Поиск по Telegram", "partner_search_telegram"),
        ("🔙 Назад", "partner_back_main")
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1, 1)
    return builder.as_markup()

def partner_models_list(models: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create keyboard for partner models list.
    
    Args:
        models: List of model dictionaries
        
    Returns:
        InlineKeyboardMarkup: Partner models list keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for model in models[:8]:  # Limit to 8 models to leave space for bottom buttons
        model_text = f"{model['name']} ({model['age']}) - {model['status']}"
        builder.button(
            text=model_text,
            callback_data=f"partner_select_model_{model['id']}"
        )
    
    # Bottom buttons
    builder.button(text="🔍 Поиск по Telegram", callback_data="partner_search_telegram")
    builder.button(text="🔙 Назад", callback_data="partner_back_main")
    
    # Adjust layout: 1 model per row, then 2 buttons in the last row
    model_rows = min(len(models), 8)
    builder.adjust(*([1] * model_rows + [2]))
    
    return builder.as_markup()

def back_to_status_menu(status: str) -> InlineKeyboardMarkup:
    """
    Create back button to specific status menu.
    
    Args:
        status: Status to return to
        
    Returns:
        InlineKeyboardMarkup: Back to status keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # Map status to callback data
    status_callbacks = {
        "Under Review": "partner_under_review",
        "Interview Scheduled": "partner_interview_scheduled", 
        "Interview Passed": "partner_interview_passed",
        "Working": "partner_manage_models"
    }
    
    callback = status_callbacks.get(status, "partner_back_main")
    builder.button(text="🔙 Назад", callback_data=callback)
    return builder.as_markup()
