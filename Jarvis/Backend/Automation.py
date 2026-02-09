from AppOpener import close, open as appopen
from pywhatkit import playonyt
from dotenv import dotenv_values
from pathlib import Path
from groq import Groq
import webbrowser
import subprocess
import keyboard
import asyncio
import platform

env_vars = dotenv_values(".env")
GroqAPIKey = env_vars.get("GroqAPIKey")
Username = env_vars.get("Username", "User")

DATA_DIR = Path("Data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

if not GroqAPIKey:
    raise ValueError("GroqAPIKey not found in .env file")

client = Groq(api_key=GroqAPIKey)

SystemChatBot = [{
    "role": "system",
    "content": f"You are a professional content writer helping {Username}. Write clear, well-structured content including letters, code, applications, essays, notes, and other documents."
}]

messages = []


def google_search(topic):
    try:
        url = f"https://www.google.com/search?q={topic}"
        webbrowser.open(url)
        return True
    except Exception as e:
        return False


def youtube_search(topic):
    try:
        url = f"https://www.youtube.com/results?search_query={topic}"
        webbrowser.open(url)
        return True
    except Exception as e:
        return False


def play_youtube(query):
    try:
        playonyt(query)
        return True
    except Exception as e:
        return False


def generate_content(prompt):
    try:
        messages.append({"role": "user", "content": prompt})
        
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=SystemChatBot + messages,
            max_tokens=2048,
            temperature=0.7,
            top_p=1,
            stream=True,
            stop=None
        )
        
        content = ""
        for chunk in completion:
            if chunk.choices[0].delta.content:
                content += chunk.choices[0].delta.content
        
        content = content.strip().replace("</s>", "")
        messages.append({"role": "assistant", "content": content})
        return content
        
    except Exception as e:
        return f"Error generating content: {str(e)}"


def open_file_in_editor(filepath):
    try:
        system = platform.system()
        if system == "Windows":
            subprocess.Popen(["notepad.exe", str(filepath)])
        elif system == "Darwin":
            subprocess.Popen(["open", "-a", "TextEdit", str(filepath)])
        else:
            subprocess.Popen(["xdg-open", str(filepath)])
        return True
    except Exception as e:
        return False


def create_content(topic):
    topic = topic.replace("content", "").strip()
    
    if not topic:
        return False
    
    content = generate_content(topic)
    
    filename = topic.lower().replace(" ", "_")[:50] + ".txt"
    filepath = DATA_DIR / filename
    
    try:
        filepath.write_text(content, encoding="utf-8")
        open_file_in_editor(filepath)
        return True
    except Exception as e:
        return False


def open_app(app_name):
    try:
        appopen(app_name, match_closest=True, output=False, throw_error=True)
        return True
    except:
        try:
            url = f"https://www.google.com/search?q={app_name}"
            webbrowser.open(url)
            return True
        except Exception as e:
            return False


def close_app(app_name):
    try:
        if "chrome" in app_name.lower() and platform.system() == "Windows":
            subprocess.run(["taskkill", "/f", "/im", "chrome.exe"], check=True, 
                         capture_output=True)
            return True
        
        close(app_name, match_closest=True, output=False, throw_error=True)
        return True
    except Exception as e:
        return False


def system_control(command):
    command = command.lower().strip()
    
    commands_map = {
        "mute": "volume mute",
        "unmute": "volume mute",
        "volume up": "volume up",
        "volume down": "volume down"
    }
    
    key_sequence = commands_map.get(command)
    
    if not key_sequence:
        return False
    
    try:
        keyboard.press_and_release(key_sequence)
        return True
    except Exception as e:
        return False


async def execute_command(command):
    command = command.strip()
    
    if command.startswith("open "):
        app_name = command.removeprefix("open ").strip()
        return await asyncio.to_thread(open_app, app_name)
    
    elif command.startswith("close "):
        app_name = command.removeprefix("close ").strip()
        return await asyncio.to_thread(close_app, app_name)
    
    elif command.startswith("play "):
        query = command.removeprefix("play ").strip()
        return await asyncio.to_thread(play_youtube, query)
    
    elif command.startswith("content "):
        topic = command.removeprefix("content ").strip()
        return await asyncio.to_thread(create_content, topic)
    
    elif command.startswith("google search "):
        query = command.removeprefix("google search ").strip()
        return await asyncio.to_thread(google_search, query)
    
    elif command.startswith("youtube search "):
        query = command.removeprefix("youtube search ").strip()
        return await asyncio.to_thread(youtube_search, query)
    
    elif command.startswith("system "):
        sys_command = command.removeprefix("system ").strip()
        return await asyncio.to_thread(system_control, sys_command)
    
    else:
        return False


async def Automation(commands):
    if not commands:
        return True
    
    tasks = [execute_command(cmd) for cmd in commands]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    return all(not isinstance(r, Exception) and r for r in results)


if __name__ == "__main__":
    test_commands = [
        "open notepad",
        "content write a professional email for sick leave"
    ]
    
    asyncio.run(Automation(test_commands))