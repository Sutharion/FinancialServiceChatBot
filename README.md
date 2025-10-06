# Financial Services Chat Assistant

A WebSocket-based financial assistant that provides real-time analysis of Indian stock markets using OpenAI's chat completions with tool calling, PostgreSQL database, and multi-turn conversation capabilities.

**Backend**: Python with FastAPI and WebSockets  
**Frontend**: JavaScript with modern WebSocket client  
**Data Ingestion**: One-time PDF processing with AI extraction

## Features

- **Real-time WebSocket Communication**: Bidirectional chat interface
- **OpenAI Integration**: GPT-4 with function calling for intelligent responses
- **Custom Tools**: Database queries, company search, financial analysis
- **Multi-turn Conversations**: Maintains conversation history
- **Tool Execution Loop**: Continues executing tools until sufficient information is gathered
- **Modern UI**: Clean, responsive chat interface
- **Document Processing**: AI-powered extraction from financial PDF reports

## Architecture

```
┌─────────────────┐    WebSocket    ┌─────────────────┐
│   Chat Frontend │ ◄─────────────► │  WebSocket      │
│   (HTML/JS)     │                 │  Server         │
└─────────────────┘                 └─────────────────┘
                                              │
                                              ▼
                                    ┌─────────────────┐
                                    │  OpenAI API     │
                                    │  (GPT-4)        │
                                    └─────────────────┘
                                              │
                                              ▼
                                    ┌─────────────────┐
                                    │  PostgreSQL     │
                                    │  Database       │
                                    └─────────────────┘
```

## Quick Start

### 1. Install Dependencies

**Python Dependencies:**
```bash
# Option 1: Using the installer script (recommended)
npm run install-deps

# Option 2: Direct pip install
pip install -r requirements.txt

# Option 3: Using Python installer
python install_deps.py
```

**JavaScript Dependencies (for development):**
```bash
npm install
```

### 2. Environment Setup

Copy the example environment file and configure your settings:

```bash
cp env.example .env
```

Edit `.env` with your credentials:

```env
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=financial_services
DB_USER=your_db_user
DB_PASSWORD=your_db_password

# Server Configuration
WEBSOCKET_PORT=8080
HTTP_PORT=3000
```

### 3. Database Setup

Ensure your PostgreSQL database is running and contains the financial data schema. The system expects tables for:
- `companies` - Company information
- `financials_quarterly` - Quarterly financial data
- `financials_annual` - Annual financial data
- `reports` - Analyst reports
- `valuation_sotp` - Valuation data
- `shareholding` - Shareholding patterns
- `price_performance` - Price performance data

### 4. Start the Server

**Python Server (Recommended):**
```bash
npm start
# or
python app.py
# or
python run_server.py
# or
uvicorn server.main:app --host 0.0.0.0 --port 3000 --reload
```

**JavaScript Server (Alternative):**
```bash
npm run start-js
```

### 5. Access the Application

Open your browser and navigate to:
- **Web Interface**: http://localhost:3000
- **WebSocket**: ws://localhost:3000/ws

## Usage

### Chat Interface

1. **Ask about specific stocks**: "Tell me about Reliance Industries"
2. **Sector analysis**: "What are the top 5 banking stocks by market cap?"
3. **Financial metrics**: "Compare the ROE of IT companies"
4. **Market trends**: "Show me the best performing sectors this quarter"

### Example Queries

- "What are the top 3 banking stocks by market cap with ROE > 15%?"
- "Analyze the financial performance of TCS"
- "Show me the latest analyst reports for HDFC Bank"
- "Compare the revenue growth of IT sector companies"

## Available Tools

The assistant has access to several specialized tools:

1. **Database Query Tool**: Execute SQL queries against the financial database
2. **Company Search**: Find companies by name, ticker, sector, or location
3. **Financial Analysis**: Get company financials, ratios, and metrics
4. **Sector Analysis**: Compare companies within sectors
5. **Analyst Reports**: Retrieve ratings, target prices, and reports
6. **Market Overview**: Get market trends and performance data

## Development

### Project Structure

```
financialServices/
├── server/
│   ├── main.py                   # FastAPI server entry point
│   ├── websocket_server.py       # WebSocket server logic
│   ├── tool_executor.py          # Tool execution engine
│   ├── database/
│   │   └── postgres_client.py    # Async PostgreSQL client
│   └── tools/
│       ├── database_tools.py     # Database query tools
│       ├── search_tools.py       # Company search tools
│       └── (analysis_tools.py removed)
├── client/
│   ├── index.html                # Chat interface
│   ├── websocketClient.js        # WebSocket client
│   └── ui.js                     # UI controller
├── system_prompt.md              # AI system prompt
├── tools_definition.json         # Tool definitions
├── requirements.txt              # Python dependencies
├── start_server.py              # Python startup script
└── package.json                 # NPM scripts
```

### Adding New Tools

1. Define the tool in `tools_definition.json`
2. Implement the tool function in the appropriate tools file
3. Add the tool case to `toolExecutor.js`
4. Test the tool with sample queries

### Customizing the System Prompt

Edit `system_prompt.md` to modify the AI's behavior, capabilities, and response style.

## API Reference

### WebSocket Messages

#### Client to Server
```json
{
  "type": "user_message",
  "text": "What are the top banking stocks?",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

#### Server to Client
```json
{
  "type": "assistant",
  "content": "Based on my analysis...",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Tool Execution Flow

1. User sends message
2. Server processes with OpenAI
3. OpenAI returns tool calls
4. Server executes tools
5. Results fed back to OpenAI
6. Process repeats until complete
7. Final response sent to client

## Document Ingestion

The system includes a one-time document ingestion script to process financial PDF reports and extract structured data using AI.

### Quick Ingestion Setup

```bash
# Automated setup and ingestion
./run_ingestion.sh
```

This will:
- Set up Python environment
- Install dependencies
- Process all PDFs in "FRD Latest Report Updates" folder
- Extract financial data using AI
- Store in database

### Manual Ingestion

```bash
# Navigate to ingestion directory
cd ingestion

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements_ingestion.txt

# Setup environment variables (in project root)
cp ../env.example ../.env
# Edit .env with your credentials

# Run ingestion
python3 ingest_documents.py
```

### What Gets Extracted

- **Company Information**: Name, ticker, sector
- **Report Details**: Date, period, rating, prices
- **Financial Metrics**: Revenue, EBITDA, PAT, margins, ratios
- **Valuation Data**: PE ratios, target prices, expected returns
- **Document Metadata**: Source, analyst, processing status

### Database Schema

The ingestion populates these tables:
- `companies` - Company information
- `document_metadata` - Document processing details
- `reports` - Analyst reports and ratings
- `business_segments` - Segment-wise performance
- `financials_quarterly` - Financial metrics
- `valuation_metrics` - Valuation ratios

See `INGESTION_README.md` for detailed documentation.

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify database credentials in `.env`
   - Ensure database exists

2. **OpenAI API Errors**
   - Verify API key is correct
   - Check API quota and billing
   - Ensure model access permissions

3. **WebSocket Connection Issues**
   - Check firewall settings
   - Verify port availability
   - Check browser console for errors

### Logs

The server provides detailed logging:
- 🔌 WebSocket connections
- 📨 Message handling
- 🔧 Tool execution
- ❌ Error tracking

## Security Considerations

- Database queries are restricted to SELECT statements only
- Input validation on all user messages
- Rate limiting recommended for production
- Use HTTPS/WSS in production environments

## Performance

- Connection pooling for database
- Tool execution optimization
- Message queuing for offline scenarios
- Efficient WebSocket message handling

## License

MIT License - see LICENSE file for details.
