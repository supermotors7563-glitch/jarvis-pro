/* ===================================
   JARVIS PRO - PROFESSIONAL AI ASSISTANT
   JavaScript - Enhanced Flask Backend Integration
   =================================== */

// ===================================
// CONFIGURATION
// ===================================

const API_BASE_URL = 'http://localhost:5000';

// ===================================
// STATE MANAGEMENT
// ===================================

const AppState = {
    theme: 'auto',
    isListening: false,
    isSpeaking: false,
    isThinking: false,
    isProcessing: false, // Prevent multiple simultaneous requests
    settings: {
        voiceEnabled: true,
        autoSpeak: false,
        fontSize: 'medium',
        enterToSend: true
    },
    messages: [],
    backendOnline: true
};

// ===================================
// DOM ELEMENTS
// ===================================

const elements = {
    welcomeScreen: document.getElementById('welcomeScreen'),
    messagesArea: document.getElementById('messagesArea'),
    messageInput: document.getElementById('messageInput'),
    sendButton: document.getElementById('sendButton'),
    statusIndicator: document.getElementById('statusIndicator'),
    themeToggle: document.getElementById('themeToggle'),
    settingsButton: document.getElementById('settingsButton'),
    clearChatBtn: document.getElementById('clearChatBtn'),
    voiceButton: document.getElementById('voiceButton'),
    settingsPanel: document.getElementById('settingsPanel'),
    overlay: document.getElementById('overlay'),
    closeSettings: document.getElementById('closeSettings'),
    themeSelect: document.getElementById('themeSelect'),
    voiceEnabled: document.getElementById('voiceEnabled'),
    autoSpeak: document.getElementById('autoSpeak'),
    fontSize: document.getElementById('fontSize'),
    enterToSend: document.getElementById('enterToSend'),
    suggestionCards: document.querySelectorAll('.suggestion-card')
};

// ===================================
// INITIALIZATION
// ===================================

function init() {
    loadSettings();
    applyTheme();
    attachEventListeners();
    autoResizeTextarea();
    checkBackendConnection();
    loadChatHistory();
    
    console.log('✅ Jarvis Pro initialized');
}

// ===================================
// BACKEND CONNECTION CHECK
// ===================================

async function checkBackendConnection() {
    try {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 5000);
        
        const response = await fetch(`${API_BASE_URL}/history`, {
            method: 'GET',
            signal: controller.signal
        });
        
        clearTimeout(timeout);
        
        if (response.ok) {
            AppState.backendOnline = true;
            console.log('✅ Backend connected');
        } else {
            throw new Error('Backend error');
        }
    } catch (error) {
        AppState.backendOnline = false;
        console.warn('⚠️ Backend offline:', error.message);
        showBackendOfflineWarning();
    }
}

function showBackendOfflineWarning() {
    if (AppState.messages.length === 0) {
        const warning = document.createElement('div');
        warning.style.cssText = `
            position: fixed; top: 70px; left: 50%; transform: translateX(-50%);
            background: #ffc107; color: #000; padding: 12px 24px;
            border-radius: 8px; font-size: 14px; z-index: 1000;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        `;
        warning.textContent = '⚠️ Backend not running. Start with: python app.py';
        document.body.appendChild(warning);
        setTimeout(() => warning.remove(), 5000);
    }
}

// ===================================
// THEME MANAGEMENT
// ===================================

function applyTheme() {
    const theme = AppState.theme;
    if (theme === 'auto') {
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        document.documentElement.setAttribute('data-theme', prefersDark ? 'dark' : 'light');
    } else {
        document.documentElement.setAttribute('data-theme', theme);
    }
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    AppState.theme = newTheme;
    document.documentElement.setAttribute('data-theme', newTheme);
    elements.themeSelect.value = newTheme;
    saveSettings();
}

window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
    if (AppState.theme === 'auto') applyTheme();
});

// ===================================
// SETTINGS MANAGEMENT
// ===================================

