"""
Common reply keyboards shared across roles.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

SHOW_PANEL_TEXT = "📋 Показать панель"

def show_panel_keyboard() -> ReplyKeyboardMarkup:
    """Persistent reply keyboard with a single "Show Panel" button for all users."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=SHOW_PANEL_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=False,
        selective=False,
    )
