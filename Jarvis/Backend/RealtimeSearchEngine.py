import json
import datetime
from pathlib import Path
from dotenv import dotenv_values
from groq import Groq
from googlesearch import search
import time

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

MAX_CONTEXT_MESSAGES = 15
SEARCH_RETRY_ATTEMPTS = 3
SEARCH_RETRY_DELAY = 2

System = f"""You are {Assistantname}, an advanced AI assistant with real-time internet information helping {Username}.
- Answer questions professionally using proper grammar, punctuation, and structure
- Use the provided search results to give accurate, up-to-date answers
- Synthesize information from multiple sources when available
- Be concise and direct
- Always respond in English
- Cite sources when providing factual information from search results"""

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


def GoogleSearch(query, num_results=5):
    for attempt in range(SEARCH_RETRY_ATTEMPTS):
        try:
            results = list(search(query, advanced=True, num_results=num_results))
            if not results:
                return None
            
            search_data = []
            for idx, result in enumerate(results, 1):
                title = getattr(result, 'title', 'No title')
                description = getattr(result, 'description', 'No description')
                url = getattr(result, 'url', '')
                
                search_data.append({
                    "position": idx,
                    "title": title,
                    "description": description,
                    "url": url
                })
            
            return search_data
            
        except Exception as e:
            if attempt < SEARCH_RETRY_ATTEMPTS - 1:
                time.sleep(SEARCH_RETRY_DELAY)
            else:
                return None
    
    return None


def format_search_results(search_data):
    if not search_data:
        return "No search results available."
    
    formatted = "Search Results:\n"
    for item in search_data:
        formatted += f"\n[{item['position']}] {item['title']}\n"
        formatted += f"{item['description']}\n"
    
    return formatted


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


def RealtimeSearchEngine(prompt, stream_callback=None):
    if not prompt or not prompt.strip():
        return "Please provide a valid query."
    
    prompt = prompt.strip()
    
    try:
        messages = load_chat_history()
        messages.append({"role": "user", "content": prompt})
        
        search_data = GoogleSearch(prompt)
        
        system_messages = SystemChatBot.copy()
        
        if search_data:
            search_context = format_search_results(search_data)
            system_messages.append({"role": "system", "content": search_context})
        else:
            system_messages.append({
                "role": "system", 
                "content": "Search results unavailable. Provide answer based on available knowledge."
            })
        
        realtime_info = get_realtime_info()
        system_messages.append({"role": "system", "content": realtime_info})
        
        memory_context = extract_memory_context()
        if memory_context:
            system_messages.append({"role": "system", "content": f"Context from memory:\n{memory_context}"})
        
        trimmed_messages = trim_context(messages)
        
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
        session["last_realtime_search"] = datetime.datetime.now().isoformat()
        session["total_searches"] = session.get("total_searches", 0) + 1
        save_session(session)
        
        return answer
        
    except Exception as e:
        error_msg = str(e)
        if "model_decommissioned" in error_msg or "decommissioned" in error_msg.lower():
            return "The AI model is currently unavailable. Please check your configuration."
        return "An error occurred while processing your query. Please try again."


if __name__ == "__main__":
    print(f"{Assistantname} with real-time search ready. Type 'exit' to quit.\n")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Goodbye!")
            break
        if user_input:
            response = RealtimeSearchEngine(user_input)
            print(f"{Assistantname}: {response}\n")