function loadSettings() {
    const saved = localStorage.getItem('jarvis_settings');
    if (saved) {
        try {
            const settings = JSON.parse(saved);
            AppState.theme = settings.theme || 'auto';
            AppState.settings = { ...AppState.settings, ...settings };
            
            if (elements.themeSelect) elements.themeSelect.value = AppState.theme;
            if (elements.voiceEnabled) elements.voiceEnabled.checked = AppState.settings.voiceEnabled;
            if (elements.autoSpeak) elements.autoSpeak.checked = AppState.settings.autoSpeak;
            if (elements.fontSize) elements.fontSize.value = AppState.settings.fontSize;
            if (elements.enterToSend) elements.enterToSend.checked = AppState.settings.enterToSend;
            
            document.documentElement.setAttribute('data-font-size', AppState.settings.fontSize);
        } catch (e) {
            console.error('Error loading settings:', e);
        }
    }
}

function saveSettings() {
    localStorage.setItem('jarvis_settings', JSON.stringify({
        theme: AppState.theme,
        ...AppState.settings
    }));
}

function openSettings() {
    elements.settingsPanel.classList.add('active');
    elements.overlay.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function closeSettings() {
    elements.settingsPanel.classList.remove('active');
    elements.overlay.classList.remove('active');
    document.body.style.overflow = '';
}

// ===================================
// EVENT LISTENERS
// ===================================

function attachEventListeners() {
    elements.sendButton.addEventListener('click', handleSendMessage);
    elements.messageInput.addEventListener('input', autoResizeTextarea);
    elements.messageInput.addEventListener('keydown', handleKeyDown);
    elements.voiceButton.addEventListener('click', handleVoiceInput);
    elements.themeToggle.addEventListener('click', toggleTheme);
    elements.settingsButton.addEventListener('click', openSettings);
    elements.closeSettings.addEventListener('click', closeSettings);
    elements.overlay.addEventListener('click', closeSettings);
    
    elements.themeSelect.addEventListener('change', (e) => {
        AppState.theme = e.target.value;
        applyTheme();
        saveSettings();
    });
    
    elements.voiceEnabled.addEventListener('change', (e) => {
        AppState.settings.voiceEnabled = e.target.checked;
        saveSettings();
    });
    
    elements.autoSpeak.addEventListener('change', (e) => {
        AppState.settings.autoSpeak = e.target.checked;
        saveSettings();
    });
    
    elements.fontSize.addEventListener('change', (e) => {
        AppState.settings.fontSize = e.target.value;
        document.documentElement.setAttribute('data-font-size', e.target.value);
        saveSettings();
    });
    
    elements.enterToSend.addEventListener('change', (e) => {
        AppState.settings.enterToSend = e.target.checked;
        saveSettings();
    });
    
    elements.clearChatBtn.addEventListener('click', clearChat);
    
    elements.suggestionCards.forEach(card => {
        card.addEventListener('click', () => {
            elements.messageInput.value = card.getAttribute('data-prompt');
            handleSendMessage();
        });
    });
    
    // Stop speech when typing
    elements.messageInput.addEventListener('focus', () => {
        if (window.speechSynthesis?.speaking) {
            window.speechSynthesis.cancel();
            updateStatus('ready', 'Ready');
        }
    });
}

// ===================================
// INPUT HANDLING
// ===================================

function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey && AppState.settings.enterToSend) {
        e.preventDefault();
        handleSendMessage();
    }
}

function autoResizeTextarea() {
    const textarea = elements.messageInput;
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    elements.sendButton.disabled = !textarea.value.trim() || AppState.isProcessing;
}

// ===================================
// CHAT HISTORY
// ===================================

