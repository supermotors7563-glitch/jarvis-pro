import json
from pathlib import Path
from dotenv import dotenv_values
from groq import Groq

env_vars = dotenv_values(".env")
GroqAPIKey = env_vars.get("GroqAPIKey")

if not GroqAPIKey:
    raise ValueError("GroqAPIKey not found in .env file")

client = Groq(api_key=GroqAPIKey)

VALID_FUNCTIONS = [
    "exit", "general", "realtime", "open", "close", "play",
    "system", "content", "google search", "youtube search", "reminder"
]

SYSTEM_PROMPT = """You are a decision-making model that classifies user queries into specific function calls.

Classification Rules:
- 'general (query)' - conversational questions, greetings, time/date requests, chitchat, incomplete queries
- 'realtime (query)' - queries requiring current information (news, weather, stock prices, current events, living people's status)
- 'open (name)' - open applications or websites (e.g., "open chrome", "open facebook")
- 'close (name)' - close applications or websites (e.g., "close chrome")
- 'play (song)' - play music on YouTube (e.g., "play Bohemian Rhapsody")
- 'system (command)' - system commands (volume up, volume down, mute, unmute)
- 'content (topic)' - generate written content (code, emails, letters, essays, applications)
- 'google search (topic)' - search Google for information
- 'youtube search (topic)' - search YouTube for videos
- 'reminder (datetime message)' - set reminders with date/time
- 'exit' - end conversation (bye, goodbye, exit, quit)

Output Format:
- Single task: "function argument"
- Multiple tasks: "function argument, function argument"
- Always include the argument after the function name
- Separate multiple tasks with commas

Examples:
Input: "how are you?"
Output: general how are you?

Input: "open chrome and firefox"
Output: open chrome, open firefox

Input: "what's the time and remind me of meeting at 5pm"
Output: general what's the time, reminder 5pm meeting

Input: "who is the current president of France"
Output: realtime who is the current president of France

Input: "write an email for sick leave"
Output: content write an email for sick leave

Input: "play despacito"
Output: play despacito

Input: "goodbye"
Output: exit

Input: "search for AI news on google"
Output: google search AI news

Now classify the user's input following these exact rules."""

EXAMPLES = [
    {"role": "user", "content": "how are you?"},
    {"role": "assistant", "content": "general how are you?"},
    {"role": "user", "content": "open chrome and firefox"},
    {"role": "assistant", "content": "open chrome, open firefox"},
    {"role": "user", "content": "what is today's date and remind me dancing performance on 5th at 11pm"},
    {"role": "assistant", "content": "general what is today's date, reminder 11pm 5th dancing performance"},
    {"role": "user", "content": "who is the current US president"},
    {"role": "assistant", "content": "realtime who is the current US president"},
    {"role": "user", "content": "play bohemian rhapsody and open spotify"},
    {"role": "assistant", "content": "play bohemian rhapsody, open spotify"},
    {"role": "user", "content": "write a professional email"},
    {"role": "assistant", "content": "content write a professional email"},
    {"role": "user", "content": "bye"},
    {"role": "assistant", "content": "exit"}
]


def FirstLayerDMM(prompt):
    if not prompt or not prompt.strip():
        return ["general hello"]
    
    prompt = prompt.strip()
    
    try:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(EXAMPLES)
        messages.append({"role": "user", "content": prompt})
        
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            max_tokens=256,
            temperature=0.2,
            top_p=0.9,
            stream=False,
            stop=None
        )
        
        response_text = completion.choices[0].message.content.strip()
        response_text = response_text.replace("\n", " ").strip()
        
        tasks = [task.strip() for task in response_text.split(",") if task.strip()]
        
        validated_tasks = []
        for task in tasks:
            task_lower = task.lower()
            matched = False
            for func in VALID_FUNCTIONS:
                if task_lower.startswith(func):
                    validated_tasks.append(task)
                    matched = True
                    break
            
            if not matched and task:
                validated_tasks.append(f"general {task}")
        
        if not validated_tasks:
            return [f"general {prompt}"]
        
        return validated_tasks
        
    except Exception as e:
        return [f"general {prompt}"]


if __name__ == "__main__":
    print("Decision-Making Model ready. Type 'exit' to quit.\n")
    while True:
        user_input = input(">>> ").strip()
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break
        if user_input:
            result = FirstLayerDMM(user_input)
            print(f"Decision: {result}\n")