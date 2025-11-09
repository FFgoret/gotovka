"""
Keyboard module for super admin functionality.
Contains all keyboards and inline buttons for super admin role.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Dict, Any
from bot.config import TYPE_LABELS_RU

def main_menu() -> InlineKeyboardMarkup:
    """
    Create main menu keyboard for super admin.
    
    Returns:
        InlineKeyboardMarkup: Main menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Super Admin main menu buttons to Russian
    buttons = [
        ("🆕 ЗАЯВКИ ОПЕРОВ", "admin_new_operators"),  # Pending operators
        ("👥 Операторы", "admin_all_operators"),  # All operators
        ("📋 ЗАЯВКИ МОДЕЛИ", "admin_applications"),  # Applications
        ("📏 Модели", "admin_models_overview"),  # Models
        ("🧾 ЗАЯВКИ АГЕНТЫ", "admin_agent_applications"), 
        ("👨‍💼 Агенты", "admin_agents_stats"),  # Agents # Agent applications
        ("👥 Пользователи", "admin_users"),  # Users
        ("🤝 Партнёры", "admin_partners_stats"),  # Partners
        ("📢 Сделать объявление", "admin_make_announcement"), 
        ("📊 Статистика", "admin_statistics"),  # Statistics # Broadcast
        ("📝 Обновить информацию", "admin_update_info"),  # Update Info
        ("➕ Добавить агента", "admin_add_agent"),  # Add Agent
        ("🆕 Добавить партнёра", "admin_add_partner")  # Add Partner
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2, 2, 2, 2, 2)  # layout rows
    return builder.as_markup()

def users_menu() -> InlineKeyboardMarkup:
    """
    Create users management keyboard.
    
    Returns:
        InlineKeyboardMarkup: Users menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Users menu buttons to Russian
    buttons = [
        ("👨‍💼 Агенты", "admin_view_agents"),  # Agents
        ("🤝 Партнёры", "admin_view_partners_list"),  # Partners
        ("🔙 Назад", "admin_back_main")  # Back
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2, 1)
    return builder.as_markup()

def applications_menu() -> InlineKeyboardMarkup:
    """
    Create applications management keyboard.
    
    Returns:
        InlineKeyboardMarkup: Applications menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Applications menu buttons to Russian
    buttons = [
        ("⏳ Ожидают рассмотрения", "admin_pending_apps"),  # Pending
        ("✅ Одобрено", "admin_approved_apps"),  # Approved
        ("❌ Отклонено", "admin_rejected_apps"),  # Rejected
        ("🔙 Назад", "admin_back_main")  # Back
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1, 1, 1, 1)
    return builder.as_markup()