async function loadChatHistory() {
    try {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10000);
        
        const response = await fetch(`${API_BASE_URL}/history`, {
            signal: controller.signal
        });
        
        clearTimeout(timeout);
        
        if (!response.ok) return;
        
        const data = await response.json();
        const messages = data.messages || [];
        
        if (messages.length > 0) {
            hideWelcomeScreen();
            messages.forEach(msg => {
                if (msg.role === 'user') {
                    addMessageToUI('user', msg.content, false);
                } else if (msg.role === 'assistant') {
                    addMessageToUI('ai', msg.content, false);
                }
            });
            AppState.messages = messages;
        }
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

// ===================================
// MESSAGE HANDLING
// ===================================

function handleSendMessage() {
    const message = elements.messageInput.value.trim();
    if (!message || AppState.isProcessing) return;
    
    hideWelcomeScreen();
    addMessageToUI('user', message);
    elements.messageInput.value = '';
    autoResizeTextarea();
    sendMessageToBackend(message);
}

function addMessageToUI(type, content, saveToState = true) {
    const messageObj = {
        type,
        content,
        timestamp: new Date()
    };
    
    if (saveToState) {
        AppState.messages.push(messageObj);
    }
    
    const messageElement = createMessageElement(messageObj);
    elements.messagesArea.appendChild(messageElement);
    scrollToBottom();
    
    return messageElement;
}

function createMessageElement(message) {
    const div = document.createElement('div');
    div.className = `message ${message.type}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = message.type === 'user' ? 'U' : 'J';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    
    if (message.isTyping) {
        bubble.innerHTML = `
            <div class="typing-indicator">
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
            </div>
        `;
    } else {
        bubble.textContent = message.content;
        bubble.innerHTML = bubble.innerHTML.replace(/\n/g, '<br>');
    }
    
    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = formatTime(message.timestamp);
    
    content.appendChild(bubble);
    content.appendChild(time);
    div.appendChild(avatar);
    div.appendChild(content);
    
    return div;
}

function formatTime(date) {
    const h = date.getHours().toString().padStart(2, '0');
    const m = date.getMinutes().toString().padStart(2, '0');
    return `${h}:${m}`;
}

function scrollToBottom() {
    const container = document.querySelector('.chat-container');
    setTimeout(() => {
        container.scrollTo({
            top: container.scrollHeight,
            behavior: 'smooth'
        });
    }, 100);
}

function hideWelcomeScreen() {
    elements.welcomeScreen.classList.add('hidden');
    elements.messagesArea.classList.add('active');
}

async function clearChat() {
    if (AppState.messages.length === 0 || !confirm('Clear chat history?')) return;
    
    try {
        updateStatus('thinking', 'Clearing...');
        
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10000);
        
        const response = await fetch(`${API_BASE_URL}/clear`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            signal: controller.signal
        });
        
        clearTimeout(timeout);
        
        if (response.ok) {
            AppState.messages = [];
            elements.messagesArea.innerHTML = '';
            elements.welcomeScreen.classList.remove('hidden');
            elements.messagesArea.classList.remove('active');
            updateStatus('ready', 'Ready');
        } else {
            throw new Error('Failed to clear');
        }
    } catch (error) {
        console.error('Clear error:', error);
        alert('Failed to clear chat');
        updateStatus('ready', 'Ready');
    }
}

// ===================================
// STATUS
// ===================================

function updateStatus(status, text) {
    const classes = ['ready', 'listening', 'thinking', 'speaking'];
    elements.statusIndicator.classList.remove(...classes);
    elements.statusIndicator.classList.add(status);
    elements.statusIndicator.querySelector('.status-text').textContent = text;
    
    AppState.isListening = status === 'listening';
    AppState.isThinking = status === 'thinking';
    AppState.isSpeaking = status === 'speaking';
}

// ===================================
// VOICE INPUT
// ===================================

function handleVoiceInput() {
    if (!AppState.settings.voiceEnabled) {
        alert('Voice disabled in settings');
        return;
    }
    AppState.isListening ? stopVoiceInput() : startVoiceInput();
}

function startVoiceInput() {
    AppState.isListening = true;
    elements.voiceButton.classList.add('listening');
    updateStatus('listening', 'Listening...');
    startVoiceRecognition();
}

function stopVoiceInput() {
    AppState.isListening = false;
    elements.voiceButton.classList.remove('listening');
    updateStatus('ready', 'Ready');
    stopVoiceRecognition();
}

// ===================================
// BACKEND API
// ===================================

async function sendMessageToBackend(message) {
    if (AppState.isProcessing) return;
    
    AppState.isProcessing = true;
    let typingMessage = null;
    
    try {
        updateStatus('thinking', 'Thinking...');
        
        typingMessage = addMessageToUI('ai', '', false);
        typingMessage.querySelector('.message-bubble').innerHTML = `
            <div class="typing-indicator">
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
            </div>
        `;
        
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 120000);
        
        const response = await fetch(`${API_BASE_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message }),
            signal: controller.signal
        });
        
        clearTimeout(timeout);
        
        if (typingMessage) typingMessage.remove();
        
        if (!response.ok) {
            let error = 'Request failed';
            try {
                const data = await response.json();
                error = data.error || error;
            } catch (e) {}
            throw new Error(error);
        }
        
        const data = await response.json();
        receiveResponseFromBackend(data.response);
        AppState.backendOnline = true;
        
    } catch (error) {
        console.error('Send error:', error);
        if (typingMessage) typingMessage.remove();
        
        let msg = 'Error processing request';
        if (error.name === 'AbortError') {
            msg = 'Request timed out. Try again.';
        } else if (error.message.includes('fetch')) {
            msg = 'Cannot connect to backend. Is it running on http://localhost:5000?';
            AppState.backendOnline = false;
        }
        
        addMessageToUI('ai', msg, false);
        updateStatus('ready', 'Ready');
    } finally {
        AppState.isProcessing = false;
        autoResizeTextarea();
    }
}

