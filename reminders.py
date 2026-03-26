import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv
from database import db_get_pending_reminders, db_mark_reminder_sent, db_get_setting

load_dotenv()


def send_reminder_email(task):
    sender = os.getenv("SENDER_EMAIL")
    api_key = os.getenv("SENDGRID_API_KEY")
    recipient = db_get_setting("reminder_email")

    if not recipient:
        print("No reminder email set by user.")
        return False

    if not api_key or not sender:
        print("SendGrid not configured.")
        return False

    due_str = (
        task["due_date"].strftime("%A, %B %d at %I:%M %p")
        if task["due_date"]
        else "No due date set"
    )

    priority_emoji = {
        "high": "🔴",
        "medium": "🟡",
        "low": "🟢"
    }.get(task["priority"], "⚪")

    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px;
                margin: auto; padding: 20px; border: 1px solid #e0e0e0;
                border-radius: 8px;">
        <h2 style="color: #4A90E2;">⏰ Task Reminder</h2>
        <hr/>
        <h3>{task['title']}</h3>
        {"<p>" + task['description'] + "</p>" if task.get('description') else ""}
        <p><strong>Due:</strong> {due_str}</p>
        <p><strong>Priority:</strong> {priority_emoji} {task['priority'].capitalize()}</p>
        <p><strong>Task ID:</strong> #{task['id']}</p>
        <p style="color:#999; font-size:13px;">Sent by your AI Task Manager.</p>
    </div>
    """

    message = Mail(
        from_email=sender,
        to_emails=recipient,
        subject=f"⏰ Reminder: {task['title']}",
        html_content=html_content,
    )

    try:
        sg = SendGridAPIClient(api_key)
        response = sg.send(message)
        print(f"Reminder sent for task #{task['id']} — {response.status_code}")
        return True
    except Exception as e:
        print(f"Failed to send reminder: {e}")
        return False


def check_and_send_reminders():
    tasks = db_get_pending_reminders()
    if not tasks:
        return 0

    sent = 0
    for task in tasks:
        success = send_reminder_email(task)
        if success:
            db_mark_reminder_sent(task["id"])
            sent += 1

    return sent