class ChatUI {
  constructor() {
    this.chatMessages = document.getElementById('chatMessages');
    this.messageInput = document.getElementById('messageInput');
    this.sendButton = document.getElementById('sendButton');
    this.chatForm = document.getElementById('chatForm');
    
    this.setupEventListeners();
    this.addWelcomeMessage();
  }

  setupEventListeners() {
    // Form submission
    this.chatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      this.handleSendMessage();
    });

    // Enter key handling
    this.messageInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        this.handleSendMessage();
      }
    });

    // Auto-resize input
    this.messageInput.addEventListener('input', () => {
      this.autoResizeInput();
    });

    // Focus input on load
    this.messageInput.focus();
  }

  handleSendMessage() {
    const message = this.messageInput.value.trim();
    
    if (!message) {
      return;
    }

    // Add user message to UI
    this.addMessage('user', message);
    
    // Clear input
    this.messageInput.value = '';
    this.autoResizeInput();
    
    // Disable send button
    this.setSendButtonState(false);
    
    // Send message to server
    if (window.client) {
      window.client.sendMessage(message);
    } else {
      this.addMessage('error', 'Not connected to server. Please refresh the page.');
    }
  }

  addMessage(type, content, timestamp = null) {
    const messageElement = document.createElement('div');
    messageElement.className = `message ${type}`;
    
    if (type === 'typing') {
      messageElement.innerHTML = `
        <div class="typing-indicator">
          ${content}
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      `;
    } else {
      messageElement.innerHTML = `
        <div>${this.formatMessageContent(content)}</div>
        ${timestamp ? `<div class="timestamp">${this.formatTimestamp(timestamp)}</div>` : ''}
      `;
    }
    
    this.chatMessages.appendChild(messageElement);
    this.scrollToBottom();
  }

  showTypingIndicator(content) {
    // Remove any existing typing indicators
    const existingTyping = this.chatMessages.querySelector('.message.typing');
    if (existingTyping) {
      existingTyping.remove();
    }
    
    this.addMessage('typing', content);
  }

  hideTypingIndicator() {
    const typingIndicator = this.chatMessages.querySelector('.message.typing');
    if (typingIndicator) {
      typingIndicator.remove();
    }
  }

  formatMessageContent(content) {
    // Basic formatting for better readability
    return content
      .replace(/\n/g, '<br>')
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`(.*?)`/g, '<code>$1</code>');
  }

  formatTimestamp(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  scrollToBottom() {
    this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
  }

  autoResizeInput() {
    this.messageInput.style.height = 'auto';
    this.messageInput.style.height = Math.min(this.messageInput.scrollHeight, 100) + 'px';
  }

  setSendButtonState(enabled) {
    this.sendButton.disabled = !enabled;
    this.sendButton.textContent = enabled ? 'Send' : 'Sending...';
  }

  addWelcomeMessage() {
    this.addMessage('system', 'Welcome! I can help you analyze Indian stock markets, company financials, and investment research. Try asking about specific stocks, sector analysis, or market trends.');
  }

  // Public methods for external use
  clearMessages() {
    this.chatMessages.innerHTML = '';
    this.addWelcomeMessage();
  }

  focusInput() {
    this.messageInput.focus();
  }

  setInputValue(value) {
    this.messageInput.value = value;
    this.autoResizeInput();
  }
}

// Initialize UI when DOM is loaded
window.addEventListener('DOMContentLoaded', () => {
  window.ui = new ChatUI();
  
  // Handle connection state changes
  if (window.client) {
    // Override the handleServerMessage to hide typing indicator
    const originalHandleServerMessage = window.client.handleServerMessage;
    window.client.handleServerMessage = function(message) {
      if (message.type === 'assistant' || message.type === 'error') {
        window.ui.hideTypingIndicator();
        window.ui.setSendButtonState(true);
      }
      originalHandleServerMessage.call(this, message);
    };
  }
});
