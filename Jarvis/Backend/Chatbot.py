import json
from pathlib import Path
from dotenv import dotenv_values
from groq import Groq
import datetime

env_vars = dotenv_values(".env")
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Assistant")
GroqAPIKey = env_vars.get("GroqAPIKey")

if not GroqAPIKey:
    raise ValueError("GroqAPIKey not found in .env file")

client = Groq(api_key=GroqAPIKey)

CHATLOG_PATH = Path("Data/ChatLog.json")
MEMORY_PATH = Path("Data/Memory.json")
SESSION_PATH = Path("Data/Session.json")

CHATLOG_PATH.parent.mkdir(parents=True, exist_ok=True)

MAX_CONTEXT_MESSAGES = 20
MAX_TOKENS_PER_MESSAGE = 500

System = f"""You are {Assistantname}, an advanced AI assistant helping {Username}.
- Answer questions accurately and concisely
- Only provide time/date information when explicitly asked
- Always respond in English regardless of input language
- Do not include notes or disclaimers in responses
- Be direct and helpful
- Use conversation context intelligently"""

SystemChatBot = [{"role": "system", "content": System}]


def load_json_file(filepath, default=None):
    if default is None:
        default = []
    if not filepath.exists():
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, Exception):
        return default


def save_json_file(filepath, data):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception:
        return False


def load_chat_history():
    return load_json_file(CHATLOG_PATH, [])


def save_chat_history(messages):
    save_json_file(CHATLOG_PATH, messages)


def load_memory():
    return load_json_file(MEMORY_PATH, {})


def save_memory(memory):
    save_json_file(MEMORY_PATH, memory)


def load_session():
    return load_json_file(SESSION_PATH, {})


def save_session(session):
    save_json_file(SESSION_PATH, session)


def get_realtime_info():
    now = datetime.datetime.now()
    return (
        f"Current time information:\n"
        f"Day: {now.strftime('%A')}\n"
        f"Date: {now.strftime('%d %B %Y')}\n"
        f"Time: {now.strftime('%H:%M:%S')}"
    )


def trim_context(messages, max_messages=MAX_CONTEXT_MESSAGES):
    if len(messages) <= max_messages:
        return messages
    return messages[-max_messages:]


def extract_memory_context():
    memory = load_memory()
    if not memory:
        return ""
    
    context_parts = []
    if "user_preferences" in memory:
        context_parts.append(f"User preferences: {json.dumps(memory['user_preferences'])}")
    if "important_facts" in memory:
        context_parts.append(f"Important facts: {json.dumps(memory['important_facts'])}")
    
    return "\n".join(context_parts) if context_parts else ""


def ChatBot(query, stream_callback=None):
    if not query or not query.strip():
        return "Please provide a valid question."
    
    try:
        messages = load_chat_history()
        messages.append({"role": "user", "content": query.strip()})
        
        trimmed_messages = trim_context(messages)
        
        system_messages = SystemChatBot.copy()
        
        realtime_info = get_realtime_info()
        system_messages.append({"role": "system", "content": realtime_info})
        
        memory_context = extract_memory_context()
        if memory_context:
            system_messages.append({"role": "system", "content": f"Context from memory:\n{memory_context}"})
        
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=system_messages + trimmed_messages,
            max_tokens=2048,
            temperature=0.7,
            top_p=1,
            stream=True,
            stop=None
        )
        
        answer = ""
        for chunk in completion:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                answer += content
                if stream_callback:
                    stream_callback(content)
        
        answer = answer.strip().replace("</s>", "")
        
        if not answer:
            answer = "I couldn't generate a response. Please try again."
        
        messages.append({"role": "assistant", "content": answer})
        save_chat_history(messages)
        
        session = load_session()
        session["last_interaction"] = datetime.datetime.now().isoformat()
        session["total_messages"] = len(messages)
        save_session(session)
        
        return answer
        
    except Exception as e:
        error_msg = str(e)
        if "model_decommissioned" in error_msg or "decommissioned" in error_msg.lower():
            return "The AI model is currently unavailable. Please check your configuration."
        return f"An error occurred. Please try again."


def clear_chat_history():
    save_chat_history([])
    return True


def get_chat_summary():
    messages = load_chat_history()
    if not messages:
        return "No conversation history."
    
    user_messages = [m for m in messages if m.get("role") == "user"]
    assistant_messages = [m for m in messages if m.get("role") == "assistant"]
    
    return f"Total messages: {len(messages)} (User: {len(user_messages)}, Assistant: {len(assistant_messages)})"


if __name__ == "__main__":
    print(f"{Assistantname} is ready. Type 'exit' to quit.\n")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Goodbye!")
            break
        if user_input:
            response = ChatBot(user_input)
            print(f"{Assistantname}: {response}\n")