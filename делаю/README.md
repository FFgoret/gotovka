# 📱 Telegram Model Management Bot

A complete, production-ready Telegram bot built with **aiogram 3.x** and **SQLite** for managing models, applications, and partnerships with a three-role access system.

## 🚀 Features

### 🔹 **Multi-Role System**
- **Super Admin**: Full system management and oversight
- **Agent**: Submit model applications and view statistics  
- **Partner**: Manage models and update their statuses

### 🔹 **Core Functionality**
- Model application submission and approval workflow
- Status tracking through 5 distinct stages
- Photo upload and storage support
- Comprehensive statistics and reporting
- Interactive inline keyboard navigation
- Real-time status updates and notifications

### 🔹 **Technical Features**
- Async/await throughout for optimal performance
- SQLite database with comprehensive relationship management
- Modular architecture with clean separation of concerns
- FSM (Finite State Machine) for complex user interactions
- Comprehensive error handling and logging
- Production-ready configuration management

## 📊 **Model Status Flow**

```
1. Under Review → 2. Interview Scheduled → 3. Interview Passed → 4. Working
                                    ↓
                              5. Dropped Out
```

## 🏗️ **Project Structure**

```
project_root/
│
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies  
├── README.md              # This documentation
├── bot.log                # Runtime logs (created automatically)
├── bot_database.db        # SQLite database (created automatically)
│
├── bot/
│   ├── __init__.py
│   └── config.py          # Bot configuration and settings
│
├── database/
│   ├── __init__.py
│   └── db.py              # Database operations and models
│
├── handlers/
│   ├── __init__.py
│   ├── super_admin.py     # Super admin functionality
│   ├── agent.py           # Agent functionality  
│   └── partner.py         # Partner functionality
│
└── keyboards/
    ├── __init__.py
    ├── super_admin_kb.py   # Super admin keyboards
    ├── agent_kb.py         # Agent keyboards
    └── partner_kb.py       # Partner keyboards
```

## ⚙️ **Installation & Setup**

### **Step 1: Clone and Prepare Environment**

```bash
# Navigate to your project directory
cd /path/to/your/project

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### **Step 2: Install Dependencies**

```bash
pip install -r requirements.txt
```

### **Step 3: Bot Configuration**

1. **Create your bot** with [@BotFather](https://t.me/BotFather) on Telegram
2. **Copy the bot token** provided by BotFather
3. **Edit `bot/config.py`**:

```python
# Replace with your actual bot token from @BotFather
BOT_TOKEN = 'YOUR_BOT_TOKEN_HERE'

# Replace with your Telegram ID (you can get it from @userinfobot)
SUPER_ADMIN_ID = 123456789  # Your actual Telegram ID
```

### **Step 4: Run the Bot**

```bash
python main.py
```

You should see:
```
🤖 Model Management Bot
==================================================
Starting application...
```

## 👤 **User Roles & Capabilities**

### 🔑 **Super Admin**
**Commands**: `/admin`, `/start`, `/help`

**Capabilities**:
- ✅ View all users (agents and partners)
- ✅ Manage applications (approve/reject model submissions)
- ✅ Add/remove agents and partners
- ✅ Edit partner information and descriptions
- ✅ View comprehensive bot statistics
- ✅ Full system oversight

**Workflow**:
1. Use `/admin` to access the admin panel
2. Review pending applications from agents
3. Approve or reject model submissions
4. Manage user roles and partner information
5. Monitor system statistics

### 👨‍💼 **Agent**
**Commands**: `/agent`, `/start`, `/help`

**Capabilities**:
- ✅ Submit new model applications
- ✅ Choose partner for each model
- ✅ Upload model photos and information
- ✅ View statistics of submitted models
- ✅ Track model status changes

**Workflow**:
1. Use `/agent` to access the agent panel
2. Click "Add Model" to start submission process
3. Select a partner from available list
4. Upload model photo
5. Enter model details (name, age, Telegram username)
6. Confirm and submit for admin approval
7. Check "Statistics" to view all your models and their statuses

### 🤝 **Partner**
**Commands**: `/partner`, `/start`, `/help`

**Capabilities**:
- ✅ View new applications approved by admin
- ✅ Manage models through status progression
- ✅ Update model statuses with reasons
- ✅ Edit working model shift counts
- ✅ Provide dropout reasons when needed

**Workflow**:
1. Use `/partner` to access partner panel
2. Check "New Applications" for admin-approved models
3. Progress models through statuses:
   - Under Review → Interview Scheduled
   - Interview Scheduled → Interview Passed (or Dropped Out)
   - Interview Passed → Working (or Dropped Out)
4. Manage working models in "Manage Models"
5. Update shift counts and handle status changes

## 🗃️ **Database Schema**

### **Tables**

#### **users**
- `id` - Primary key
- `tg_id` - Telegram user ID (unique)
- `role` - User role (super_admin, agent, partner)
- `created_at` - Timestamp

#### **partners** 
- `id` - Primary key
- `name` - Partner name
- `description` - Partner description (editable by admin)
- `tg_id` - Foreign key to users table
- `created_at` - Timestamp

#### **models**
- `id` - Primary key  
- `agent_id` - Foreign key to users (agent who submitted)
- `partner_id` - Foreign key to partners (assigned partner)
- `photo` - Photo file_id from Telegram
- `name` - Model name
- `age` - Model age
- `telegram` - Model's Telegram username
- `status` - Current status
- `shifts` - Number of shifts worked (default 0)
- `drop_reason` - Reason for dropping out (optional)
- `created_at` - Timestamp

#### **applications**
- `id` - Primary key
- `model_id` - Foreign key to models
- `status` - Application status (pending, approved, rejected)
- `created_at` - Timestamp
- `updated_at` - Last update timestamp

## 🔧 **Configuration Options**

Edit `bot/config.py` to customize:

```python
# Bot token from @BotFather
BOT_TOKEN = 'YOUR_BOT_TOKEN_HERE'

