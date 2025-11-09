"""
Database module for Telegram bot.
Handles all SQLite database operations using aiosqlite.
"""

import aiosqlite
import logging
from typing import List, Dict, Optional, Any
from bot.config import DATABASE_PATH, MODEL_STATUSES, USER_ROLES, PARTNER_HIDDEN_STATUSES

logger = logging.getLogger(__name__)

class Database:
    """Database manager class for handling all SQLite operations."""
    
    def __init__(self, db_path: str = DATABASE_PATH):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
    
    async def init_db(self) -> None:
        """Initialize database and create all required tables."""
        async with aiosqlite.connect(self.db_path) as db:
            # Create users table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tg_id INTEGER UNIQUE NOT NULL,
                    role TEXT NOT NULL DEFAULT 'user',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create partners table (allow multiple rows per tg_id)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS partners (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    tg_id INTEGER NOT NULL,
                    partner_type TEXT NOT NULL DEFAULT 'Online',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (tg_id) REFERENCES users (tg_id)
                )
            """)
            # Index for fast lookups by owner tg_id
            await db.execute("CREATE INDEX IF NOT EXISTS idx_partners_tg_id ON partners (tg_id)")
            
            # Create models table (partner_id references users.tg_id)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS models (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER NOT NULL,
                    partner_id INTEGER NOT NULL,
                    photo TEXT NOT NULL,
                    name TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    telegram TEXT NOT NULL,
                    additional_info TEXT DEFAULT '',
                    model_type TEXT NOT NULL DEFAULT 'Online',
                    status TEXT DEFAULT 'На рассмотрении',
                    shifts INTEGER DEFAULT 0,
                    drop_reason TEXT DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES users (tg_id),
                    FOREIGN KEY (partner_id) REFERENCES users (tg_id)
                )
            """)

            # Migration: ensure additional_info column exists on existing databases
            try:
                await db.execute("ALTER TABLE models ADD COLUMN additional_info TEXT DEFAULT ''")
            except Exception:
                pass

            # Migration: add partner_type to partners if missing
            try:
                await db.execute("ALTER TABLE partners ADD COLUMN partner_type TEXT DEFAULT 'Online'")
            except Exception:
                pass

            # Migration: add model_type to models if missing
            try:
                await db.execute("ALTER TABLE models ADD COLUMN model_type TEXT DEFAULT 'Online'")
            except Exception:
                pass

            # Migration: add sub_partner_name to models if missing
            try:
                await db.execute("ALTER TABLE models ADD COLUMN sub_partner_name TEXT DEFAULT ''")
            except Exception:
                pass
            
            # Create applications table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending_admin',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (model_id) REFERENCES models (id)
                )
            """)

            # Create operators table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS operators (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER,
                    age TEXT,
                    english_level TEXT,
                    pc_config TEXT,
                    experience TEXT,
                    telegram_username TEXT,
                    available TEXT,
                    status TEXT DEFAULT 'На рассмотрении',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (agent_id) REFERENCES users (tg_id)
                )
            """)
            
            # Create agent_applications table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS agent_applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tg_id INTEGER NOT NULL,
                    username TEXT DEFAULT '',
                    age INTEGER DEFAULT 0,
                    found_us TEXT DEFAULT '',
                    status TEXT DEFAULT 'pending',
                    invited_by INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create info table for storing the latest info post (single row with id=1)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS info (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    photo_id TEXT,
                    text TEXT NOT NULL DEFAULT '',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Migration: remove UNIQUE on partners.tg_id and point models.partner_id to users.tg_id
            await self._migrate_multi_partner_support(db)

            await db.commit()
            logger.info("Database initialized successfully")
    
    # User management methods
    async def add_user(self, tg_id: int, role: str = 'user') -> bool:
        """
        Add a new user to the database.
        
        Args:
            tg_id: Telegram user ID
            role: User role (super_admin, agent, partner)
            
        Returns:
            bool: True if user was added successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT OR REPLACE INTO users (tg_id, role) VALUES (?, ?)",
                    (tg_id, role)
                )
                await db.commit()
                logger.info(f"Added user {tg_id} with role {role}")
                return True
        except Exception as e:
            logger.error(f"Error adding user: {e}")
            return False
    
    async def get_user(self, tg_id: int) -> Optional[Dict[str, Any]]:
        """
        Get user information by Telegram ID.
        
        Args:
            tg_id: Telegram user ID
            
        Returns:
            Dict with user data or None if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM users WHERE tg_id = ?", (tg_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
    
    async def get_users_by_role(self, role: str) -> List[Dict[str, Any]]:
        """
        Get all users with a specific role.
        
        Args:
            role: User role to filter by
            
        Returns:
            List of user dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM users WHERE role = ?", (role,)
            ) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def delete_user(self, tg_id: int) -> bool:
        """
        Delete a user from the database.
        
        Args:
            tg_id: Telegram user ID
            
        Returns:
            bool: True if user was deleted successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("DELETE FROM users WHERE tg_id = ?", (tg_id,))
                await db.commit()
                logger.info(f"Deleted user {tg_id}")
                return True
        except Exception as e:
            logger.error(f"Error deleting user: {e}")
            return False
    
    # Partner management methods
    async def get_partners_by_tg_id(self, tg_id: int) -> List[Dict[str, Any]]:
        """
        Get all partners linked to a Telegram user (owner tg_id).
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM partners WHERE tg_id = ? ORDER BY created_at DESC", (tg_id,)) as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    async def add_partner(self, tg_id: int, name: str, description: str = '', partner_type: str = 'Online') -> bool:
        """
        Add a new partner to the database.
        
        Args:
            tg_id: Telegram user ID
            name: Partner name
            description: Partner description
            partner_type: Partner type (Online/Offline)
            
        Returns:
            bool: True if partner was added successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # First add user with partner role
                await db.execute(
                    "INSERT OR REPLACE INTO users (tg_id, role) VALUES (?, ?)",
                    (tg_id, USER_ROLES["PARTNER"])
                )
                
                # Then add partner info
                await db.execute(
                    "INSERT OR REPLACE INTO partners (tg_id, name, description, partner_type) VALUES (?, ?, ?, ?)",
                    (tg_id, name, description, partner_type)
                )
                await db.commit()
                logger.info(f"Added partner {name} with tg_id {tg_id} type {partner_type}")
                return True
        except Exception as e:
            logger.error(f"Error adding partner: {e}")
            return False
    
    async def get_partners(self) -> List[Dict[str, Any]]:
        """
        Get all partners.
        
        Returns:
            List of partner dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM partners") as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_partner(self, tg_id: int) -> Optional[Dict[str, Any]]:
        """
        Backward-compat: get the first partner row for a Telegram ID.
        Prefer get_partners_by_tg_id() to retrieve all.
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM partners WHERE tg_id = ? ORDER BY created_at DESC LIMIT 1", (tg_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
    
    async def get_partner_by_id(self, partner_db_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific partner by their database ID (not tg_id).
        
        Args:
            partner_db_id: Partner's database ID (partners.id)
            
        Returns:
            Dict with partner data or None if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM partners WHERE id = ?", (partner_db_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
    
    async def update_partner_description(self, tg_id: int, description: str) -> bool:
        """
        Update partner description.
        
        Args:
            tg_id: Telegram user ID
            description: New description
            
        Returns:
            bool: True if updated successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE partners SET description = ? WHERE tg_id = ?",
                    (description, tg_id)
                )
                await db.commit()
                return True
        except Exception as e:
            logger.error(f"Error updating partner description: {e}")
            return False
    
    async def delete_partner(self, tg_id: int) -> bool:
        """
        Delete a partner and their user record.
        
        Args:
            tg_id: Telegram user ID
            
        Returns:
            bool: True if deleted successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("DELETE FROM partners WHERE tg_id = ?", (tg_id,))
                await db.execute("DELETE FROM users WHERE tg_id = ?", (tg_id,))
                await db.commit()
                logger.info(f"Deleted partner with tg_id {tg_id}")
                return True
        except Exception as e:
            logger.error(f"Error deleting partner: {e}")
            return False
    
    # Model management methods
    async def add_model(self, agent_id: int, partner_id: int, photo: str, 
                       name: str, age: int, telegram: str, additional_info: str = '', 
                       model_type: str = 'Online', sub_partner_name: str = '') -> Optional[int]:
        """
        Add a new model to the database.
        
        Args:
            agent_id: Telegram ID of the agent
            partner_id: Telegram ID of the partner
            photo: Photo file_id
            name: Model name
            age: Model age
            telegram: Model Telegram username
            additional_info: Additional information about the model
            model_type: Type of model (Online/Offline)
            sub_partner_name: Name of the specific sub-partner selected
            
        Returns:
            int: Model ID if added successfully, None otherwise
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """INSERT INTO models (agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, sub_partner_name)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, sub_partner_name)
                )
                model_id = cursor.lastrowid
                await db.commit()
                logger.info(f"Added model {name} with ID {model_id} for sub-partner {sub_partner_name}")
                return model_id
        except Exception as e:
            logger.error(f"Error adding model: {e}")
            return None
    
    async def get_models_by_agent(self, agent_id: int) -> List[Dict[str, Any]]:
        """
        Get all models added by a specific agent.
        
        Args:
            agent_id: Telegram ID of the agent
            
        Returns:
            List of model dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM models WHERE agent_id = ?", (agent_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_models_by_partner(self, partner_id: int) -> List[Dict[str, Any]]:
        """
        Get all models assigned to a specific partner.
        
        Args:
            partner_id: Telegram ID of the partner
            
        Returns:
            List of model dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM models WHERE partner_id = ?", (partner_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_approved_models_by_partner(self, partner_id: int) -> List[Dict[str, Any]]:
        """
        Get only approved models assigned to a specific partner.
        Excludes models with status "На рассмотрении" and "⛔ Отклонена администратором".
        
        Args:
            partner_id: Telegram ID of the partner
            
        Returns:
            List of approved model dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Get models that are NOT under review or rejected using config constants
            placeholders = ','.join(['?'] * len(PARTNER_HIDDEN_STATUSES))
            query = f"""SELECT * FROM models 
                       WHERE partner_id = ? 
                       AND status NOT IN ({placeholders})
                       ORDER BY created_at DESC"""
            params = [partner_id] + PARTNER_HIDDEN_STATUSES
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_models_by_status(self, status: str, partner_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get models by status, optionally filtered by partner.
        
        Args:
            status: Model status
            partner_id: Optional partner ID filter
            
        Returns:
            List of model dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            if partner_id:
                query = "SELECT * FROM models WHERE status = ? AND partner_id = ?"
                params = (status, partner_id)
            else:
                query = "SELECT * FROM models WHERE status = ?"
                params = (status,)
            
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def update_model_status(self, model_id: int, status: str, drop_reason: str = '') -> bool:
        """
        Update model status and optionally drop reason.
        
        Args:
            model_id: Model ID
            status: New status
            drop_reason: Reason for dropping (if status is "Dropped Out")
            
        Returns:
            bool: True if updated successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE models SET status = ?, drop_reason = ? WHERE id = ?",
                    (status, drop_reason, model_id)
                )
                await db.commit()
                logger.info(f"Updated model {model_id} status to {status}")
                return True
        except Exception as e:
            logger.error(f"Error updating model status: {e}")
            return False
    
    async def update_model_shifts(self, model_id: int, shifts: int) -> bool:
        """
        Update model shift count.
        
        Args:
            model_id: Model ID
            shifts: New shift count
            
        Returns:
            bool: True if updated successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE models SET shifts = ? WHERE id = ?",
                    (shifts, model_id)
                )
                await db.commit()
                logger.info(f"Updated model {model_id} shifts to {shifts}")
                return True
        except Exception as e:
            logger.error(f"Error updating model shifts: {e}")
            return False
    
    async def get_model(self, model_id: int) -> Optional[Dict[str, Any]]:
        """
        Get model by ID.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dict with model data or None if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM models WHERE id = ?", (model_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
    
    # Application management methods
    async def create_application(self, model_id: int) -> Optional[int]:
        """
        Create a new model application with pending_admin status.
        
        Args:
            model_id: Model ID
            
        Returns:
            int: Application ID if created successfully, None otherwise
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "INSERT INTO applications (model_id, status) VALUES (?, ?)",
                    (model_id, 'pending_admin')
                )
                app_id = cursor.lastrowid
                await db.commit()
                logger.info(f"Created application {app_id} for model {model_id} with pending_admin status")
                return app_id
        except Exception as e:
            logger.error(f"Error creating application: {e}")
            return None
    
    async def get_applications_by_status(self, status: str) -> List[Dict[str, Any]]:
        """
        Get applications by status.
        
        Args:
            status: Application status (pending, approved, rejected)
            
        Returns:
            List of application dictionaries with model data
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT a.*, m.* FROM applications a
                JOIN models m ON a.model_id = m.id
                WHERE a.status = ?
            """
            async with db.execute(query, (status,)) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def update_application_status(self, app_id: int, status: str) -> bool:
        """
        Update application status.
        
        Args:
            app_id: Application ID
            status: New status (approved, rejected)
            
        Returns:
            bool: True if updated successfully
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE applications SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (status, app_id)
                )
                await db.commit()
                logger.info(f"Updated application {app_id} status to {status}")
                return True
        except Exception as e:
            logger.error(f"Error updating application status: {e}")
            return False
    
    async def get_application_with_model_data(self, app_id: int) -> Optional[Dict[str, Any]]:
        """
        Get application with associated model data.
        
        Args:
            app_id: Application ID
            
        Returns:
            Dict with application and model data or None if not found
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT a.*, m.* FROM applications a
                JOIN models m ON a.model_id = m.id
                WHERE a.id = ?
            """
            async with db.execute(query, (app_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    return dict(zip(columns, row))
                return None
    
    async def get_models_with_approved_applications(self, partner_id: int) -> List[Dict[str, Any]]:
        """
        Get models with status 'Одобренна администратором' for a specific partner.
        These are new models approved by admin but not yet processed by partner.
        
        Args:
            partner_id: Telegram ID of the partner
            
        Returns:
            List of model dictionaries with status 'Одобренна администратором'
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT * FROM models
                WHERE partner_id = ? AND status = ?
                ORDER BY created_at DESC
            """
            async with db.execute(query, (partner_id, MODEL_STATUSES[6])) as cursor:  # "Одобренна администратором"
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_models_by_status_for_partner(self, partner_id: int, statuses: List[str]) -> List[Dict[str, Any]]:
        """
        Get models by status for a specific partner.
        
        Args:
            partner_id: Telegram ID of the partner
            statuses: List of model statuses to filter by
            
        Returns:
            List of model dictionaries with the specified statuses
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Build query with dynamic placeholders for the statuses
            placeholders = ','.join(['?'] * len(statuses))
            query = f"""
                SELECT * FROM models
                WHERE partner_id = ? AND status IN ({placeholders})
                ORDER BY created_at DESC
            """
            params = [partner_id] + statuses
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_agent_statistics(self) -> List[Dict[str, Any]]:
        """
        Get comprehensive statistics for all agents.
        
        Returns:
            List of agent dictionaries with statistics
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT 
                    u.tg_id,
                    COUNT(m.id) as total_models,
                    COUNT(CASE WHEN m.created_at >= datetime('now', '-7 days') THEN 1 END) as models_last_week,
                    COUNT(CASE WHEN m.created_at >= datetime('now', '-30 days') THEN 1 END) as models_last_month
                FROM users u
                LEFT JOIN models m ON u.tg_id = m.agent_id
                WHERE u.role = 'agent'
                GROUP BY u.tg_id
            """
            async with db.execute(query) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_partner_statistics(self) -> List[Dict[str, Any]]:
        """
        Get comprehensive statistics for all partners.
        
        Returns:
            List of partner dictionaries with statistics
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT 
                    p.tg_id,
                    p.name,
                    p.description,
                    COUNT(m.id) as total_models,
                    COUNT(CASE WHEN m.created_at >= datetime('now', '-7 days') THEN 1 END) as models_last_week,
                    COUNT(CASE WHEN m.created_at >= datetime('now', '-30 days') THEN 1 END) as models_last_month
                FROM partners p
                LEFT JOIN models m ON p.tg_id = m.partner_id
                GROUP BY p.tg_id, p.name, p.description
            """
            async with db.execute(query) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def get_all_models_with_details(self) -> List[Dict[str, Any]]:
        """
        Get all models with partner and agent details.
        
        Returns:
            List of model dictionaries with partner and agent info
        """
        async with aiosqlite.connect(self.db_path) as db:
            query = """
                SELECT 
                    m.*,
                    p.name as partner_name,
                    u.tg_id as agent_tg_id
                FROM models m
                LEFT JOIN partners p ON m.partner_id = p.id
                LEFT JOIN users u ON m.agent_id = u.tg_id
                ORDER BY m.created_at DESC
            """
            async with db.execute(query) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    async def search_models_by_telegram(self, partner_id: int, telegram_username: str) -> List[Dict[str, Any]]:
        """
        Search models by Telegram username for a specific partner.
        Only returns approved models (excludes under review and rejected models).
        
        Args:
            partner_id: Telegram ID of the partner
            telegram_username: Telegram username to search for
            
        Returns:
            List of matching approved model dictionaries
        """
        async with aiosqlite.connect(self.db_path) as db:
            # Build query with dynamic placeholders for hidden statuses
            placeholders = ','.join(['?'] * len(PARTNER_HIDDEN_STATUSES))
            query = f"""SELECT * FROM models 
                       WHERE partner_id = ? 
                       AND telegram LIKE ?
                       AND status NOT IN ({placeholders})
                       ORDER BY created_at DESC"""
            # Add wildcards for flexible search
            search_term = f"%{telegram_username.replace('@', '')}%"
            params = [partner_id, search_term] + PARTNER_HIDDEN_STATUSES
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                return [dict(zip(columns, row)) for row in rows]
    
    # Info (broadcast information) methods
    async def save_info(self, text: str, photo_id: Optional[str] = None) -> bool:
        """
        Save or update the latest info post (overwrites previous).
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Upsert single row with id=1
                await db.execute(
                    """
                    INSERT INTO info (id, photo_id, text, updated_at)
                    VALUES (1, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(id) DO UPDATE SET
                        photo_id=excluded.photo_id,
                        text=excluded.text,
                        updated_at=CURRENT_TIMESTAMP
                    """,
                    (photo_id, text)
                )
                await db.commit()
                logger.info("Saved latest info post")
                return True
        except Exception as e:
            logger.error(f"Error saving info: {e}")
            return False

    async def get_latest_info(self) -> Optional[Dict[str, Any]]:
        """
        Get the latest info post.
        Returns dict with keys: id, photo_id, text, updated_at; or None if not set.
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM info WHERE id = 1") as cursor:
                row = await cursor.fetchone()
                if not row:
                    return None
                columns = [d[0] for d in cursor.description]
                return dict(zip(columns, row))

    
    # Agent applications management methods
    async def create_agent_application(self, tg_id: int, username: str, age: int, found_us: str, invited_by: int = None) -> Optional[int]:
        """
        Create a new agent application with 'pending' status.
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """
                    INSERT INTO agent_applications (tg_id, username, age, found_us, status, invited_by)
                    VALUES (?, ?, ?, ?, 'pending', ?)
                    """,
                    (tg_id, username, age, found_us, invited_by)
                )
                app_id = cursor.lastrowid
                await db.commit()
                logger.info(f"Created agent application {app_id} for tg_id {tg_id}")
                return app_id
        except Exception as e:
            logger.error(f"Error creating agent application: {e}")
            return None

    async def get_agent_applications_by_status(self, status: str) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM agent_applications WHERE status = ? ORDER BY created_at DESC", (status,)) as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    async def get_agent_application_by_tg_id(self, tg_id: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM agent_applications WHERE tg_id = ? ORDER BY created_at DESC LIMIT 1", (tg_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [d[0] for d in cursor.description]
                    return dict(zip(columns, row))
                return None

    async def update_agent_application_status(self, tg_id: int, status: str) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("UPDATE agent_applications SET status = ?, created_at = created_at WHERE tg_id = ?", (status, tg_id))
                await db.commit()
                logger.info(f"Updated agent application for {tg_id} to {status}")
                return True
        except Exception as e:
            logger.error(f"Error updating agent application status: {e}")
            return False

    async def get_agent_applications_by_inviter(self, inviter_id: int, status: str = 'approved') -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM agent_applications WHERE invited_by = ? AND status = ? ORDER BY created_at DESC", (inviter_id, status)) as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    # Operator management methods
    async def add_operator(self, agent_id: int, age: str, english_level: str, pc_config: str,
                           experience: str, telegram_username: str, available: str) -> Optional[int]:
        """
        Add a new operator.

        Returns:
            int: Operator ID if added successfully, None otherwise
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """
                    INSERT INTO operators (agent_id, age, english_level, pc_config, experience, telegram_username, available)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (agent_id, age, english_level, pc_config, experience, telegram_username, available)
                )
                op_id = cursor.lastrowid
                await db.commit()
                logger.info(f"Added operator @{telegram_username} with ID {op_id}")
                return op_id
        except Exception as e:
            logger.error(f"Error adding operator: {e}")
            return None

    async def get_operators_by_agent(self, agent_id: int) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM operators WHERE agent_id = ? ORDER BY created_at DESC", (agent_id,)) as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    async def get_operators_by_status(self, status: str) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM operators WHERE status = ? ORDER BY created_at DESC", (status,)) as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    async def update_operator_status(self, operator_id: int, status: str) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("UPDATE operators SET status = ? WHERE id = ?", (status, operator_id))
                await db.commit()
                logger.info(f"Updated operator {operator_id} status to {status}")
                return True
        except Exception as e:
            logger.error(f"Error updating operator status: {e}")
            return False

    async def get_operator(self, operator_id: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM operators WHERE id = ?", (operator_id,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [d[0] for d in cursor.description]
                    return dict(zip(columns, row))
                return None

    async def get_all_operators(self) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT * FROM operators ORDER BY created_at DESC") as cursor:
                rows = await cursor.fetchall()
                columns = [d[0] for d in cursor.description]
                return [dict(zip(columns, r)) for r in rows]

    # Statistics methods
    async def get_statistics(self) -> Dict[str, int]:
        """
        Get comprehensive statistics for the bot.
        
        Returns:
            Dict with various statistics
        """
        async with aiosqlite.connect(self.db_path) as db:
            stats = {}
            
            # Count agents
            async with db.execute(
                "SELECT COUNT(*) FROM users WHERE role = ?", (USER_ROLES["AGENT"],)
            ) as cursor:
                stats['agents'] = (await cursor.fetchone())[0]
            
            # Count partners
            async with db.execute("SELECT COUNT(*) FROM partners") as cursor:
                stats['partners'] = (await cursor.fetchone())[0]
            
            # Count models
            async with db.execute("SELECT COUNT(*) FROM models") as cursor:
                stats['models'] = (await cursor.fetchone())[0]
            
            # Count applications
            async with db.execute("SELECT COUNT(*) FROM applications") as cursor:
                stats['total_applications'] = (await cursor.fetchone())[0]
            
            # Count pending applications (pending_admin status)
            async with db.execute(
                "SELECT COUNT(*) FROM applications WHERE status = ?", ('pending_admin',)
            ) as cursor:
                stats['pending_applications'] = (await cursor.fetchone())[0]
            
            return stats

    async def _migrate_multi_partner_support(self, db: aiosqlite.Connection) -> None:
        """
        Migration to allow multiple partners per tg_id:
        - Drop UNIQUE on partners.tg_id by table-rebuild.
        - Make models.partner_id reference users(tg_id) instead of partners(tg_id).
        Safe and idempotent.
        """
        try:
            # Detect if partners.tg_id has a UNIQUE index (autoindex) -> needs migration
            need_partners_mig = False
            async with db.execute("PRAGMA index_list('partners')") as cur:
                idx_rows = await cur.fetchall()
                for _, name, unique, *_ in idx_rows:
                    if unique:
                        # Check columns of this index
                        async with db.execute(f"PRAGMA index_info('{name}')") as icur:
                            cols = await icur.fetchall()
                            colnames = [c[2] for c in cols]
                            if colnames == ['tg_id']:
                                need_partners_mig = True
                                break
            # Detect if models.partner_id still references partners table
            need_models_mig = False
            async with db.execute("PRAGMA foreign_key_list('models')") as fcur:
                fk_rows = await fcur.fetchall()
                for fk in fk_rows:
                    # PRAGMA foreign_key_list columns: id, seq, table, from, to, on_update, on_delete, match
                    if len(fk) >= 5:
                        ref_table = fk[2]
                        from_col = fk[3]
                        to_col = fk[4]
                        if ref_table == 'partners' and from_col == 'partner_id' and to_col == 'tg_id':
                            need_models_mig = True
                            break
            if not need_partners_mig and not need_models_mig:
                return
            # Execute migration inside a transaction
            await db.execute("PRAGMA foreign_keys=OFF")
            await db.execute("BEGIN TRANSACTION")
            if need_partners_mig:
                await db.execute("""
                    CREATE TABLE partners_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        description TEXT DEFAULT '',
                        tg_id INTEGER NOT NULL,
                        partner_type TEXT NOT NULL DEFAULT 'Online',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (tg_id) REFERENCES users (tg_id)
                    )
                """)
                await db.execute(
                    "INSERT INTO partners_new (id, name, description, tg_id, partner_type, created_at) "
                    "SELECT id, name, description, tg_id, partner_type, created_at FROM partners"
                )
                await db.execute("DROP TABLE partners")
                await db.execute("ALTER TABLE partners_new RENAME TO partners")
                await db.execute("CREATE INDEX IF NOT EXISTS idx_partners_tg_id ON partners (tg_id)")
            if need_models_mig:
                await db.execute("""
                    CREATE TABLE models_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        agent_id INTEGER NOT NULL,
                        partner_id INTEGER NOT NULL,
                        photo TEXT NOT NULL,
                        name TEXT NOT NULL,
                        age INTEGER NOT NULL,
                        telegram TEXT NOT NULL,
                        additional_info TEXT DEFAULT '',
                        model_type TEXT NOT NULL DEFAULT 'Online',
                        status TEXT DEFAULT 'На рассмотрении',
                        shifts INTEGER DEFAULT 0,
                        drop_reason TEXT DEFAULT '',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (agent_id) REFERENCES users (tg_id),
                        FOREIGN KEY (partner_id) REFERENCES users (tg_id)
                    )
                """)
                await db.execute(
                    "INSERT INTO models_new (id, agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, status, shifts, drop_reason, created_at) "
                    "SELECT id, agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, status, shifts, drop_reason, created_at FROM models"
                )
                await db.execute("DROP TABLE models")
                await db.execute("ALTER TABLE models_new RENAME TO models")
            await db.execute("COMMIT")
        finally:
            await db.execute("PRAGMA foreign_keys=ON")

# Global database instance
db = Database()
