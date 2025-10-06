const OpenAI = require('openai');
const { ToolExecutor } = require('./toolExecutor');
const { PostgresClient } = require('../database/postgresClient');
const fs = require('fs');
const path = require('path');

class FinancialAssistantServer {
  constructor(wss) {
    this.wss = wss;
    this.openai = new OpenAI({ 
      apiKey: process.env.OPENAI_API_KEY 
    });
    this.toolExecutor = new ToolExecutor();
    this.postgresClient = new PostgresClient();
    
    // Load system prompt and tools
    this.systemPrompt = this.loadSystemPrompt();
    this.toolsDefinition = this.loadToolsDefinition();
    
    this.setupWebSocket();
  }

  loadSystemPrompt() {
    try {
      const systemPromptPath = path.join(__dirname, '../../system_prompt.md');
      return fs.readFileSync(systemPromptPath, 'utf8');
    } catch (error) {
      console.error('Error loading system prompt:', error);
      return 'You are a financial services assistant specialized in analyzing Indian stock markets.';
    }
  }

  loadToolsDefinition() {
    try {
      const toolsPath = path.join(__dirname, '../../tools_definition.json');
      const toolsData = fs.readFileSync(toolsPath, 'utf8');
      return JSON.parse(toolsData);
    } catch (error) {
      console.error('Error loading tools definition:', error);
      return { tools: [] };
    }
  }

  setupWebSocket() {
    this.wss.on('connection', (ws, req) => {
      console.log('🔌 New client connected');
      
      // Initialize conversation history for this connection
      ws.conversationHistory = [];
      
      ws.on('message', async (data) => {
        try {
          const message = JSON.parse(data);
          await this.handleUserMessage(ws, message);
        } catch (error) {
          console.error('Error handling message:', error);
          this.sendError(ws, 'Invalid message format');
        }
      });

      ws.on('close', () => {
        console.log('🔌 Client disconnected');
      });

      ws.on('error', (error) => {
        console.error('WebSocket error:', error);
      });

      // Send welcome message
      this.sendMessage(ws, {
        type: 'system',
        content: 'Welcome to the Financial Services Assistant! I can help you analyze Indian stock markets, company financials, and investment research. What would you like to know?'
      });
    });
  }

  async handleUserMessage(ws, message) {
    if (message.type !== 'user_message') {
      return;
    }

    const userText = message.text;
    console.log('📨 Received user message:', userText);

    // Add user message to conversation history
    ws.conversationHistory.push({
      role: 'user',
      content: userText
    });

    try {
      // Send typing indicator
      this.sendMessage(ws, {
        type: 'typing',
        content: 'Analyzing your request...'
      });

      // Process with OpenAI and tools
      const response = await this.processWithTools(ws.conversationHistory, userText);
      
      // Add assistant response to conversation history
      ws.conversationHistory.push({
        role: 'assistant',
        content: response
      });

      // Send final response
      this.sendMessage(ws, {
        type: 'assistant',
        content: response
      });

    } catch (error) {
      console.error('Error processing message:', error);
      this.sendError(ws, 'Sorry, I encountered an error processing your request. Please try again.');
    }
  }

  async processWithTools(conversationHistory, userMessage) {
    const maxIterations = 5;
    let iteration = 0;
    let toolsExecuted = [];

    while (iteration < maxIterations) {
      console.log(`🔄 Processing iteration ${iteration + 1}`);

      // Create messages array with system prompt and conversation history
      const messages = [
        { role: 'system', content: this.systemPrompt },
        ...conversationHistory.slice(0, -1), // Exclude the current user message
        { role: 'user', content: userMessage }
      ];

      // Add tool results from previous iterations
      if (toolsExecuted.length > 0) {
        toolsExecuted.forEach(toolResult => {
          messages.push({
            role: 'tool',
            content: JSON.stringify(toolResult),
            tool_call_id: toolResult.tool_call_id
          });
        });
      }

      try {
        const completion = await this.openai.chat.completions.create({
          model: "gpt-4",
          messages: messages,
          tools: this.toolsDefinition,
          tool_choice: "auto",
          temperature: 0.1
        });

        const message = completion.choices[0].message;
        const toolCalls = message.tool_calls;

        // If no tool calls, return the content
        if (!toolCalls || toolCalls.length === 0) {
          return message.content || 'I apologize, but I was unable to generate a response.';
        }

        // Execute all tool calls
        console.log(`🔧 Executing ${toolCalls.length} tool(s)`);
        const toolResults = await Promise.all(
          toolCalls.map(async (toolCall) => {
            const result = await this.toolExecutor.executeTool(
              toolCall.function.name,
              JSON.parse(toolCall.function.arguments),
              this.postgresClient
            );
            return {
              ...result,
              tool_call_id: toolCall.id
            };
          })
        );

        toolsExecuted.push(...toolResults);
        iteration++;

        // If this is the last iteration, synthesize results
        if (iteration >= maxIterations) {
          return this.synthesizeResults(toolsExecuted);
        }

      } catch (error) {
        console.error('Error in OpenAI API call:', error);
        throw error;
      }
    }

    return this.synthesizeResults(toolsExecuted);
  }

  synthesizeResults(toolsExecuted) {
    if (toolsExecuted.length === 0) {
      return 'I was unable to gather the necessary information to answer your question.';
    }

    // Simple synthesis - in a real implementation, you might want to use OpenAI again
    // to synthesize the tool results into a coherent response
    let response = 'Based on my analysis, here are the key findings:\n\n';
    
    toolsExecuted.forEach((result, index) => {
      if (result.success) {
        response += `**Finding ${index + 1}:**\n`;
        response += `Tool: ${result.tool_name}\n`;
        response += `Result: ${JSON.stringify(result.data, null, 2)}\n\n`;
      } else {
        response += `**Error in tool ${index + 1}:** ${result.error}\n\n`;
      }
    });

    return response;
  }

  sendMessage(ws, message) {
    if (ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({
        ...message,
        timestamp: new Date().toISOString()
      }));
    }
  }

  sendError(ws, errorMessage) {
    this.sendMessage(ws, {
      type: 'error',
      content: errorMessage
    });
  }
}

module.exports = { FinancialAssistantServer };
