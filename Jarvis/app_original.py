from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from pathlib import Path
from dotenv import dotenv_values
import json
import sys

sys.path.insert(0, str(Path(__file__).parent))

from Backend.Model import FirstLayerDMM
from Backend.RealtimeSearchEngine import RealtimeSearchEngine
from Backend.Chatbot import ChatBot
from Backend.Automation import Automation
import asyncio

app = Flask(__name__, static_folder='Frontend')
CORS(app)

env_vars = dotenv_values(".env")
Username = env_vars.get("Username", "User")
Assistantname = env_vars.get("Assistantname", "Assistant")

DATA_DIR = Path("Data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
CHATLOG_PATH = DATA_DIR / "ChatLog.json"

AUTOMATION_FUNCTIONS = ["open", "close", "play", "system", "content", "google search", "youtube search"]


def load_json(filepath, default=None):
    if default is None:
        default = []
    if not filepath.exists():
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default


def save_json(filepath, data):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except:
        return False


@app.route('/')
def index():
    return send_from_directory('Frontend', 'index.html')


@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('Frontend', path)


@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        messages = load_json(CHATLOG_PATH, [])
        messages.append({"role": "user", "content": user_message})
        save_json(CHATLOG_PATH, messages)
        
        decisions = FirstLayerDMM(user_message)
        
        has_general = any(d.startswith("general") for d in decisions)
        has_realtime = any(d.startswith("realtime") for d in decisions)
        has_exit = any(d.startswith("exit") for d in decisions)
        
        automation_tasks = [d for d in decisions if any(d.startswith(func) for func in AUTOMATION_FUNCTIONS)]
        if automation_tasks:
            try:
                asyncio.run(Automation(automation_tasks))
            except:
                pass
        
        if has_exit:
            answer = "Goodbye! Have a great day."
        elif has_realtime:
            realtime_queries = [d.replace("realtime", "").strip() for d in decisions if d.startswith("realtime")]
            general_queries = [d.replace("general", "").strip() for d in decisions if d.startswith("general")]
            combined_query = " and ".join(realtime_queries + general_queries) if realtime_queries else user_message
            answer = RealtimeSearchEngine(combined_query)
        elif has_general:
            general_queries = [d.replace("general", "").strip() for d in decisions if d.startswith("general")]
            combined_query = " and ".join(general_queries) if general_queries else user_message
            answer = ChatBot(combined_query)
        else:
            answer = ChatBot(user_message)
        
        messages = load_json(CHATLOG_PATH, [])
        messages.append({"role": "assistant", "content": answer})
        save_json(CHATLOG_PATH, messages)
        
        return jsonify({'response': answer})
        
    except Exception as e:
        return jsonify({'error': 'An error occurred processing your request'}), 500


@app.route('/history', methods=['GET'])
def get_history():
    try:
        messages = load_json(CHATLOG_PATH, [])
        return jsonify({'messages': messages})
    except:
        return jsonify({'messages': []}), 200


@app.route('/clear', methods=['POST'])
def clear_history():
    try:
        save_json(CHATLOG_PATH, [])
        return jsonify({'success': True})
    except:
        return jsonify({'success': False}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)