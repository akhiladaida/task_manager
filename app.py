import streamlit as st
import pandas as pd
import threading
import time
from datetime import datetime

from database import init_db, db_get_all_tasks, db_complete_task, db_delete_task, db_get_setting, db_save_setting
from agent import run_agent
from reminders import check_and_send_reminders

st.set_page_config(
    page_title="AI Task Manager",
    page_icon="✅",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

def reminder_loop():
    while True:
        try:
            sent = check_and_send_reminders()
            if sent:
                print(f"Sent {sent} reminder(s)")
        except Exception as e:
            print(f"Reminder check error: {e}")
        time.sleep(60)

if "reminder_thread_started" not in st.session_state:
    t = threading.Thread(target=reminder_loop, daemon=True)
    t.start()
    st.session_state.reminder_thread_started = True

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "agent_history" not in st.session_state:
    st.session_state.agent_history = []
with st.sidebar:
    st.markdown("## ✅ AI Task Manager")
    st.markdown("---")

    st.markdown("### 📧 Reminder Email")
    current_email = db_get_setting("reminder_email") or ""
    new_email = st.text_input("Your email for reminders", value=current_email)
    if st.button("💾 Save Email", use_container_width=True):
        db_save_setting("reminder_email", new_email)
        st.success("Email saved!")

    st.markdown("---")

    st.markdown("### 💬 Quick Actions")
    if st.button("📋 Show all tasks", use_container_width=True):
        st.session_state.prefill = "Show me all my tasks"
    if st.button("🔴 High priority tasks", use_container_width=True):
        st.session_state.prefill = "Show me all high priority tasks"
    if st.button("📅 Today's tasks", use_container_width=True):
        st.session_state.prefill = "What tasks are due today?"
    if st.button("⚠️ Overdue tasks", use_container_width=True):
        st.session_state.prefill = "Show me overdue tasks"

    st.markdown("---")

    st.markdown("### 🔔 Reminders")
    if st.button("🔄 Check reminders now", use_container_width=True):
        sent = check_and_send_reminders()
        if sent:
            st.success(f"Sent {sent} reminder(s)!")
        else:
            st.info("No pending reminders.")

    st.markdown("---")

    if st.button("🧹 Clear chat history", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.agent_history = []
        st.rerun()
st.markdown("## ✅ AI Task Manager")
st.markdown("Manage your tasks with natural language. Just type what you need!")
st.markdown("---")

tasks = db_get_all_tasks()
total    = len(tasks)
pending  = sum(1 for t in tasks if not t["completed"])
high_pri = sum(1 for t in tasks if not t["completed"] and t["priority"] == "high")
overdue  = sum(1 for t in tasks if not t["completed"] and t["due_date"] and t["due_date"] < datetime.now())
done     = sum(1 for t in tasks if t["completed"])

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric("📋 Pending", pending)
with c2:
    st.metric("🔴 High Priority", high_pri)
with c3:
    st.metric("⚠️ Overdue", overdue)
with c4:
    st.metric("✅ Completed", done)


tab1, tab2 = st.tabs(["💬 Chat Agent", "📊 Task Dashboard"])

st.markdown("---")


with tab1:
    chat_container = st.container()

    with chat_container:
        if not st.session_state.chat_history:
            st.markdown("""
            > 👋 Hi! I'm your AI Task Manager.
            > Try typing something like:
            > - *Remind me to call mom Friday at 5pm*
            > - *Add urgent task to review report by tomorrow*
            > - *Show me all my tasks*
            """)

        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                with st.chat_message("user"):
                    st.markdown(msg["content"])
            elif msg["role"] == "assistant":
                with st.chat_message("assistant"):
                    st.markdown(msg["content"])
            elif msg["role"] == "tools":
                with st.expander("🔧 Tools used"):
                    for log in msg["content"]:
                        st.markdown(f"`{log}`")

    prefill_val = st.session_state.pop("prefill", "")
    user_input = st.chat_input("Type your task or command...")

    if prefill_val and not user_input:
        user_input = prefill_val

    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        with st.spinner("🤖 Thinking..."):
            reply, updated_history, tool_logs = run_agent(
                user_input, st.session_state.agent_history
            )

        st.session_state.agent_history = updated_history
        st.session_state.chat_history.append({"role": "assistant", "content": reply})

        if tool_logs:
            st.session_state.chat_history.append({"role": "tools", "content": tool_logs})

        st.rerun()


with tab2:
    col_left, col_right = st.columns([3, 1])
    with col_left:
        st.markdown("### 📋 All Tasks")
    with col_right:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    tasks = db_get_all_tasks()

    if not tasks:
        st.info("No tasks yet. Go to the Chat tab and add some!")
    else:
        f1, f2 = st.columns(2)
        with f1:
            status_filter = st.selectbox("Status", ["All", "Pending", "Completed"])
        with f2:
            priority_filter = st.selectbox("Priority", ["All", "High", "Medium", "Low"])

        filtered = tasks
        if status_filter == "Pending":
            filtered = [t for t in filtered if not t["completed"]]
        elif status_filter == "Completed":
            filtered = [t for t in filtered if t["completed"]]
        if priority_filter != "All":
            filtered = [t for t in filtered if t["priority"] == priority_filter.lower()]

        for task in filtered:
            is_done = task["completed"]
            is_overdue = (
                not is_done
                and task["due_date"]
                and task["due_date"] < datetime.now()
            )

            due_str = (
                task["due_date"].strftime("%b %d, %I:%M %p")
                if task["due_date"] else "No due date"
            )

            priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
            emoji = priority_emoji.get(task["priority"], "⚪")
            overdue_label = " ⚠️ OVERDUE" if is_overdue else ""
            title_display = f"~~#{task['id']} {task['title']}~~" if is_done else f"{emoji} #{task['id']} {task['title']}{overdue_label}"

            st.markdown(f"**{title_display}**  \n📅 {due_str} | ⚡ {task['priority'].capitalize()}")

            if not is_done:
                b1, b2, b3 = st.columns([1, 1, 6])
                with b1:
                    if st.button("✅", key=f"done_{task['id']}", help="Mark complete"):
                        db_complete_task(task["id"])
                        st.rerun()
                with b2:
                    if st.button("🗑️", key=f"del_{task['id']}", help="Delete task"):
                        db_delete_task(task["id"])
                        st.rerun()

            st.markdown("---")

        st.markdown("### 📊 Summary Table")
        df = pd.DataFrame(tasks)
        df = df[["id", "title", "priority", "due_date", "reminder_at", "reminder_sent", "completed", "created_at"]]
        df.columns = ["ID", "Title", "Priority", "Due Date", "Reminder", "Reminder Sent", "Done", "Created"]
        st.dataframe(df, use_container_width=True, hide_index=True)