# Database file path
DATABASE_PATH = 'bot_database.db'

# Super admin Telegram ID
SUPER_ADMIN_ID = 123456789

# Available model statuses
MODEL_STATUSES = [
    "Under Review",
    "Interview Scheduled", 
    "Interview Passed",
    "Working",
    "Dropped Out"
]
```

## 📝 **Usage Examples**

### **Adding Your First Partner (Super Admin)**
1. Send `/admin` to the bot
2. Click "Add Partner"
3. Send the partner's Telegram ID
4. Send the partner's name
5. Send a description (or type 'skip')
6. Partner is created and can now use `/partner`

### **Submitting a Model (Agent)**
1. Send `/agent` to the bot
2. Click "Add Model"  
3. Select a partner from the list
4. Send a photo of the model
5. Send model name, age, and Telegram username
6. Confirm submission
7. Wait for admin approval

### **Managing Model Status (Partner)**
1. Send `/partner` to the bot
2. Navigate to appropriate status section
3. Click on a model to view details
4. Use action buttons to progress status
5. Provide reasons when dropping out models
6. Update shift counts for working models

## 🛠️ **Troubleshooting**

### **Common Issues**

**Bot doesn't respond to commands:**
- Check if BOT_TOKEN is correctly set in `bot/config.py`
- Ensure the bot is running without errors
- Verify you have the correct role assigned

**Database errors:**
- Check file permissions in the project directory
- Ensure SQLite is properly installed
- Check logs in `bot.log` for specific error details

**Role access issues:**
- Verify your Telegram ID matches SUPER_ADMIN_ID
- Ask admin to assign your role using "Add Agent/Partner"
- Use `/start` to check your current role status

### **Getting Your Telegram ID**
1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. Copy the ID number it provides
3. Use this number in configuration or when adding users

## 📊 **Monitoring & Logs**

The bot creates a `bot.log` file with detailed logging:

```bash
# View recent logs
tail -f bot.log

# Search for errors
grep ERROR bot.log

# View database operations
grep "Database" bot.log
```

## 🔒 **Security Considerations**

- Keep your `BOT_TOKEN` secret and never commit it to version control
- Regularly backup your `bot_database.db` file
- Monitor the `bot.log` for suspicious activities
- Only give admin access to trusted users
- Consider using environment variables for sensitive config

## 🚀 **Deployment**

### **For Production Deployment:**

1. **Use environment variables:**
```python
import os
BOT_TOKEN = os.getenv('BOT_TOKEN')
SUPER_ADMIN_ID = int(os.getenv('SUPER_ADMIN_ID'))
```

2. **Use a process manager like systemd or PM2**

3. **Set up log rotation**

4. **Regular database backups**

5. **Monitor resource usage**

## 📞 **Support**

If you encounter issues:

1. Check the troubleshooting section above
2. Review logs in `bot.log`
3. Ensure all dependencies are correctly installed
4. Verify configuration settings
5. Test with a fresh virtual environment if needed

---

**Built with ❤️ using aiogram 3.x and SQLite**

Ready to launch your model management system! 🚀