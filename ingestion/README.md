# Document Ingestion

This directory contains the one-time document ingestion system for processing financial PDF reports and extracting structured data using AI.

## Files

- **`ingest_documents.py`** - Main ingestion script
- **`requirements_ingestion.txt`** - Python dependencies
- **`README.md`** - This documentation

## Quick Start

From the project root directory:

```bash
# Automated setup and ingestion
./run_ingestion.sh
```

Or manually:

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

## What It Does

1. **Processes PDFs** from `../FRD Latest Report Updates/` folder
2. **Extracts text** using PyMuPDF
3. **AI Analysis** using OpenAI GPT to extract structured data
4. **Vectorizes content** for semantic search
5. **Stores data** in PostgreSQL database

## Extracted Data

- **Company Information**: Name, ticker, sector
- **Report Details**: Date, period, rating, prices
- **Financial Metrics**: Revenue, EBITDA, PAT, margins, ratios
- **Valuation Data**: PE ratios, target prices, expected returns
- **Document Metadata**: Source, analyst, processing status

## Database Tables

The script populates these tables:
- `companies` - Company information
- `document_metadata` - Document processing details
- `reports` - Analyst reports and ratings
- `business_segments` - Segment-wise performance
- `financials_quarterly` - Financial metrics
- `valuation_metrics` - Valuation ratios

## Requirements

- Python 3.8+
- PostgreSQL database
- OpenAI API key
- PDF files in `../FRD Latest Report Updates/` folder

## Environment Variables

Required in `.env` file (project root):
```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=financial_services
DB_USER=financial_user
DB_PASSWORD=financial_password
OPENAI_API_KEY=your_openai_api_key
```

## Output

The script provides detailed progress output:
```
[1/20] Processing: Hindalco Industries_20240604.pdf
  📄 Extracting text from Hindalco Industries_20240604.pdf...
  🧠 Vectorizing text...
  🤖 Extracting structured data with AI...
  ✅ Saved to database successfully

📊 Ingestion Summary:
  ✅ Successful: 18
  ❌ Failed: 2
  📄 Total: 20
```

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check PostgreSQL is running
   - Verify credentials in `.env` file
   - Ensure database exists and schema is initialized

2. **OpenAI API Errors**
   - Verify API key is correct
   - Check API quota and billing
   - Ensure internet connection

3. **PDF Processing Issues**
   - Ensure PDF files are not corrupted
   - Check file permissions
   - Verify PyMuPDF installation

4. **Path Issues**
   - Ensure you're running from the project root
   - Check that `FRD Latest Report Updates` folder exists
   - Verify relative paths are correct

### Memory Issues

- Large PDF files may require more memory
- Consider processing files in smaller batches
- Monitor system resources during processing

## Development

### Adding New Fields

To extract additional fields, modify the `extract_structured_fields` function in `ingest_documents.py`:

```python
prompt = f"""
Extract the following financial information from this document text.
Return a JSON object with the extracted fields. If a field is not found, use null.

Document text:
{text[:4000]}

Extract these fields:
- company_name: Company name
- ticker_symbol: Stock ticker symbol
# Add your new fields here
- new_field: Description of new field

Return only valid JSON, no additional text.
"""
```

### Database Schema Updates

If you add new fields, you may need to update the database schema in `../init.sql` and the insertion queries in `ingest_documents.py`.

## Support

For detailed documentation, see `../INGESTION_README.md` in the project root.
