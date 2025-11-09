"""
Agent handlers module.
Contains all handlers for agent functionality.
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest
import logging

from database.db import db
from keyboards import agent_kb
from keyboards import super_admin_kb
from keyboards import super_admin_kb as adm_kb
from bot.config import USER_ROLES, MODEL_STATUSES, ADMIN_IDS, TYPE_LABELS_RU

logger = logging.getLogger(__name__)

# Create router for agents
router = Router()

# FSM States for agent operations
class AgentStates(StatesGroup):
    waiting_for_model_type = State()
    selecting_partner = State()
    waiting_for_photo = State()
    waiting_for_name = State()
    waiting_for_age = State()
    waiting_for_telegram = State()
    waiting_for_additional_info = State()
    confirming_submission = State()

# FSM States for adding operator
class OperatorStates(StatesGroup):
    waiting_for_age = State()
    waiting_for_english = State()
    waiting_for_pc = State()
    waiting_for_experience = State()
    waiting_for_telegram = State()
    waiting_for_available = State()
    confirming = State()

# FSM States for adding agent applications
class AddAgentStates(StatesGroup):
    waiting_for_tg_id = State()
    waiting_for_username = State()
    waiting_for_age = State()
    waiting_for_found_us = State()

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

# Filter to restrict access to agents only
async def is_agent(message_or_callback):
    """Check if user is an agent"""
    user_id = message_or_callback.from_user.id
    user = await db.get_user(user_id)
    return user and user['role'] == USER_ROLES["AGENT"]

@router.message(Command("agent"))
async def agent_start(message: Message):
    """
    Handle /agent command - show agent main menu.
    
    Args:
        message: Telegram message object
    """
    if not await is_agent(message):
        # TRANSLATED: Access denied message
        await message.answer("❌ Доступ запрещён. У вас нет прав агента.")
        return
    
    # TRANSLATED: Agent panel welcome message
    await message.answer(
        "👨‍💼 **Панель Агента**\n\n"
        "Добро пожаловать на вашу панель управления. Выберите опцию:",
        reply_markup=agent_kb.main_menu(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "agent_info")
async def agent_show_info(callback: CallbackQuery):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    info = await db.get_latest_info()
    if not info or (not info.get('text') and not info.get('photo_id')):
        await safe_edit_message(
            callback,
            "ℹ️ Нет доступной информации.",
            reply_markup=agent_kb.back_to_main(),
            remove_media=True
        )
        await callback.answer()
        return
    text = info.get('text', '') or ''
    photo_id = info.get('photo_id')
    if photo_id:
        # replace current message to avoid mixing media
        await callback.message.delete()
        await callback.message.answer_photo(photo=photo_id, caption=text or "ℹ️ Информация", reply_markup=agent_kb.back_to_main(), parse_mode="Markdown")
    else:
        await safe_edit_message(callback, text or "ℹ️ Информация", reply_markup=agent_kb.back_to_main(), remove_media=True)
    await callback.answer()

@router.callback_query(F.data == "agent_all_stats")
async def show_all_stats_menu(callback: CallbackQuery):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    text = (
        "📈 **Вся статистика**\n\n"
        "Выберите раздел:"
    )
    await safe_edit_message(
        callback,
        text,
        reply_markup=agent_kb.all_stats_menu(),
        remove_media=True
    )
    await callback.answer()


@router.callback_query(F.data == "agent_back_main")
async def back_to_main_menu(callback: CallbackQuery):
    """Handle back to main menu button"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not await is_agent(callback):
        # TRANSLATED: Access denied callback
        await callback.answer("❌ Доступ запрещён.")
        return
    
    # TRANSLATED: Agent main menu text
    main_text = (
        "👨‍💼 **Панель Агента**\n\n"
        "Добро пожаловать на вашу панель управления. Выберите опцию:"
    )
    
    # Use safe editing with media removal for back to main
    await safe_edit_message(
        callback,
        main_text,
        reply_markup=agent_kb.main_menu(),
        remove_media=True  # Remove photos/videos when going back to main
    )
    
    await callback.answer()

