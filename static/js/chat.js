const chatLog = document.getElementById('chatLog');
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const micBtn = document.getElementById('micBtn');

const SESSION_KEY = 'finguide_session_token';
let sessionToken = localStorage.getItem(SESSION_KEY);

function generateSessionToken() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }

  return (
    "session-" +
    Date.now() +
    "-" +
    Math.random().toString(36).substring(2, 15)
  );
}

if (!sessionToken) {
  sessionToken = generateSessionToken();
  localStorage.setItem(SESSION_KEY, sessionToken);
}

function appendMessage(role, text, intent) {
  const div = document.createElement('div');
  div.className = `msg msg-${role}`;
  if (role === 'assistant') {
    div.innerHTML = `<span class="msg-intent">${intent || 'FinGuide'}</span><br>${renderMarkdown(text)}`;
  } else {
    div.textContent = text;
  }
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
  return div;
}

function appendTypingIndicator() {
  const div = document.createElement('div');
  div.className = 'msg msg-assistant';
  div.id = 'typingIndicator';
  div.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function removeTypingIndicator() {
  const el = document.getElementById('typingIndicator');
  if (el) el.remove();
}

// Minimal markdown: bold, italics, line breaks, bullet lists — enough for
// Granite's typical output without pulling in a full markdown library.
function renderMarkdown(text) {
  return text
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/^- (.+)$/gm, '• $1')
    .replace(/\n/g, '<br>');
}

async function sendMessage(text) {
  if (!text.trim()) return;
  appendMessage('user', text);
  chatInput.value = '';
  appendTypingIndicator();

  try {
    const response = await fetch('/api/chat/message', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_token: sessionToken, message: text }),
    });
    const data = await response.json();
    removeTypingIndicator();

    if (data.error) {
      appendMessage('assistant', `Something went wrong: ${data.error}`, 'Error');
      return;
    }
    appendMessage('assistant', data.reply, data.intent);
  } catch (err) {
    removeTypingIndicator();
    appendMessage('assistant', 'I could not reach the server. Please check your connection and try again.', 'Error');
  }
}

sendBtn.addEventListener('click', () => sendMessage(chatInput.value));
chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendMessage(chatInput.value);
});

document.querySelectorAll('.suggestion').forEach((btn) => {
  btn.addEventListener('click', () => sendMessage(btn.dataset.q));
});

// ---- Voice input (Web Speech API, graceful no-op if unsupported) ----
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const recognizer = new SpeechRecognition();
  recognizer.lang = 'en-IN';
  recognizer.interimResults = false;

  micBtn.addEventListener('click', () => {
    micBtn.style.color = 'var(--primary)';
    recognizer.start();
  });
  recognizer.onresult = (event) => {
    chatInput.value = event.results[0][0].transcript;
    micBtn.style.color = '';
  };
  recognizer.onerror = () => { micBtn.style.color = ''; };
} else {
  micBtn.addEventListener('click', () => {
    appendMessage('assistant', 'Voice input is not supported in this browser.', 'Info');
  });
}

// ---- Voice output for assistant replies ----
function speak(text) {
  if (!window.speechSynthesis) return;
  const utterance = new SpeechSynthesisUtterance(text.replace(/<[^>]+>/g, ''));
  utterance.lang = 'en-IN';
  window.speechSynthesis.speak(utterance);
}

// Load prior history for this session on page load
(async function loadHistory() {
  try {
    const response = await fetch(`/api/chat/history/${sessionToken}`);
    const data = await response.json();
    if (data.messages && data.messages.length) {
      chatLog.innerHTML = '';
      data.messages.forEach((m) => appendMessage(m.role, m.content, m.intent));
    }
  } catch (err) {
    // Silent — history is a nice-to-have, not critical path
  }
})();
