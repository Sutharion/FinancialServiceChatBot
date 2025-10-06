class FinancialAssistantClient {
  constructor() {
    this.ws = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000;
    this.isConnected = false;
    this.messageQueue = [];
    
    this.connect();
  }

  connect() {
    try {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/ws`;
      
      console.log('🔌 Connecting to WebSocket:', wsUrl);
      this.ws = new WebSocket(wsUrl);
      
      this.setupEventHandlers();
    } catch (error) {
      console.error('❌ WebSocket connection error:', error);
      this.handleConnectionError();
    }
  }

  setupEventHandlers() {
    this.ws.onopen = () => {
      console.log('✅ WebSocket connected');
      this.isConnected = true;
      this.reconnectAttempts = 0;
      this.updateConnectionStatus('connected');
      
      // Send any queued messages
      this.flushMessageQueue();
    };

    this.ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        this.handleServerMessage(message);
      } catch (error) {
        console.error('❌ Error parsing server message:', error);
      }
    };

    this.ws.onclose = (event) => {
      console.log('🔌 WebSocket disconnected:', event.code, event.reason);
      this.isConnected = false;
      this.updateConnectionStatus('disconnected');
      
      // Attempt to reconnect if not a normal closure
      if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
        this.attemptReconnect();
      }
    };

    this.ws.onerror = (error) => {
      console.error('❌ WebSocket error:', error);
      this.handleConnectionError();
    };
  }

  attemptReconnect() {
    this.reconnectAttempts++;
    this.updateConnectionStatus('connecting');
    
    console.log(`🔄 Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
    
    setTimeout(() => {
      this.connect();
    }, this.reconnectDelay * this.reconnectAttempts);
  }

  handleConnectionError() {
    this.isConnected = false;
    this.updateConnectionStatus('disconnected');
    
    // Show error message to user
    if (window.ui) {
      window.ui.addMessage('error', 'Connection lost. Please refresh the page to reconnect.');
    }
  }

  updateConnectionStatus(status) {
    const statusElement = document.getElementById('connectionStatus');
    if (statusElement) {
      statusElement.className = `connection-status ${status}`;
      statusElement.textContent = this.getStatusText(status);
    }
  }

  getStatusText(status) {
    switch (status) {
      case 'connected': return '🟢 Connected';
      case 'disconnected': return '🔴 Disconnected';
      case 'connecting': return '🟡 Connecting...';
      default: return '❓ Unknown';
    }
  }

  sendMessage(text) {
    const message = {
      type: 'user_message',
      text: text,
      timestamp: new Date().toISOString()
    };

    if (this.isConnected) {
      this.ws.send(JSON.stringify(message));
      console.log('📤 Sent message:', text);
    } else {
      // Queue message for later sending
      this.messageQueue.push(message);
      console.log('📝 Queued message (not connected):', text);
    }
  }

  flushMessageQueue() {
    while (this.messageQueue.length > 0) {
      const message = this.messageQueue.shift();
      this.ws.send(JSON.stringify(message));
      console.log('📤 Sent queued message:', message.text);
    }
  }

  handleServerMessage(message) {
    console.log('📨 Received server message:', message);
    
    if (window.ui) {
      switch (message.type) {
        case 'system':
          window.ui.addMessage('system', message.content);
          break;
        case 'assistant':
          window.ui.addMessage('assistant', message.content);
          break;
        case 'typing':
          window.ui.showTypingIndicator(message.content);
          break;
        case 'error':
          window.ui.addMessage('error', message.content);
          break;
        default:
          console.warn('Unknown message type:', message.type);
      }
    }
  }

  disconnect() {
    if (this.ws) {
      this.ws.close(1000, 'Client disconnecting');
    }
  }
}

// Initialize the client when the page loads
window.addEventListener('DOMContentLoaded', () => {
  window.client = new FinancialAssistantClient();
});
