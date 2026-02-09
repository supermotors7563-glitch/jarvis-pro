from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException, NoSuchElementException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from pathlib import Path
from dotenv import dotenv_values
import mtranslate as mt
import time
import atexit

env_vars = dotenv_values(".env")
InputLanguage = env_vars.get("InputLanguage", "en-US")
ChromeBinaryPath = env_vars.get("ChromeBinaryPath", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
ChromeDriverPath = env_vars.get("ChromeDriverPath", "chromedriver.exe")

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Speech Recognition</title>
</head>
<body>
    <button id="start" onclick="startRecognition()">Start</button>
    <button id="end" onclick="stopRecognition()">Stop</button>
    <p id="output"></p>
    <script>
        const output = document.getElementById('output');
        let recognition;
        let isRecognizing = false;

        function startRecognition() {
            if (isRecognizing) return;
            
            recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
            recognition.lang = '{LANGUAGE}';
            recognition.continuous = true;
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            recognition.onstart = function() {
                isRecognizing = true;
            };

            recognition.onresult = function(event) {
                const transcript = event.results[event.results.length - 1][0].transcript;
                output.textContent = transcript.trim();
            };

            recognition.onerror = function(event) {
                console.error('Recognition error:', event.error);
                isRecognizing = false;
            };

            recognition.onend = function() {
                isRecognizing = false;
            };
            
            try {
                recognition.start();
            } catch (e) {
                console.error('Start error:', e);
                isRecognizing = false;
            }
        }

        function stopRecognition() {
            if (recognition && isRecognizing) {
                recognition.stop();
                isRecognizing = false;
            }
        }
    </script>
</body>
</html>'''

DATA_DIR = Path("Data")
FRONTEND_DIR = Path("Frontend/Files")
DATA_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)

HTML_PATH = DATA_DIR / "Voice.html"
STATUS_PATH = FRONTEND_DIR / "Status.data"

html_content = HTML_TEMPLATE.replace('{LANGUAGE}', InputLanguage)
HTML_PATH.write_text(html_content, encoding="utf-8")

chrome_options = Options()
if Path(ChromeBinaryPath).exists():
    chrome_options.binary_location = ChromeBinaryPath

chrome_options.add_argument("--use-fake-ui-for-media-stream")
chrome_options.add_argument("--use-fake-device-for-media-stream")
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--disable-blink-features=AutomationControlled")
chrome_options.add_argument("--disable-extensions")
chrome_options.add_argument("--window-size=1920,1080")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
chrome_options.add_experimental_option('useAutomationExtension', False)

driver = None
driver_initialized = False

RECOGNITION_TIMEOUT = 30
POLLING_INTERVAL = 0.15
MAX_RETRY_ATTEMPTS = 3


def initialize_driver():
    global driver, driver_initialized
    
    if driver_initialized and driver:
        return True
    
    for attempt in range(MAX_RETRY_ATTEMPTS):
        try:
            if Path(ChromeDriverPath).exists():
                service = Service(executable_path=ChromeDriverPath)
                driver = webdriver.Chrome(service=service, options=chrome_options)
            else:
                driver = webdriver.Chrome(options=chrome_options)
            
            driver.set_page_load_timeout(10)
            driver_initialized = True
            return True
            
        except WebDriverException as e:
            if attempt < MAX_RETRY_ATTEMPTS - 1:
                time.sleep(1)
            else:
                driver_initialized = False
                return False
    
    return False


def set_assistant_status(status):
    try:
        STATUS_PATH.write_text(status, encoding='utf-8')
        return True
    except Exception:
        return False


def format_query(text):
    text = text.strip()
    if not text:
        return text
    
    text_lower = text.lower()
    question_words = [
        "how", "what", "who", "where", "when", "why", "which", "whose", "whom",
        "can you", "could you", "would you", "should", "will you",
        "is", "are", "do", "does", "did", "has", "have", "was", "were"
    ]
    
    is_question = any(text_lower.startswith(word + " ") or text_lower.startswith(word + "'") for word in question_words)
    
    text = text.rstrip('.?!,;')
    
    if is_question:
        text += "?"
    else:
        text += "."
    
    return text[0].upper() + text[1:] if len(text) > 1 else text.upper()


def translate_to_english(text):
    try:
        if not text or not text.strip():
            return text
        
        translated = mt.translate(text, "en", "auto")
        return translated if translated else text
        
    except Exception:
        return text


def SpeechRecognition():
    global driver
    
    if not driver_initialized:
        if not initialize_driver():
            return None
    
    try:
        file_url = HTML_PATH.absolute().as_uri()
        driver.get(file_url)
        
        wait = WebDriverWait(driver, 5)
        start_button = wait.until(EC.element_to_be_clickable((By.ID, "start")))
        start_button.click()
        
        set_assistant_status("Listening...")
        
        start_time = time.time()
        
        while True:
            if time.time() - start_time > RECOGNITION_TIMEOUT:
                set_assistant_status("Timeout")
                return None
            
            try:
                output_element = driver.find_element(By.ID, "output")
                text = output_element.text.strip()
                
                if text and len(text) > 2:
                    try:
                        end_button = driver.find_element(By.ID, "end")
                        end_button.click()
                    except:
                        pass
                    
                    time.sleep(0.3)
                    
                    set_assistant_status("Processing...")
                    
                    if InputLanguage.lower().startswith("en"):
                        formatted = format_query(text)
                        set_assistant_status("Idle")
                        return formatted
                    else:
                        set_assistant_status("Translating...")
                        translated = translate_to_english(text)
                        formatted = format_query(translated)
                        set_assistant_status("Idle")
                        return formatted
                
                time.sleep(POLLING_INTERVAL)
                
            except NoSuchElementException:
                time.sleep(POLLING_INTERVAL)
                continue
            except Exception:
                break
                
    except (WebDriverException, TimeoutException):
        cleanup_driver()
        return None
    except KeyboardInterrupt:
        cleanup_driver()
        raise
    except Exception:
        return None


def cleanup_driver():
    global driver, driver_initialized
    if driver:
        try:
            driver.quit()
        except:
            pass
        finally:
            driver = None
            driver_initialized = False


atexit.register(cleanup_driver)


if __name__ == "__main__":
    print("Speech Recognition ready. Press Ctrl+C to exit.\n")
    try:
        while True:
            text = SpeechRecognition()
            if text:
                print(f"Recognized: {text}")
            else:
                print("No speech detected or error occurred")
                time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        cleanup_driver()