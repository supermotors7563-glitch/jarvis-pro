import pygame
import asyncio
import edge_tts
from pathlib import Path
from dotenv import dotenv_values
import random
import os
import time

env_vars = dotenv_values(".env")
AssistantVoice = env_vars.get("AssistantVoice", "en-US-GuyNeural")

DATA_DIR = Path("Data")
DATA_DIR.mkdir(parents=True, exist_ok=True)
SPEECH_FILE = DATA_DIR / "speech.mp3"

TRUNCATION_RESPONSES = [
    "The rest of the result has been printed to the chat screen.",
    "The rest of the text is now on the chat screen.",
    "You can see the rest of the text on the chat screen.",
    "The remaining part is now on the chat screen.",
    "You'll find more text on the chat screen.",
    "The rest of the answer is now on the chat screen.",
    "Please look at the chat screen for the complete answer.",
    "You'll find the full response on the chat screen.",
    "The next part is on the chat screen.",
    "Please check the chat screen for more information.",
    "There's more on the chat screen for you.",
    "The chat screen has the rest of the response.",
    "Please review the chat screen for the complete answer."
]

MAX_SPOKEN_LENGTH = 250
MAX_SPOKEN_SENTENCES = 4
AUDIO_GENERATION_TIMEOUT = 10
CLEANUP_RETRY_DELAY = 0.5
MAX_CLEANUP_RETRIES = 3


def cleanup_audio_file():
    for attempt in range(MAX_CLEANUP_RETRIES):
        try:
            if SPEECH_FILE.exists():
                SPEECH_FILE.unlink()
            return True
        except PermissionError:
            if attempt < MAX_CLEANUP_RETRIES - 1:
                time.sleep(CLEANUP_RETRY_DELAY)
            else:
                return False
        except Exception:
            return False
    return False


async def generate_audio_file(text, timeout=AUDIO_GENERATION_TIMEOUT):
    cleanup_audio_file()
    
    try:
        communicate = edge_tts.Communicate(
            text, 
            AssistantVoice, 
            pitch='+5Hz', 
            rate='+13%'
        )
        
        await asyncio.wait_for(
            communicate.save(str(SPEECH_FILE)),
            timeout=timeout
        )
        
        return SPEECH_FILE.exists()
        
    except asyncio.TimeoutError:
        return False
    except Exception:
        return False


def play_audio(stop_callback=None):
    if not SPEECH_FILE.exists():
        return False
    
    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        pygame.mixer.music.load(str(SPEECH_FILE))
        pygame.mixer.music.play()
        
        clock = pygame.time.Clock()
        while pygame.mixer.music.get_busy():
            if stop_callback and stop_callback():
                pygame.mixer.music.stop()
                break
            clock.tick(10)
        
        return True
        
    except Exception:
        return False
    finally:
        try:
            pygame.mixer.music.stop()
            pygame.mixer.quit()
        except:
            pass
        
        cleanup_audio_file()


def TTS(text, stop_callback=None):
    if not text or not text.strip():
        return False
    
    try:
        success = asyncio.run(generate_audio_file(text))
        if not success:
            return False
        
        return play_audio(stop_callback)
        
    except Exception:
        cleanup_audio_file()
        return False


def split_into_sentences(text):
    sentences = []
    current = ""
    
    for char in text:
        current += char
        if char in '.!?' and current.strip():
            sentences.append(current.strip())
            current = ""
    
    if current.strip():
        sentences.append(current.strip())
    
    return sentences


def TextToSpeech(text, stop_callback=None):
    if not text or not text.strip():
        return False
    
    text = str(text).strip()
    sentences = split_into_sentences(text)
    
    should_truncate = len(sentences) > MAX_SPOKEN_SENTENCES or len(text) >= MAX_SPOKEN_LENGTH
    
    if should_truncate:
        spoken_sentences = sentences[:2]
        truncated_text = " ".join(spoken_sentences)
        
        if not truncated_text.endswith(('.', '!', '?')):
            truncated_text += "."
        
        truncated_text += " " + random.choice(TRUNCATION_RESPONSES)
        
        return TTS(truncated_text, stop_callback)
    else:
        return TTS(text, stop_callback)


def stop_speech():
    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
        cleanup_audio_file()
        return True
    except:
        return False


if __name__ == "__main__":
    print("Text-to-Speech ready. Type 'exit' to quit.\n")
    while True:
        user_input = input("Enter text: ").strip()
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break
        if user_input:
            success = TextToSpeech(user_input)
            if success:
                print("Speech completed.")
            else:
                print("Speech failed.")