def operators_list(operators: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create keyboard listing all operators with username and status.
    Each button opens operator details.
    """
    builder = InlineKeyboardBuilder()
    for op in operators:
        text = f"👤 @{op['telegram_username']} — {op['status']}"
        builder.button(text=text, callback_data=f"admin_view_operator_{op['id']}")
    # Back to main
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_main")
    rows = len(operators)
    if rows > 0:
        builder.adjust(*([1] * rows + [1]))
    else:
        builder.adjust(1)
    return builder.as_markup()


def operator_detail_actions(op: Dict[str, Any]) -> InlineKeyboardMarkup:
    """
    Create action buttons for operator detail card with a Back button.
    """
    builder = InlineKeyboardBuilder()
    status = op.get("status")
    op_id = op.get("id")
    if status == "На рассмотрении":
        builder.button(text="✅ Обработать", callback_data=f"admin_operator_process_{op_id}")
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "Обрабатывается":
        builder.button(text="🚀 Перевести в работает", callback_data=f"admin_operator_working_{op_id}")
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "Работает":
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "⛔ Отклонён":
        builder.button(text="♻️ Вернуть в рассмотрение", callback_data=f"admin_operator_pending_{op_id}")
    # Back to list
    builder.button(text="⬅️ Назад", callback_data="admin_all_operators")
    builder.adjust(2, 1)
    return builder.as_markup()


def partners_menu(partners: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create partners list keyboard with edit/delete options.
    
    Args:
        partners: List of partner dictionaries
        
    Returns:
        InlineKeyboardMarkup: Partners menu keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for partner in partners:
        # Partner name button with type label
        type_en = partner.get('partner_type', 'Online')
        type_ru = TYPE_LABELS_RU.get(type_en, type_en)
        label = f"{type_ru} | {partner['name']}"
        builder.button(
            text=label, 
            callback_data=f"admin_partner_info_{partner['tg_id']}"
        )
        
        # Delete button - TRANSLATED: "Delete" -> "Удалить"
        builder.button(
            text="❌ Удалить", 
            callback_data=f"admin_delete_partner_{partner['tg_id']}"
        )
    
    # TRANSLATED: "Back" -> "Назад"
    builder.button(text="🔙 Назад", callback_data="admin_back_main")
    
    # Adjust layout: 2 buttons per partner row, back button on separate row
    partner_rows = len(partners)
    if partner_rows > 0:
        builder.adjust(*([2] * partner_rows + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def agent_application_actions(tg_id: int) -> InlineKeyboardMarkup:
    """
    Create action buttons for agent application approval.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Одобрить", callback_data=f"admin_approve_agent_{tg_id}")
    builder.button(text="❌ Отклонить", callback_data=f"admin_reject_agent_{tg_id}")
    builder.adjust(2)
    return builder.as_markup()


def application_actions(app_id: int) -> InlineKeyboardMarkup:
    """
    Create action buttons for a specific application.
    
    Args:
        app_id: Application ID
        
    Returns:
        InlineKeyboardMarkup: Application actions keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Application actions buttons to Russian
    buttons = [
        ("✅ Одобрить", f"admin_approve_app_{app_id}"),  # Approve
        ("❌ Отклонить", f"admin_reject_app_{app_id}"),  # Reject
        ("🔙 Назад", "admin_applications")  # Back
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(2, 1)
    return builder.as_markup()

def confirm_delete_partner(partner_id: int) -> InlineKeyboardMarkup:
    """
    Create confirmation keyboard for partner deletion.
    
    Args:
        partner_id: Partner Telegram ID
        
    Returns:
        InlineKeyboardMarkup: Confirmation keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Delete partner confirmation buttons to Russian
    buttons = [
        ("✅ Да, удалить", f"admin_confirm_delete_partner_{partner_id}"),  # Yes, Delete
        ("❌ Отмена", "admin_partners")  # Cancel
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1, 1)
    return builder.as_markup()

def back_to_main() -> InlineKeyboardMarkup:
    """
    Create simple back to main menu button.
    
    Returns:
        InlineKeyboardMarkup: Back button keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Back to Main" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_main")
    return builder.as_markup()

def edit_partner_info(partner_id: int) -> InlineKeyboardMarkup:
    """
    Create keyboard for editing partner information.
    
    Args:
        partner_id: Partner Telegram ID
        
    Returns:
        InlineKeyboardMarkup: Edit partner keyboard
    """
    builder = InlineKeyboardBuilder()
    
    # TRANSLATED: Edit partner buttons to Russian
    buttons = [
        ("✏️ Редактировать описание", f"admin_edit_partner_desc_{partner_id}"),  # Edit Description
        ("🔙 Назад", "admin_partners")  # Back
    ]
    
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)
    
    builder.adjust(1, 1)
    return builder.as_markup()

def operator_actions_for(op: Dict[str, Any]) -> InlineKeyboardMarkup:
    """
    Create action buttons for operator depending on status.
    """
    builder = InlineKeyboardBuilder()
    status = op.get("status")
    op_id = op.get("id")
    if status == "На рассмотрении":
        builder.button(text="✅ Обработать", callback_data=f"admin_operator_process_{op_id}")
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "Обрабатывается":
        builder.button(text="🚀 Перевести в работает", callback_data=f"admin_operator_working_{op_id}")
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "Работает":
        builder.button(text="❌ Отклонить", callback_data=f"admin_operator_reject_{op_id}")
    elif status == "⛔ Отклонён":
        builder.button(text="♻️ Вернуть в рассмотрение", callback_data=f"admin_operator_pending_{op_id}")
    else:
        builder.button(text="❓ Обновить", callback_data=f"admin_all_operators")
    builder.adjust(2)
    return builder.as_markup()


def operator_new_application_actions(op_id: int) -> InlineKeyboardMarkup:
    """
    Create action buttons for a newly submitted operator notification to admins.

    Buttons:
    - ✅ Принять -> callback_data=admin_accept_operator_{operator_id}
    - ❌ Отклонить -> callback_data=admin_reject_operator_{operator_id}
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Принять", callback_data=f"admin_accept_operator_{op_id}")
    builder.button(text="❌ Отклонить", callback_data=f"admin_reject_operator_{op_id}")
    builder.adjust(2)
    return builder.as_markup()


def cancel_operation() -> InlineKeyboardMarkup:
    """
    Create cancel operation keyboard.
    
    Returns:
        InlineKeyboardMarkup: Cancel keyboard
    """
    builder = InlineKeyboardBuilder()
    # TRANSLATED: "Cancel" -> "Отмена"
    builder.button(text="❌ Отмена", callback_data="admin_cancel")
    return builder.as_markup()


def confirm_broadcast() -> InlineKeyboardMarkup:
    """
    Confirmation keyboard for sending announcement broadcast.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить", callback_data="admin_announce_confirm")
    builder.button(text="❌ Отмена", callback_data="admin_cancel")
    builder.adjust(2)
    return builder.as_markup()


def confirm_update_info() -> InlineKeyboardMarkup:
    """
    Confirmation keyboard for saving/updating info post.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Сохранить", callback_data="admin_info_confirm")
    builder.button(text="❌ Отмена", callback_data="admin_cancel")
    builder.adjust(2)
    return builder.as_markup()


def partner_type_selection() -> InlineKeyboardMarkup:
    """
    Create partner type selection keyboard (Online/Offline).
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="🌐 Онлайн", callback_data="admin_partner_type_Online")
    builder.button(text="🏢 Офлайн", callback_data="admin_partner_type_Offline")
    builder.adjust(2)
    return builder.as_markup()

def models_list(models: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create keyboard for models list.
    
    Args:
        models: List of model dictionaries
        
    Returns:
        InlineKeyboardMarkup: Models list keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for model in models[:10]:  # Limit to 10 models per page to avoid keyboard size limits
        model_text = f"{model['name']} ({model['age']}) - {model['status']}"
        builder.button(
            text=model_text,
            callback_data=f"admin_model_details_{model['id']}"
        )
    
    # TRANSLATED: "Back to Main" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_main")
    
    # Adjust layout: 1 model per row, back button on separate row
    model_rows = min(len(models), 10)
    builder.adjust(*([1] * model_rows + [1]))
    
    return builder.as_markup()

def agents_list(agents: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create keyboard for agents list with delete functionality.
    
    Args:
        agents: List of agent dictionaries
        
    Returns:
        InlineKeyboardMarkup: Agents list keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for agent in agents:
        # Agent name button (for viewing stats)
        agent_text = f"{agent['tg_id']} (@{agent.get('username', 'no_username')})"
        builder.button(
            text=agent_text,
            callback_data=f"admin_agent_stats_{agent['tg_id']}"
        )
        
        # Delete button - TRANSLATED: "Delete" -> "Удалить"
        builder.button(
            text="❌ Удалить",
            callback_data=f"admin_delete_agent_{agent['tg_id']}"
        )
    
    # TRANSLATED: "Back to Main" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_main")
    
    # Adjust layout: 2 buttons per agent row (name + delete), back button on separate row
    agent_rows = len(agents)
    if agent_rows > 0:
        builder.adjust(*([2] * agent_rows + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()

def partners_list(partners: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """
    Create keyboard for partners list with delete functionality.
    
    Args:
        partners: List of partner dictionaries
        
    Returns:
        InlineKeyboardMarkup: Partners list keyboard
    """
    builder = InlineKeyboardBuilder()
    
    for partner in partners:
        # Partner name button (for viewing stats)
        partner_text = f"{partner['tg_id']} (@{partner.get('username', 'no_username')})"
        builder.button(
            text=partner_text,
            callback_data=f"admin_partner_stats_{partner['tg_id']}"
        )
        
        # Delete button - TRANSLATED: "Delete" -> "Удалить"
        builder.button(
            text="❌ Удалить",
            callback_data=f"admin_delete_partner_{partner['tg_id']}"
        )
    
    # TRANSLATED: "Back to Main" -> "Назад в меню"
    builder.button(text="🔙 Назад в меню", callback_data="admin_back_main")
    
    # Adjust layout: 2 buttons per partner row (name + delete), back button on separate row
    partner_rows = len(partners)
    if partner_rows > 0:
        builder.adjust(*([2] * partner_rows + [1]))
    else:
        builder.adjust(1)
    
    return builder.as_markup()
