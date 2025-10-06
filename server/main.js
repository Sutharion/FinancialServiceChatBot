require('dotenv').config();
const express = require('express');
const cors = require('cors');
const WebSocket = require('ws');
const http = require('http');
const path = require('path');

const { FinancialAssistantServer } = require('./websocket/websocketServer');
const { PostgresClient } = require('./database/postgresClient');

class MainServer {
  constructor() {
    this.app = express();
    this.httpServer = http.createServer(this.app);
    this.setupExpress();
    this.setupWebSocket();
  }

  setupExpress() {
    // Enable CORS for all routes
    this.app.use(cors());
    
    // Serve static files from client directory
    this.app.use(express.static(path.join(__dirname, '../client')));
    
    // Health check endpoint
    this.app.get('/health', (req, res) => {
      res.json({ status: 'ok', timestamp: new Date().toISOString() });
    });

    // Serve the main HTML file
    this.app.get('/', (req, res) => {
      res.sendFile(path.join(__dirname, '../client/index.html'));
    });
  }

  setupWebSocket() {
    // Create WebSocket server
    this.wss = new WebSocket.Server({ 
      server: this.httpServer,
      path: '/ws'
    });

    // Initialize the financial assistant server
    this.financialAssistant = new FinancialAssistantServer(this.wss);
  }

  start() {
    const port = process.env.HTTP_PORT || 3000;
    this.httpServer.listen(port, () => {
      console.log(`🚀 Financial Services Chat Server running on port ${port}`);
      console.log(`📡 WebSocket server available at ws://localhost:${port}/ws`);
      console.log(`🌐 Web interface available at http://localhost:${port}`);
    });
  }
}

// Start the server
const server = new MainServer();
server.start();

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n🛑 Shutting down server...');
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('\n🛑 Shutting down server...');
  process.exit(0);
});