# Add Agent handlers
@router.callback_query(F.data == "agent_add_agent")
async def start_add_agent(callback: CallbackQuery, state: FSMContext):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    await state.set_state(AddAgentStates.waiting_for_tg_id)
    await callback.message.edit_text(
        "➕ Добавление агента\n\n"
        "Отправьте Telegram ID кандидата:",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AddAgentStates.waiting_for_tg_id)
async def add_agent_tg_id(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    try:
        tg_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введите корректный числовой Telegram ID:", reply_markup=agent_kb.cancel_operation())
        return
    await state.update_data(tg_id=tg_id)
    await state.set_state(AddAgentStates.waiting_for_username)
    await message.answer("Отправьте username кандидата (без @):", reply_markup=agent_kb.cancel_operation())

@router.message(AddAgentStates.waiting_for_username)
async def add_agent_username(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    username = message.text.replace('@','').strip()
    if not username:
        await message.answer("❌ Укажите корректный username:", reply_markup=agent_kb.cancel_operation())
        return
    await state.update_data(username=username)
    await state.set_state(AddAgentStates.waiting_for_age)
    await message.answer("Отправьте возраст кандидата (цифрой):", reply_markup=agent_kb.cancel_operation())

@router.message(AddAgentStates.waiting_for_age)
async def add_agent_age(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    try:
        age = int(message.text.strip())
        if age < 14 or age > 100:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Укажите корректный возраст (14-100):", reply_markup=agent_kb.cancel_operation())
        return
    await state.update_data(age=age)
    await state.set_state(AddAgentStates.waiting_for_found_us)
    await message.answer("Где нас нашли? (например: Telegram group)", reply_markup=agent_kb.cancel_operation())

@router.message(AddAgentStates.waiting_for_found_us)
async def add_agent_found_us(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    found_us = message.text.strip()
    data = await state.get_data()
    # Create application in DB
    app_id = await db.create_agent_application(
        tg_id=data['tg_id'],
        username=data['username'],
        age=data['age'],
        found_us=found_us,
        invited_by=message.from_user.id
    )

    if app_id:
        # Confirm to agent
        await message.answer(
            "📩 Заявка нового агента отправлена!\n\n"
            f"ID: {data['tg_id']}\n"
            f"Username: @{data['username']}\n"
            f"Возраст: {data['age']}\n"
            f"Где нашли: {found_us}",
            reply_markup=agent_kb.back_to_main(),
            parse_mode="Markdown"
        )
        # Notify admins
        notify_text = (
            "🆕 Новая заявка агента!\n\n"
            f"🔗 Username: @{data['username']}\n"
            f"🆔 Telegram ID: {data['tg_id']}\n"
            f"🎂 Возраст: {data['age']}\n"
            f"📍 Источник: {found_us}"
        )
        try:
            for admin_id in ADMIN_IDS:
                await message.bot.send_message(
                    chat_id=admin_id,
                    text=notify_text,
                    reply_markup=adm_kb.agent_application_actions(data['tg_id']),
                    parse_mode="Markdown"
                )
        except Exception:
            pass
    else:
        await message.answer("❌ Не удалось отправить заявку. Попробуйте позже.", reply_markup=agent_kb.back_to_main())
    await state.clear()

# Add Operator handlers
@router.callback_query(F.data == "agent_add_operator")
async def start_add_operator(callback: CallbackQuery, state: FSMContext):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    await state.set_state(OperatorStates.waiting_for_age)
    await callback.message.edit_text(
        "🧑‍💻 Добавление оператора\n\n"
        "🎂 Возраст:",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(OperatorStates.waiting_for_age)
async def operator_age(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    await state.update_data(age=message.text.strip())
    await state.set_state(OperatorStates.waiting_for_english)
    await message.answer("🇬🇧 Знание английского языка:", reply_markup=agent_kb.cancel_operation())

@router.message(OperatorStates.waiting_for_english)
async def operator_english(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    await state.update_data(english_level=message.text.strip())
    await state.set_state(OperatorStates.waiting_for_pc)
    await message.answer("🖥️ Конфигурация ПК:", reply_markup=agent_kb.cancel_operation())

@router.message(OperatorStates.waiting_for_pc)
async def operator_pc(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    await state.update_data(pc_config=message.text.strip())
    await state.set_state(OperatorStates.waiting_for_experience)
    await message.answer("🧰 Опыт:", reply_markup=agent_kb.cancel_operation())

@router.message(OperatorStates.waiting_for_experience)
async def operator_experience(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    await state.update_data(experience=message.text.strip())
    await state.set_state(OperatorStates.waiting_for_telegram)
    await message.answer("📱 ЮЗ Телеграма (без @):", reply_markup=agent_kb.cancel_operation())

@router.message(OperatorStates.waiting_for_telegram)
async def operator_telegram(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    username = message.text.replace("@", "").strip()
    if not username:
        await message.answer("❌ Укажите корректный юзернейм Telegram:")
        return
    await state.update_data(telegram_username=username)
    await state.set_state(OperatorStates.waiting_for_available)
    await message.answer("⏱️ Готов работать 5/2 по 6-7ч? :", reply_markup=agent_kb.cancel_operation())

@router.message(OperatorStates.waiting_for_available)
async def operator_available(message: Message, state: FSMContext):
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    await state.update_data(available=message.text.strip())
    data = await state.get_data()
    await state.set_state(OperatorStates.confirming)
    await message.answer(
        "📋 Подтверждение заявки оператора\n\n"
        f"Возраст: {data.get('age')}\n"
        f"Английский: {data.get('english_level')}\n"
        f"ПК: {data.get('pc_config')}\n"
        f"Опыт: {data.get('experience')}\n"
        f"Телеграм: @{data.get('telegram_username')}\n"
        f"Доступность: {data.get('available')}\n\n"
        "Нажмите Отправить для подачи заявки.",
        reply_markup=agent_kb.confirm_operator_submission()
    )

@router.callback_query(F.data == "agent_operator_submit")
async def operator_submit(callback: CallbackQuery, state: FSMContext):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    data = await state.get_data()
    op_id = await db.add_operator(
        agent_id=callback.from_user.id,
        age=data.get('age',''),
        english_level=data.get('english_level',''),
        pc_config=data.get('pc_config',''),
        experience=data.get('experience',''),
        telegram_username=data.get('telegram_username',''),
        available=data.get('available','')
    )
    if op_id:
        await callback.message.edit_text(
            "✅ Заявка на оператора успешно отправлена. Супер админ рассмотрит её в ближайшее время.",
            reply_markup=agent_kb.back_to_main(),
            parse_mode="Markdown"
        )
        # Notify all super admins asynchronously about the new operator
        try:
            import asyncio
            from bot.config import ADMIN_IDS, USER_ROLES
            from keyboards import super_admin_kb as s_kb

            # Resolve agent username for mention
            agent_username = callback.from_user.username or "no_username"

            # Build operator info block
            operator_info = (
                f"• Возраст: {data.get('age','')}\n"
                f"• Английский: {data.get('english_level','')}\n"
                f"• ПК: {data.get('pc_config','')}\n"
                f"• Опыт: {data.get('experience','')}\n"
                f"• Telegram: @{data.get('telegram_username','')}\n"
                f"• Доступность: {data.get('available','')}"
            )

            notify_text = (
                "🆕 Новый оператор от агента!\n\n"
                f"👤 Агент: @{agent_username}\n"
                "📋 Информация об операторе:\n"
                f"{operator_info}"
            )

            # Collect admin IDs from DB role and static ADMIN_IDS
            admin_users = await db.get_users_by_role(USER_ROLES["SUPER_ADMIN"])  # type: ignore
            admin_ids_set = {*(u['tg_id'] for u in admin_users), *ADMIN_IDS}

            tasks = []
            for admin_id in admin_ids_set:
                tasks.append(
                    callback.bot.send_message(
                        chat_id=admin_id,
                        text=notify_text,
                        reply_markup=s_kb.operator_new_application_actions(op_id)
                    )
                )
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
        except Exception as e:
            logger.warning(f"Failed to notify admins about new operator {op_id}: {e}")
    else:
        await callback.message.edit_text(
            "❌ Не удалось отправить заявку. Попробуйте позже.",
            reply_markup=agent_kb.back_to_main(),
            parse_mode="Markdown"
        )
    await state.clear()
    await callback.answer()

@router.callback_query(F.data == "agent_agents_stats")
async def agent_agents_stats(callback: CallbackQuery):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    invited = await db.get_agent_applications_by_inviter(callback.from_user.id, status='approved')
    # Enrich with names via Telegram if possible
    enriched = []
    for item in invited:
        info = {'tg_id': item['tg_id'], 'username': item.get('username','no_username'), 'name': ''}
        try:
            chat = await callback.bot.get_chat(item['tg_id'])
            info['name'] = chat.full_name or ''
            if chat.username:
                info['username'] = chat.username
        except:
            pass
        enriched.append(info)
    if not enriched:
        await callback.message.edit_text(
            "📊 Статистика агентов\n\n❌ У вас нет приглашённых одобренных агентов.",
            reply_markup=agent_kb.back_to_main(),
            parse_mode="Markdown"
        )
    else:
        await callback.message.edit_text(
            "📊 Статистика агентов\n\nВыберите агента:",
            reply_markup=agent_kb.invited_agents_list(enriched),
            parse_mode="Markdown"
        )
    await callback.answer()

@router.callback_query(F.data.startswith("agent_view_invited_"))
async def agent_view_invited(callback: CallbackQuery):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    tg_id = int(callback.data.split("_")[-1])
    # Fetch stats
    stats_all = await db.get_agent_statistics()
    stats = next((s for s in stats_all if s['tg_id'] == tg_id), None)
    try:
        chat = await callback.bot.get_chat(tg_id)
        name = chat.full_name or 'Unknown'
        username = f"@{chat.username}" if chat.username else '@no_username'
    except:
        name = 'Unknown'
        username = '@no_username'
    text = (
        "👨‍💼 Агент\n\n"
        f"Имя: {name}\n"
        f"Username: {username}\n"
        f"Telegram ID: {tg_id}\n\n"
        "📊 Статистика:\n"
        f"• Всего моделей: {stats['total_models'] if stats else 0}\n"
        f"• Моделей за неделю: {stats['models_last_week'] if stats else 0}\n"
        f"• Моделей за месяц: {stats['models_last_month'] if stats else 0}"
    )
    await safe_edit_message(callback, text, reply_markup=agent_kb.back_to_main())
    await callback.answer()

@router.callback_query(F.data == "agent_operators_status")
async def operator_statuses(callback: CallbackQuery):
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    ops = await db.get_operators_by_agent(callback.from_user.id)
    if not ops:
        text = "📊 Статус операторов\n\n❌ Вы ещё не отправляли операторов."
    else:
        number_emojis = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
        lines = []
        for i, op in enumerate(ops, 1):
            emoji = number_emojis[i-1] if i <= 10 else f"{i}."
            lines.append(f"{emoji} @{op['telegram_username']} — {op['status']}")
        text = "📊 Статус операторов\n\n" + "\n".join(lines)
    await safe_edit_message(
        callback,
        text,
        reply_markup=agent_kb.back_to_main(),
        remove_media=True
    )
    await callback.answer()

# Add Model handlers
@router.callback_query(F.data == "agent_add_model")
async def start_add_model(callback: CallbackQuery, state: FSMContext):
    """Start the process of adding a new model"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.set_state(AgentStates.waiting_for_model_type)
    await callback.message.edit_text(
        "📍 Выберите тип модели:\n\n",
        reply_markup=agent_kb.model_type_selection(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("agent_model_type_"))
async def select_model_type(callback: CallbackQuery, state: FSMContext):
    """Handle model type selection and show filtered partners"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    model_type = callback.data.split("_")[-1]
    await state.update_data(model_type=model_type)
    partners = await db.get_partners()
    filtered = [p for p in partners if p.get('partner_type', 'Online') == model_type]
    if not filtered:
        await safe_edit_message(
            callback,
            "❌ Нет партнёров для выбранной категории. Свяжитесь с администратором или попробуйте позже.",
            reply_markup=agent_kb.back_to_main(),
            remove_media=True
        )
        await callback.answer()
        return
    await state.set_state(AgentStates.selecting_partner)
    await safe_edit_message(
        callback,
        "🤝 **Выберите партнёра**\n\nВыберите партнёра, которому назначить эту модель:",
        reply_markup=agent_kb.partner_selection(filtered, page=1),
        remove_media=True
    )
    await callback.answer()

@router.callback_query(F.data.startswith("agent_partners_next_"))
async def partners_next_page(callback: CallbackQuery, state: FSMContext):
    """Show next partners page (filtered by selected model type)"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    try:
        page = int(callback.data.split("_")[-1])
    except Exception:
        page = 1
    partners = await db.get_partners()
    data = await state.get_data()
    model_type = data.get('model_type', 'Online')
    filtered = [p for p in partners if p.get('partner_type', 'Online') == model_type]
    await callback.message.edit_text(
        "🤝 **Выберите партнёра**\n\n"
        "Выберите партнёра, которому назначить эту модель:",
        reply_markup=agent_kb.partner_selection(filtered, page=page),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.callback_query(F.data.startswith("agent_select_partner_"))
async def select_partner(callback: CallbackQuery, state: FSMContext):
    """Handle partner selection"""
    if not await is_agent(callback):
        # TRANSLATED: Access denied
        await callback.answer("❌ Доступ запрещён.")
        return
    
    partner_db_id = int(callback.data.split("_")[3])
    partner = await db.get_partner_by_id(partner_db_id)
    
    if not partner:
        # TRANSLATED: Partner not found
        await callback.answer("❌ Партнёр не найден.")
        return
    
    # Store partner tg_id (for models.partner_id FK) and sub_partner_name
    await state.update_data(
        partner_id=partner['tg_id'], 
        sub_partner_name=partner['name']
    )
    await state.set_state(AgentStates.waiting_for_photo)
    
    # TRANSLATED: Partner selected and photo upload request
    await callback.message.edit_text(
        f"✅ **Партнёр выбран: {partner['name']}**\n\n"
        f"Инфа о партнёре:\n{partner['description']}\n\n"
        "📸 **Загрузить фото модели**\n\n"
        "Пожалуйста, отправьте фото модели:",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )
    await callback.answer()

@router.message(AgentStates.waiting_for_photo, F.content_type == ContentType.PHOTO)
async def receive_photo(message: Message, state: FSMContext):
    """Handle photo upload"""
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    # Store photo file_id and move to next step
    photo_id = message.photo[-1].file_id
    await state.update_data(photo=photo_id)
    await state.set_state(AgentStates.waiting_for_name)
    
    # TRANSLATED: Photo received, ask for name
    await message.answer(
        "📸 **Фото получено**\n\n"
        "✏️ **Имя модели**\n\n"
        "Пожалуйста, отправьте имя модели:",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )

@router.message(AgentStates.waiting_for_photo)
async def invalid_photo(message: Message):
    """Handle non-photo messages when expecting photo"""
    # TRANSLATED: Invalid photo input error
    await message.answer(
        "❌ **Неправильный ввод**\n\n"
        "Пожалуйста, отправьте фото модели, а не текст.",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )

@router.message(AgentStates.waiting_for_name)
async def receive_name(message: Message, state: FSMContext):
    """Handle name input"""
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    # Store name and move to next step
    await state.update_data(name=message.text)
    await state.set_state(AgentStates.waiting_for_age)
    
        # TRANSLATED: Name received, ask for age
    await message.answer(
        f"✅ **Имя: {message.text}**\n\n"
         "🎂 **Возраст модели**\n\n"
        "Пожалуйста, укажите возраст модели (только цифры):",
         reply_markup=agent_kb.cancel_operation(),
         parse_mode="Markdown"
    )

@router.message(AgentStates.waiting_for_age)
async def receive_age(message: Message, state: FSMContext):
    """Handle age input"""
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    try:
        age = int(message.text)
        if age < 18 or age > 100:
            # TRANSLATED: Invalid age error
            await message.answer(
                "❌ **Неправильный возраст**\n\n"
                "Пожалуйста, введите правильный возраст (18-100):",
                reply_markup=agent_kb.cancel_operation(),
                parse_mode="Markdown"
            )
            return
        
        # Store age and move to next step
        await state.update_data(age=age)
        await state.set_state(AgentStates.waiting_for_telegram)
        
        await message.answer(
            f"✅ **Возраст: {age}**\n\n"
            "📱 **Имя пользователя в Telegram**\n\n"
            "Пожалуйста, отправьте имя пользователя модели в Telegram (без @):",
            reply_markup=agent_kb.cancel_operation(),
            parse_mode="Markdown"
        )
    except ValueError:
        await message.answer(
            "❌ **Некорректный ввод**\n\n"
            "Пожалуйста, отправьте только числа для возраста:",
            reply_markup=agent_kb.cancel_operation(),
            parse_mode="Markdown"
        )

@router.message(AgentStates.waiting_for_telegram)
async def receive_telegram(message: Message, state: FSMContext):
    """Handle telegram username input"""
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return
    
    # Clean username (remove @ if present)
    telegram = message.text.replace("@", "").strip()
    
    if not telegram:
        await message.answer(
            "❌ **Некорректный юзернейм**\n\n"
            "Пожалуйста, укажите корректный юзернейм Telegram:",
            reply_markup=agent_kb.cancel_operation(),
            parse_mode="Markdown"
        )
        return
    
    # Store telegram username and ask for additional info
    await state.update_data(telegram=telegram)
    await state.set_state(AgentStates.waiting_for_additional_info)

    await message.answer(
        "✏️ Укажите доп. инфу о модели:\n\n",
        reply_markup=agent_kb.cancel_operation(),
        parse_mode="Markdown"
    )

@router.message(AgentStates.waiting_for_additional_info)
async def receive_additional_info(message: Message, state: FSMContext):
    """Handle additional info input (optional)"""
    if not await is_agent(message):
        await message.answer("❌ Доступ запрещён.")
        return

    text = (message.text or '').strip()
    lowered = text.lower()
    additional_info = '' if lowered in {'-', '—', 'нет', 'no', 'none'} else text

    await state.update_data(additional_info=additional_info)
    await state.set_state(AgentStates.confirming_submission)

    data = await state.get_data()

    type_ru = TYPE_LABELS_RU.get(data.get('model_type','Online'), data.get('model_type','Online'))
    await message.answer(
        f"📋 **Подтвердить отправку модели**\n\n"
        f"**Партнёр:** {data['sub_partner_name']}\n"
        f"**Тип:** {type_ru}\n"
        f"**Имя:** {data['name']}\n"
        f"**Возраст:** {data['age']}\n"
        f"**Telegram:** @{data['telegram']}\n"
        f"**Доп. инфа:** {additional_info or '—'}\n\n"
        "✅ Просмотрите информацию и подтвердите:",
        reply_markup=agent_kb.confirm_model_submission(),
        parse_mode="Markdown"
    )

@router.callback_query(F.data == "agent_confirm_submit")
async def confirm_submission(callback: CallbackQuery, state: FSMContext):
    """Confirm and submit the model application"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    data = await state.get_data()
    agent_id = callback.from_user.id
    
    # Add model to database
    model_id = await db.add_model(
        agent_id=agent_id,
        partner_id=data['partner_id'],
        photo=data['photo'],
        name=data['name'],
        age=data['age'],
        telegram=data['telegram'],
        additional_info=data.get('additional_info', ''),
        model_type=data.get('model_type','Online'),
        sub_partner_name=data.get('sub_partner_name', '')
    )
    
    if model_id:
        # Create application for admin approval
        app_id = await db.create_application(model_id)
        
        if app_id:
            # Notify admins about new application
            type_ru = TYPE_LABELS_RU.get(data.get('model_type','Online'), data.get('model_type','Online'))
            admin_text = (
                "🆕 Новая заявка от агента\n\n"
                "📸 Фото\n"
                f"👩 Имя: {data['name']}\n"
                f"🎂 Возраст: {data['age']}\n"
                f"🏷️ Тип: {type_ru}\n"
                f"💬 Telegram: @{data['telegram']}\n"
                f"📝 Доп. инфа: {data.get('additional_info', '') or '—'}"
            )
            try:
                for admin_id in ADMIN_IDS:
                    if data.get('photo'):
                        await callback.bot.send_photo(
                            chat_id=admin_id,
                            photo=data['photo'],
                            caption=admin_text,
                            reply_markup=super_admin_kb.application_actions(app_id),
                            parse_mode="Markdown"
                        )
                    else:
                        await callback.bot.send_message(
                            chat_id=admin_id,
                            text=admin_text,
                            reply_markup=super_admin_kb.application_actions(app_id),
                            parse_mode="Markdown"
                        )
            except Exception as e:
                logger.warning(f"Failed to notify admins about app {app_id}: {e}")

            await callback.message.edit_text(
                "✅ **Модель успешно отправлена**\n\n"
                f"**ID модели:** {model_id}\n"
                f"**ID заявки:** {app_id}\n\n"
                "Заявка отправлена на рассмотрение администратору.",
                reply_markup=agent_kb.back_to_main(),
                parse_mode="Markdown"
            )
            logger.info(f"Model {model_id} submitted by agent {agent_id}")
        else:
            await callback.message.edit_text(
                "❌ **Отправка не удалась**\n\n"
                "Модель была добавлена, но создание приложения не удалось. Обратитесь к администратору.",
                reply_markup=agent_kb.back_to_main(),
                parse_mode="Markdown"
            )
    else:
        await callback.message.edit_text(
            "❌ **Отправка не удалась**\n\n"
            "Не удалось отправить модель. Повторите попытку позже.",
            reply_markup=agent_kb.back_to_main(),
            parse_mode="Markdown"
        )
    
    await state.clear()
    await callback.answer()

# Working Models handler
@router.callback_query(F.data == "agent_working_models")
async def show_working_models(callback: CallbackQuery):
    """
    Show all agent's models with status 'Работает' (Working).
    """
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    agent_id = callback.from_user.id
    
    # Get all models with status "Работает"
    all_models = await db.get_models_by_agent(agent_id)
    working_models = [model for model in all_models if model['status'] == MODEL_STATUSES[3]]  # "Работает"
    
    if not working_models:
        working_text = (
            "💼 **Работающие модели**\n\n"
            "❌ У вас нет работающих моделей.\n\n"
            "Модели появятся здесь после того, как партнёр установит их статус 'Работает'."
        )
        await safe_edit_message(
            callback,
            working_text,
            reply_markup=agent_kb.back_to_main(),
            remove_media=True
        )
        await callback.answer()
        return
    
    # Build the text with numbered list of working models
    working_text = f"💼 **Работающие модели**\n\n**Всего:** {len(working_models)}\n\n"
    
    # Number emojis for better visual
    number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
    
    for i, model in enumerate(working_models, 1):
        emoji = number_emojis[i-1] if i <= 10 else f"{i}."
        
        # Get partner info
        partner = await db.get_partner(model['partner_id'])
        partner_name = partner['name'] if partner else 'Неизвестно'
        
        # Format: Number Emoji + Name - Partner - Age - Status
        working_text += (
            f"{emoji} @**{model['telegram']}**\n"
            f"🤑 {partner_name}\n"
            f"💼 {model['status']}\n"
            f"📊 Смен: {model['shifts']}\n\n"
        )
    
    await safe_edit_message(
        callback,
        working_text,
        reply_markup=agent_kb.back_to_main(),
        remove_media=True
    )
    await callback.answer()

# Statistics handlers
@router.callback_query(F.data == "agent_statistics")
async def show_statistics(callback: CallbackQuery):
    """Show agent statistics - list of submitted models"""
    # Fix: safely handle Back button for text/photo/media messages
    # Remove old buttons to prevent inactive buttons
    # Ensure callback query is answered
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    agent_id = callback.from_user.id
    models = await db.get_models_by_agent(agent_id)
    
    if not models:
        stats_text = (
            "📊 **Ваша статистика**\n\n"
            "❌ Вы еще не отправили ни одной модели.\n\n"
            "Используйте «Добавить модель», чтобы отправить свою первую модель!"
        )
        await safe_edit_message(
            callback,
            stats_text,
            reply_markup=agent_kb.back_to_main(),
            remove_media=True  # Remove photos when going back to statistics
        )
        await callback.answer()
        return
    
    stats_text = (
        f"📊 **Ваша статистика**\n\n"
        f"**Общее количество моделей:** {len(models)}\n\n"
        "Нажмите на модель, чтобы увидеть подробности:"
    )
    
    await safe_edit_message(
        callback,
        stats_text,
        reply_markup=agent_kb.model_statistics(models),
        remove_media=True  # Remove photos when going back to statistics
    )
    await callback.answer()

@router.callback_query(F.data.startswith("agent_model_info_"))
async def show_model_info(callback: CallbackQuery):
    """Show detailed information about a specific model"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещен.")
        return
    
    model_id = int(callback.data.split("_")[3])
    model = await db.get_model(model_id)
    
    if not model:
        await callback.answer("❌ Модель не найдена.")
        return
    
    # Check if this model belongs to the agent
    if model['agent_id'] != callback.from_user.id:
        await callback.answer("❌ Доступ запрещен.")
        return
    
    # Use sub_partner_name from the model
    partner_name = model.get('sub_partner_name', '') or 'Неизвестен'
    
    # Create status emoji - UPDATED: Added rejected status
    status_emojis = {
        "На рассмотрении": "👀",
        "Собеседование назначено": "📅",
        "Работает": "🚀",
        "Слилась": "❌",
        "⛔ Отклонена администратором": "⛔"  # Rejected by Admin
    }
    status_emoji = status_emojis.get(model['status'], "❓")
    
    # Enhanced model details including Name, Telegram, Age, Partner, Status, Shifts Worked
    text = (
        f"📊 **Информация о модели**\n\n"
        f"**Партнёр:** {partner_name}\n"
        f"**Имя:** {model['name']}\n"
        f"**Возраст:** {model['age']}\n"
        f"**Telegram:** @{model['telegram']}\n"
        f"**Статус:** {status_emoji} {model['status']}\n"
        f"**Отработанные смены:** {model['shifts']}\n"
    )

    
    if model['status'] == "Dropped Out" and model['drop_reason']:
        text += f"**Причина слива:** {model['drop_reason']}\n"
    
    # Show the model photo if available
    if model['photo']:
        await callback.message.delete()
        await callback.message.answer_photo(
            photo=model['photo'],
            caption=text,
            reply_markup=agent_kb.model_info_actions(model_id),
            parse_mode="Markdown"
        )
    else:
        await callback.message.edit_text(
            text,
            reply_markup=agent_kb.model_info_actions(model_id),
            parse_mode="Markdown"
        )
    
    await callback.answer()

# Cancel operation handler
@router.callback_query(F.data == "agent_cancel")
async def cancel_operation(callback: CallbackQuery, state: FSMContext):
    """Cancel current operation"""
    if not await is_agent(callback):
        await callback.answer("❌ Доступ запрещён.")
        return
    
    await state.clear()
    
    await callback.message.edit_text(
        "❌ **Операция отменена**\n\n"
        "Возврат в главное меню.",
        reply_markup=agent_kb.main_menu(),
        parse_mode="Markdown"
    )
    await callback.answer()