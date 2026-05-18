/* Chatbot JS */
function sendMessage() {
  const input = document.getElementById('chatInput');
  const msg = input.value.trim();
  if (!msg) return;
  appendMessage(msg, 'user');
  input.value = '';
  fetch('/api/chatbot', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({message: msg})
  })
  .then(r => r.json())
  .then(d => appendMessage(d.response, 'bot'))
  .catch(() => appendMessage('Sorry, I had trouble connecting. Please try again.', 'bot'));
}

function appendMessage(text, sender) {
  const chat = document.getElementById('chatMessages');
  const div = document.createElement('div');
  div.className = `chat-msg ${sender === 'bot' ? 'bot-msg' : 'user-msg'}`;
  div.innerHTML = `<div class="msg-bubble">${text}</div><div class="msg-time">${sender === 'bot' ? '🤖 Assistant' : '👤 You'} · Just now</div>`;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function quickAsk(text) {
  document.getElementById('chatInput').value = text;
  sendMessage();
}

document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('chatInput');
  if (input) {
    input.addEventListener('keydown', e => { if (e.key === 'Enter') sendMessage(); });
  }
});