function receiveResponseFromBackend(response) {
    addMessageToUI('ai', response);
    if (AppState.settings.autoSpeak) {
        speakResponse(response);
    } else {
        updateStatus('ready', 'Ready');
    }
}

// ===================================
// VOICE RECOGNITION
// ===================================

let recognition = null;

function startVoiceRecognition() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
        alert('Speech recognition not supported. Use Chrome/Edge.');
        stopVoiceInput();
        return;
    }
    
    recognition = new SR();
    recognition.lang = 'en-US';
    recognition.continuous = false;
    recognition.interimResults = false;
    
    recognition.onresult = (e) => {
        const text = e.results[0][0].transcript;
        elements.messageInput.value = text;
        autoResizeTextarea();
        stopVoiceInput();
        setTimeout(() => handleSendMessage(), 500);
    };
    
    recognition.onerror = (e) => {
        console.error('Voice error:', e.error);
        if (e.error === 'not-allowed') {
            alert('Microphone access denied');
        }
        stopVoiceInput();
    };
    
    recognition.onend = () => {
        if (AppState.isListening) stopVoiceInput();
    };
    
    try {
        recognition.start();
    } catch (e) {
        console.error('Start error:', e);
        stopVoiceInput();
    }
}

function stopVoiceRecognition() {
    if (recognition) {
        try {
            recognition.stop();
        } catch (e) {}
        recognition = null;
    }
}

// ===================================
// TEXT-TO-SPEECH
// ===================================

function speakResponse(text) {
    if (!window.speechSynthesis) {
        updateStatus('ready', 'Ready');
        return;
    }
    
    window.speechSynthesis.cancel();
    updateStatus('speaking', 'Speaking...');
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    utterance.lang = 'en-US';
    
    utterance.onend = () => updateStatus('ready', 'Ready');
    utterance.onerror = () => updateStatus('ready', 'Ready');
    
    window.speechSynthesis.speak(utterance);
}

// ===================================
// KEYBOARD SHORTCUTS
// ===================================

document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault();
        elements.messageInput.focus();
    }
    
    if (e.key === 'Escape') {
        if (elements.settingsPanel.classList.contains('active')) {
            closeSettings();
        } else if (AppState.isListening) {
            stopVoiceInput();
        } else if (window.speechSynthesis?.speaking) {
            window.speechSynthesis.cancel();
            updateStatus('ready', 'Ready');
        }
    }
    
    if ((e.ctrlKey || e.metaKey) && e.key === '/') {
        e.preventDefault();
        toggleTheme();
    }
});

// ===================================
// NETWORK MONITORING
// ===================================

window.addEventListener('online', () => {
    AppState.backendOnline = true;
    updateStatus('ready', 'Ready');
    checkBackendConnection();
});

window.addEventListener('offline', () => {
    AppState.backendOnline = false;
    addMessageToUI('ai', 'Internet connection lost', false);
    updateStatus('ready', 'Offline');
});

// ===================================
// PAGE VISIBILITY
// ===================================

document.addEventListener('visibilitychange', () => {
    if (document.hidden && window.speechSynthesis?.speaking) {
        window.speechSynthesis.cancel();
    }
});

// ===================================
// CLEANUP
// ===================================

window.addEventListener('beforeunload', () => {
    window.speechSynthesis?.cancel();
    recognition?.stop();
});

// ===================================
// INIT
// ===================================

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}

// Performance
window.addEventListener('load', () => {
    if (window.performance?.timing) {
        const t = window.performance.timing.domContentLoadedEventEnd - 
                  window.performance.timing.navigationStart;
        console.log(`⚡ Loaded in ${t}ms`);
    }
});