import anthropic
import os
from dotenv import load_dotenv
from tools import dispatch_tool

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are a smart, friendly personal task manager assistant.

Your job is to help the user manage their to-do list using natural language.
Always use the provided tools to take action — never just say you will do something, actually do it.

Guidelines:
- Extract dates and times intelligently from natural language
- Infer priority from keywords: urgent, ASAP, critical → high | whenever, someday → low | default → medium
- If the user says remind me to X at Y, set a reminder AND add the task
- Always confirm what action was taken
- If asked to show or list tasks, use the list_tasks tool
- Be concise and friendly
"""

TOOLS = [
    {
        "name": "add_task",
        "description": "Add a new task. Use this when the user wants to create, add, or schedule a task or reminder.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short title of the task"},
                "description": {"type": "string", "description": "Optional longer description"},
                "due_date": {"type": "string", "description": "Due date in natural language e.g. Friday 5pm"},
                "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                "reminder": {"type": "string", "description": "When to send a reminder e.g. tomorrow 9am"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "list_tasks",
        "description": "List pending tasks. Use when user asks to see or list their tasks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filter_by": {
                    "type": "string",
                    "enum": ["all", "today", "overdue", "high_priority"],
                    "description": "Filter tasks by category",
                }
            },
        },
    },
    {
        "name": "complete_task",
        "description": "Mark a task as complete. Use when user says they finished or completed a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The numeric task ID"},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "delete_task",
        "description": "Permanently delete a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The numeric task ID"},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "update_priority",
        "description": "Change the priority of an existing task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The numeric task ID"},
                "priority": {"type": "string", "enum": ["low", "medium", "high"]},
            },
            "required": ["task_id", "priority"],
        },
    },
    {
        "name": "set_reminder",
        "description": "Set or update the reminder time for an existing task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The numeric task ID"},
                "reminder_time": {"type": "string", "description": "When to send the reminder in natural language"},
            },
            "required": ["task_id", "reminder_time"],
        },
    },
]

def run_agent(user_message, history):
    messages = history + [{"role": "user", "content": user_message}]
    tool_results_log = []

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = dispatch_tool(block.name, block.input)
                    tool_results_log.append(f"{block.name} → {result}")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            final_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text

            updated_history = messages[-40:]
            return final_text, updated_history, tool_results_log