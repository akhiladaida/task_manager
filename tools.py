import dateparser
from database import (
    db_add_task,
    db_list_tasks,
    db_complete_task,
    db_delete_task,
    db_update_priority,
    db_set_reminder,
)


def parse_datetime(date_str):
    if not date_str:
        return None
    parsed = dateparser.parse(
        date_str,
        settings={
            "PREFER_DATES_FROM": "future",
            "RETURN_AS_TIMEZONE_AWARE": False,
        },
    )
    return parsed
def tool_add_task(title, description=None, due_date=None, priority="medium", reminder=None):
    due_dt = parse_datetime(due_date) if due_date else None
    reminder_dt = parse_datetime(reminder) if reminder else None

    if due_dt and not reminder_dt:
        reminder_dt = due_dt

    task_id = db_add_task(
        title=title,
        description=description,
        due_date=due_dt,
        priority=priority,
        reminder_at=reminder_dt,
    )

    parts = [f"Task added! ID: #{task_id} — {title}"]
    if due_dt:
        parts.append(f"Due: {due_dt.strftime('%A, %B %d at %I:%M %p')}")
    if reminder_dt:
        parts.append(f"Reminder set for: {reminder_dt.strftime('%A, %B %d at %I:%M %p')}")
    parts.append(f"Priority: {priority.capitalize()}")
    return "\n".join(parts)


def tool_list_tasks(filter_by="all"):
    tasks = db_list_tasks(filter_by)
    if not tasks:
        return "No tasks found."

    priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
    lines = [f"Tasks ({filter_by}):\n"]
    for t in tasks:
        emoji = priority_emoji.get(t["priority"], "⚪")
        due = t["due_date"].strftime("%b %d, %I:%M %p") if t["due_date"] else "No due date"
        reminder = (
            f" | 🔔 {t['reminder_at'].strftime('%b %d, %I:%M %p')}"
            if t["reminder_at"] and not t["reminder_sent"]
            else ""
        )
        lines.append(f"{emoji} #{t['id']} {t['title']} — Due: {due}{reminder}")

    return "\n".join(lines)


def tool_complete_task(task_id):
    title = db_complete_task(task_id)
    if title:
        return f"Completed: {title} (#{task_id})"
    return f"Task #{task_id} not found."


def tool_delete_task(task_id):
    title = db_delete_task(task_id)
    if title:
        return f"Deleted: {title} (#{task_id})"
    return f"Task #{task_id} not found."


def tool_update_priority(task_id, priority):
    title = db_update_priority(task_id, priority)
    priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
    emoji = priority_emoji.get(priority, "⚪")
    if title:
        return f"{emoji} Priority updated: {title} (#{task_id}) → {priority.capitalize()}"
    return f"Task #{task_id} not found."


def tool_set_reminder(task_id, reminder_time):
    reminder_dt = parse_datetime(reminder_time)
    if not reminder_dt:
        return f"Could not understand reminder time: '{reminder_time}'. Try 'tomorrow 9am' or 'Friday 5pm'."
    title = db_set_reminder(task_id, reminder_dt)
    if title:
        return f"Reminder set for {title} (#{task_id}) at {reminder_dt.strftime('%A, %B %d at %I:%M %p')}"
    return f"Task #{task_id} not found."


def dispatch_tool(tool_name, tool_input):
    if tool_name == "add_task":
        return tool_add_task(**tool_input)
    elif tool_name == "list_tasks":
        return tool_list_tasks(**tool_input)
    elif tool_name == "complete_task":
        return tool_complete_task(**tool_input)
    elif tool_name == "delete_task":
        return tool_delete_task(**tool_input)
    elif tool_name == "update_priority":
        return tool_update_priority(**tool_input)
    elif tool_name == "set_reminder":
        return tool_set_reminder(**tool_input)
    else:
        return f"Unknown tool: {tool_name}"