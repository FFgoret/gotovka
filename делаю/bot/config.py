"""
Bot configuration module.
Handles environment variables and bot settings.
"""

import os
from typing import Optional

# Bot token - Replace with your actual bot token from @BotFather
BOT_TOKEN = os.getenv('BOT_TOKEN', '8222443171:AAGydNH1tT2u-qJ6pA0CtzwOJdcQDiA_Ql4')

# Database configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'bot_database.db')

# Super admin configuration - Replace with your Telegram ID
SUPER_ADMIN_ID = int(os.getenv('SUPER_ADMIN_ID', '7295018817'))  # Replace with actual admin ID

# Optional: support multiple admin IDs (comma-separated env ADMIN_IDS), default to [SUPER_ADMIN_ID]
ADMIN_IDS = [
    int(x) for x in os.getenv('ADMIN_IDS', str(SUPER_ADMIN_ID)).split(',') if x.strip().isdigit()
]

# Model statuses - TRANSLATED: English -> Russian
MODEL_STATUSES = [
    "На рассмотрении",      # Under Review
    "Назначено собеседование", # Interview Scheduled
    "Собеседование пройдено",   # Interview Passed
    "Работает",            # Working
    "Отчислена",           # Dropped Out
    "⛔ Отклонена администратором", # Aancel by admin
    "Одобренна администратором" # Accept by admin
]

# Operator statuses
OPERATOR_STATUSES = [
    "На рассмотрении",       # Pending
    "Обрабатывается",         # Under Review
    "Работает",              # Working
    "⛔ Отклонён"             # Rejected
]

# User roles
USER_ROLES = {
    "SUPER_ADMIN": "super_admin",
    "AGENT": "agent", 
    "PARTNER": "partner"
}

# Statuses that should be hidden from partners
PARTNER_HIDDEN_STATUSES = [
    "На рассмотрении",     # Under Review
    "⛔ Отклонена администратором"  # Rejected by Admin
]

# Type labels (EN -> RU) for partners and models
TYPE_LABELS_RU = {
    "Online": "Онлайн",
    "Offline": "Офлайн",
}

def validate_config() -> bool:
    """
    Validate that all required configuration is present.
    
    Returns:
        bool: True if configuration is valid
    """
    if BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print("❌ Error: Please set your bot token in bot/config.py")
        return False
    
    if SUPER_ADMIN_ID == 123456789:
        print("⚠️  Warning: Please set your Telegram ID as SUPER_ADMIN_ID in bot/config.py")
    
    return True
