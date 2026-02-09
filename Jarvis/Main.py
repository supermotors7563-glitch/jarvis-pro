from Frontend.GUI import (
    GraphicalUserInterface,
    set_assistant_status,
    show_text_to_screen,
    set_microphone_status,
    get_microphone_status,
    get_assistant_status,
    TEMP_DIR,
    RESPONSES_FILE,
)
from Backend.Model import FirstLayerDMM
from Backend.RealtimeSearchEngine import RealtimeSearchEngine
from Backend.Automation import Automation
from Backend.SpeechToText import SpeechRecognition, cleanup_driver
from Backend.Chatbot import ChatBot
from Backend.TextToSpeech import TextToSpeech, stop_speech
from dotenv import dotenv_values
from pathlib import Path
import threading
import json
import time
import sys
import asyncio
import atexit

env_vars = dotenv_values(".env")
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Assistant")

DATA_DIR = Path("Data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
CHATLOG_PATH = DATA_DIR / "ChatLog.json"
DATABASE_FILE = TEMP_DIR / "Database.data"

DEFAULT_MESSAGE = f"""{Username}: Hello {Assistantname}, How are you?
{Assistantname}: Welcome {Username}. I am doing well. How may I help you?"""

AUTOMATION_FUNCTIONS = ["open", "close", "play", "system", "content", "google search", "youtube search"]

is_speaking = False
should_stop_speaking = False


def initialize_chatlog():
    if not CHATLOG_PATH.exists():
        CHATLOG_PATH.write_text("[]", encoding="utf-8")
        return []
    
    try:
        content = CHATLOG_PATH.read_text(encoding="utf-8").strip()
        if not content or len(content) < 5:
            CHATLOG_PATH.write_text("[]", encoding="utf-8")
            return []
        return json.loads(content)
    except (json.JSONDecodeError, Exception):
        CHATLOG_PATH.write_text("[]", encoding="utf-8")
        return []


def read_chat_log():
    try:
        return json.loads(CHATLOG_PATH.read_text(encoding="utf-8"))
    except:
        return []


def format_chat_log():
    chatlog = read_chat_log()
    formatted = ""
    
    for entry in chatlog:
        role = entry.get("role", "")
        content = entry.get("content", "")
        
        if role == "user":
            formatted += f"{Username}: {content}\n"
        elif role == "assistant":
            formatted += f"{Assistantname}: {content}\n"
    
    return formatted.strip()


def update_gui_display():
    try:
        chatlog = initialize_chatlog()
        
        if not chatlog or len(chatlog) == 0:
            DATABASE_FILE.write_text("", encoding="utf-8")
            RESPONSES_FILE.write_text(DEFAULT_MESSAGE, encoding="utf-8")
        else:
            formatted = format_chat_log()
            DATABASE_FILE.write_text(formatted, encoding="utf-8")
            RESPONSES_FILE.write_text(formatted, encoding="utf-8")
    except Exception:
        pass


def initial_setup():
    set_microphone_status("False")
    set_assistant_status("Initializing...")
    show_text_to_screen("")
    update_gui_display()
    set_assistant_status("Available...")


def stop_callback():
    global should_stop_speaking
    return should_stop_speaking


def process_query():
    global is_speaking, should_stop_speaking
    
    try:
        set_assistant_status("Listening...")
        query = SpeechRecognition()
        
        if not query:
            set_assistant_status("Available...")
            return
        
        show_text_to_screen(f"{Username}: {query}")
        set_assistant_status("Thinking...")
        
        decisions = FirstLayerDMM(query)
        
        has_general = any(d.startswith("general") for d in decisions)
        has_realtime = any(d.startswith("realtime") for d in decisions)
        has_exit = any(d.startswith("exit") for d in decisions)
        
        automation_tasks = [d for d in decisions if any(d.startswith(func) for func in AUTOMATION_FUNCTIONS)]
        if automation_tasks:
            asyncio.run(Automation(automation_tasks))
        
        if has_exit:
            answer = "Goodbye! Have a great day."
            show_text_to_screen(f"{Assistantname}: {answer}")
            update_gui_display()
            set_assistant_status("Shutting down...")
            is_speaking = True
            should_stop_speaking = False
            TextToSpeech(answer, stop_callback)
            is_speaking = False
            cleanup_driver()
            time.sleep(1)
            sys.exit(0)
        
        general_queries = [d.replace("general", "").strip() for d in decisions if d.startswith("general")]
        realtime_queries = [d.replace("realtime", "").strip() for d in decisions if d.startswith("realtime")]
        
        if has_realtime:
            set_assistant_status("Searching...")
            combined_query = " and ".join(realtime_queries + general_queries) if realtime_queries else query
            answer = RealtimeSearchEngine(combined_query)
            show_text_to_screen(f"{Assistantname}: {answer}")
            update_gui_display()
            set_assistant_status("Answering...")
            is_speaking = True
            should_stop_speaking = False
            TextToSpeech(answer, stop_callback)
            is_speaking = False
        elif has_general:
            set_assistant_status("Thinking...")
            combined_query = " and ".join(general_queries) if general_queries else query
            answer = ChatBot(combined_query)
            show_text_to_screen(f"{Assistantname}: {answer}")
            update_gui_display()
            set_assistant_status("Answering...")
            is_speaking = True
            should_stop_speaking = False
            TextToSpeech(answer, stop_callback)
            is_speaking = False
        
    except KeyboardInterrupt:
        raise
    except Exception as e:
        set_assistant_status("Error occurred")
        time.sleep(1)
    finally:
        is_speaking = False
        should_stop_speaking = False
        set_assistant_status("Available...")


def main_loop():
    global should_stop_speaking
    
    while True:
        try:
            mic_status = get_microphone_status()
            
            if mic_status == "True":
                if is_speaking:
                    should_stop_speaking = True
                    stop_speech()
                    time.sleep(0.3)
                
                process_query()
            else:
                current_status = get_assistant_status()
                if current_status not in ["Available...", "Initializing..."]:
                    set_assistant_status("Available...")
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            cleanup_driver()
            sys.exit(0)
        except Exception:
            time.sleep(1)


def gui_thread():
    try:
        GraphicalUserInterface()
    except Exception:
        sys.exit(1)


def cleanup_on_exit():
    try:
        cleanup_driver()
        stop_speech()
    except:
        pass


atexit.register(cleanup_on_exit)


if __name__ == "__main__":
    print(f"{Assistantname} initializing...")
    
    initial_setup()
    
    backend_thread = threading.Thread(target=main_loop, daemon=True)
    backend_thread.start()
    
    gui_thread()