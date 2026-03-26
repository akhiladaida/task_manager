# AI Task Manager

I built this because I kept forgetting tasks and missing deadlines. Instead of yet another todo app where you click buttons and fill out forms, I wanted something I could just *talk to*.

So I built a task manager where you type things like:

```
"Remind me to call mom Friday at 5pm"
"Add urgent task to review the report by tomorrow morning"
"Show me everything that's overdue"
```

...and it actually handles it. Saves the task, figures out the date, sets a reminder, and sends you a real email when the time comes.

---

## What it does

- You type tasks in plain English and it understands you
- Dates like "Friday 5pm" or "next Monday morning" just work
- It picks up on urgency — words like "ASAP" or "urgent" automatically set high priority
- Sends real email reminders via SendGrid (not just notifications — actual emails)
- Background scheduler checks for due reminders every 60 seconds
- Simple dashboard where you can see, complete and delete tasks visually

---

## Built with

- Claude AI (Anthropic) — the brain that understands your messages
- Streamlit — the web interface
- PostgreSQL — stores all the tasks
- SendGrid — sends the reminder emails
- Python 3.11

---

## Project files

```
task_manager/
├── app.py          → the Streamlit UI, run this to start
├── agent.py        → Claude agent and tool definitions
├── tools.py        → the 6 things the agent can do (add, list, complete, delete, reprioritize, remind)
├── database.py     → all the PostgreSQL queries
├── reminders.py    → email sending logic
├── setup_db.py     → run this once to create the database
├── requirements.txt
└── .env            → your keys and config, don't commit this
```

---

## Getting it running

**1. Clone and set up a virtual environment**

```bash
git clone https://github.com/yourusername/task-manager.git
cd task-manager
python -m venv venv
venv\Scripts\activate
```

**2. Install dependencies**

```bash
pip install -r requirements.txt
```

**3. Create a `.env` file**

```env
ANTHROPIC_API_KEY=sk-ant-...
DB_HOST=localhost
DB_PORT=5432
DB_NAME=taskmanager
DB_USER=postgres
DB_PASSWORD=yourpassword
SENDGRID_API_KEY=SG....
SENDER_EMAIL=you@youremail.com
```

You'll need:
- An Anthropic API key from https://console.anthropic.com
- A free SendGrid account from https://app.sendgrid.com (100 emails/day free)
- For SendGrid you also need to verify the sender email under Settings → Sender Authentication

**4. Create the database**

```bash
python setup_db.py
```

**5. Run it**

```bash
streamlit run app.py
```

Go to http://localhost:8501

---

## How reminders work

When you add a task with a due date, a reminder automatically gets set for that time. You can also set a custom time — "remind me an hour before" works fine.

Type your email in the sidebar of the app. The background thread checks every 60 seconds for any due reminders and sends the email automatically. Once sent it won't send again, so no duplicate emails.

---

## If something breaks

| Problem | Fix |
|---|---|
| Can't connect to PostgreSQL | Make sure it's running in Windows Services |
| Wrong password error | Double check DB_PASSWORD in your .env |
| Anthropic auth error | Check your API key |
| SendGrid 403 | Your sender email probably isn't verified yet |
| Port 8501 busy | Run with `--server.port 8502` |
