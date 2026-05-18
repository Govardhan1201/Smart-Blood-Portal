/* Main JS — global utilities */
document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss flash messages after 5 seconds
  document.querySelectorAll('.alert.alert-dismissible').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // Navbar active link highlight
  const currentPath = window.location.pathname;
  document.querySelectorAll('.navbar-nav .nav-link').forEach(link => {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('active');
      link.style.color = 'var(--teal)';
      link.style.background = 'var(--teal-light)';
    }
  });
});

/* --- CHATBOT WIDGET --- */
document.addEventListener('DOMContentLoaded', () => {
  const toggleBtn = document.getElementById('chatToggleBtn');
  const chatWindow = document.getElementById('chatWindow');
  const closeBtn = document.getElementById('chatCloseBtn');
  const chatForm = document.getElementById('chatForm');
  const chatInput = document.getElementById('chatInput');
  const chatBody = document.getElementById('chatBody');

  if(toggleBtn && chatWindow) {
    toggleBtn.addEventListener('click', () => {
      chatWindow.classList.toggle('d-none');
      if (!chatWindow.classList.contains('d-none')) {
        chatInput.focus();
      }
    });

    closeBtn.addEventListener('click', () => {
      chatWindow.classList.add('d-none');
    });

    chatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const msg = chatInput.value.trim();
      if(!msg) return;

      // Add user message
      appendMessage(msg, 'user-message');
      chatInput.value = '';

      // Fetch response
      fetch('/api/chatbot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ message: msg })
      })
      .then(r => r.json())
      .then(data => {
        appendMessage(data.reply, 'bot-message');
      })
      .catch(() => {
        appendMessage('⚠️ Network error. Please try again.', 'bot-message');
      });
    });

    function appendMessage(htmlContent, className) {
      const div = document.createElement('div');
      div.className = `chat-message mb-3 bg-white p-2 rounded shadow-sm border ${className}`;
      div.style.width = 'fit-content';
      div.style.maxWidth = '85%';
      div.innerHTML = htmlContent;
      chatBody.appendChild(div);
      chatBody.scrollTop = chatBody.scrollHeight;
    }
  }
});
