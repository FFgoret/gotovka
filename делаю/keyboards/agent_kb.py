"""
Keyboard module for agent functionality.
Contains all keyboards and inline buttons for agent role.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Dict, Any
from bot.config import TYPE_LABELS_RU

def main_menu() -> InlineKeyboardMarkup:
    """
    Create main menu keyboard for agent.
    
    Returns:
        InlineKeyboardMarkup: Main menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: "Add Model" -> "Добавить модель", "Working" -> "Работающие", "Statistics" -> "Статистика"
    buttons = [
        ("➥ Добавить модель", "agent_add_model"),
        ("➕ Добавить онлайн оператора", "agent_add_operator"),
        ("➕ Добавить агента", "agent_add_agent"),
        ("📈 Вся статистика", "agent_all_stats"),
        ("ℹ️ Информация", "agent_info")
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1, 1, 1, 1, 1)
    return builder.as_markup()

def partner_selection(partners: List[Dict[str, Any]], page: int = 1, per_page: int = 6) -> InlineKeyboardMarkup:
    """
    Create paginated partner selection keyboard for model submission.
    - Shows 6 partners per page (2 columns x 3 rows)
    - Navigation row: ◀️ (prev), 🔙 (back), ▶️ (next)

    Args:
        partners: List of partner dictionaries
        page: Current page (1-based)
        per_page: Items per page (default 6)
        
    Returns:
        InlineKeyboardMarkup: Partner selection keyboard with pagination
    """
    builder = InlineKeyboardBuilder()

    # Pagination math
    total = len(partners)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))  # clamp page
    start = (page - 1) * per_page
    end = start + per_page
    current_slice = partners[start:end]

    # Partner buttons (2 columns x 3 rows max)
    for partner in current_slice:
        type_en = partner.get('partner_type', 'Online')
        type_ru = TYPE_LABELS_RU.get(type_en, type_en)
        label = f"{type_ru} | {partner['name']}"
        builder.button(
            text=label,
            callback_data=f"agent_select_partner_{partner['id']}"
        )

    # Navigation row: ◀️ 🔙 ▶️
    if page > 1:
        builder.button(text="◀️", callback_data=f"agent_partners_prev_{page-1}")
    # Back to previous menu (agent main menu)
    builder.button(text="🔙", callback_data="agent_back_main")
    if page < total_pages:
        builder.button(text="▶️", callback_data=f"agent_partners_next_{page+1}")

    # Layout: 2,2,2 for partners rows; 3 for nav row
    # adjust will gracefully handle fewer items (e.g., last page)
    builder.adjust(2, 2, 2, 3)

    return builder.as_markup()

def model_statistics(models: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create statistics keyboard showing all models by agent.
    
    Args:
        models: List of model dictionaries
        
    Returns:
        InlineKeyboardMarkup: Statistics keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for model in models:
        builder.button(
            text=f"{model['name']} ({model['status']})",
            callback_data=f"agent_model_info_{model['id']}"
        )
    
    # TRANSLATED: "Back to Menu" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="agent_back_main")
    
    # Adjust layout: 1 model per row, back button on separate row
    model_count = len(models)
    if model_count > 0:
        builder.adjust(*([1] * model_count + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def all_stats_menu() -> InlineKeyboardMarkup:
    """
    Create submenu for all statistics options.
    """
    builder = InlineKeyboardBuilder()
    buttons = [
        ("📈 Статистика агентов", "agent_agents_stats"),
        ("📊 Статистика операторов", "agent_operators_status"),
        ("💼 Работающие модели", "agent_working_models"),
        ("📊 Статистика моделей", "agent_statistics"),
        ("🔙 Назад", "agent_back_main"),
    ]
    for text, cb in buttons:
        builder.button(text=text, callback_data=cb)
    builder.adjust(1,1,1,1,1)
    return builder.as_markup()


def invited_agents_list(invited: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create a keyboard listing invited agents for stats view.
    """
    builder = InlineKeyboardBuilder()
    for item in invited:
        label = f"{item.get('name','')} @{item.get('username','no_username')}".strip()
        builder.button(text=label, callback_data=f"agent_view_invited_{item['tg_id']}")
    builder.button(text="🔙 Назад в меню", callback_data="agent_back_main")
    rows = len(invited)
    builder.adjust(*([1]*rows + [1]) if rows else [1])
    return builder.as_markup()


def model_info_actions(model_id: int) -> InlineKeyboardMarkup:
    """
    Create action buttons for model information view.
    
    Args:
        model_id: Model ID
        
    Returns:
        InlineKeyboardMarkup: Model info actions keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: "Back to Statistics" -> "Назад к статистике"
    buttons = [
        ("🔙 Назад к статистике", "agent_statistics")
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1)
    return builder.as_markup()

def confirm_model_submission() -> InlineKeyboardMarkup:
    """
    Create confirmation keyboard for model submission.
    
    Returns:
        InlineKeyboardMarkup: Confirmation keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: "Submit Model" -> "Отправить модель", "Cancel" -> "Отмена"
    buttons = [
        ("✅ Отправить модель", "agent_confirm_submit"),
        ("❌ Отмена", "agent_cancel")
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2)
    return builder.as_markup()

def confirm_operator_submission() -> InlineKeyboardMarkup:
    """
    Create confirmation keyboard for operator submission.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить", callback_data="agent_operator_submit")
    builder.button(text="❌ Отмена", callback_data="agent_cancel")
    builder.adjust(2)
    return builder.as_markup()


def back_to_main() -> InlineKeyboardMarkup:
    """
    Create simple back to main menu button.
    
    Returns:
        InlineKeyboardMarkup: Back button keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Back to Menu" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="agent_back_main")
    return builder.as_markup()

def cancel_operation() -> InlineKeyboardMarkup:
    """
    Create cancel operation keyboard.
    
    Returns:
        InlineKeyboardMarkup: Cancel keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Cancel" -> "Отмена"
    builder.button(text="❌ Отмена", callback_data="agent_cancel")
    return builder.as_markup()


def model_type_selection() -> InlineKeyboardMarkup:
    """
    Create model type selection keyboard (Online/Offline).
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="🌐 Онлайн", callback_data="agent_model_type_Online")
    builder.button(text="🏢 Офлайн", callback_data="agent_model_type_Offline")
    builder.adjust(2)
    return builder.as_markup()
