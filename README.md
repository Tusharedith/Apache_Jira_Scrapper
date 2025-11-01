# Apache Jira Data Scraping Pipeline

A production-ready web scraping system for extracting public issue data from Apache's Jira instance using REST API and transforming it into structured JSONL format suitable for training Large Language Models.

## 🎯 Features

- **REST API Integration**: Uses Jira REST API v2 (not HTML scraping) for reliable data extraction
- **Fault Tolerant**: Automatic retries with exponential backoff, checkpoint-based resumability
- **Rate Limiting**: Configurable rate limiting to respect API limits
- **Data Transformation**: Cleans and structures data with derived ML tasks (summarization, classification, Q&A)
- **Scalable**: Scrapes ALL available issues from any project (no limits)
- **Error Handling**: Comprehensive handling of network failures, malformed data, and edge cases

## 🏗️ Architecture

```
┌─────────────────┐
│   Main Script   │
│   (scraper.py)  │
└────────┬────────┘
         │
         ├──────────────────┬───────────────┬─────────────────┐
         ▼                  ▼               ▼                 ▼
┌─────────────────┐  ┌──────────────┐  ┌─────────────┐  ┌─────────────┐
│  JiraAPIClient  │  │  Checkpoint  │  │ Transformer │  │   Logger    │
│  (API calls,    │  │  Manager     │  │  (Data      │  │  (Logging)  │
│   rate limit,   │  │  (State      │  │   cleaning, │  │             │
│   retries)      │  │   tracking)  │  │   tasks)    │  │             │
└─────────────────┘  └──────────────┘  └─────────────┘  └─────────────┘
```

## 📋 Installation

1. **Clone or download the project**
   ```bash
   cd Scrapping_Project
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure (optional)**
   ```bash
   # Copy example configuration
   copy .env.example .env   # Windows
   cp .env.example .env     # Linux/Mac
   
   # Edit .env to change projects or settings
   ```

## ⚙️ Configuration

Edit `.env` file to customize:

```bash
# Projects to scrape (comma-separated)
JIRA_PROJECTS=HARMONY,KAFKA,BEAM

# Issues per API request (higher = faster, but more memory)
ISSUES_PER_PAGE=100

# Rate limit (requests per second)
RATE_LIMIT=2
```

## 🚀 Usage

### Scrape All Issues (Default)

```bash
python scraper.py
```

This will scrape **ALL available issues** from HARMONY, KAFKA, and BEAM projects.

### Scrape Specific Projects

```bash
python scraper.py FLINK,CASSANDRA,HIVE
```

### Resume After Interruption

The scraper automatically saves checkpoints. Just run again:
```bash
python scraper.py
```

### Analyze Results

```bash
python examples/analyze_data.py
```

## 📊 Output Format

JSONL files are created in `output/` directory:

```json
{
  "metadata": {
    "issue_key": "HARMONY-12345",
    "title": "Issue title",
    "project": "HARMONY",
    "issue_type": "Bug",
    "status": "Resolved",
    "priority": "Major",
    "reporter": {...},
    "assignee": {...},
    "created": "2024-01-15T10:30:00.000+0000",
    "labels": [...],
    "components": [...]
  },
  "description": "Cleaned description text",
  "comments": [{...}],
  "derived_tasks": [
    {
      "task_type": "summarization",
      "input": "...",
      "instruction": "Summarize the following software issue..."
    },
    {
      "task_type": "classification",
      "input": "...",
      "labels": {"issue_type": "Bug", "priority": "Major"}
    },
    {
      "task_type": "question_answering",
      "question": "...",
      "answer": "..."
    }
  ]
}
```

## Error Handling

The scraper handles:
- Connection timeouts & network failures
- Rate limiting (HTTP 429) with automatic retry
- Server errors (5xx) with exponential backoff
- Malformed JSON and missing fields
- User interruptions (Ctrl+C) with checkpoint save
- Empty or null values

## 📁 Project Structure

```
Scrapping_Project/
├── config.py              # Configuration management
├── logger.py              # Logging utilities  
├── checkpoint.py          # State management
├── jira_client.py         # API client with retries
├── transformer.py         # Data transformation
├── scraper.py             # Main orchestrator
├── setup_check.py         # Environment verification
├── requirements.txt       # Dependencies
├── .env.example          # Config template
├── examples/             # Example scripts
├── tests/                # Unit tests
├── output/               # JSONL output (auto-created)
├── checkpoints/          # Resume state (auto-created)
└── logs/                 # Log files (auto-created)
```

## 🎓 Technical Approach

### Why REST API over HTML Scraping?

- **More Reliable**: Stable, documented API endpoints
- **Better Performance**: Direct JSON access, no DOM parsing
- **Official Support**: Less likely to break with UI changes
- **Easier Pagination**: Built-in startAt/maxResults parameters
- **Structured Data**: No need for complex HTML parsing

### Key Optimizations

1. **Batch Processing**: Processes 100 issues per API call
2. **Streaming Output**: Constant memory usage regardless of dataset size
3. **Checkpoint System**: Resume from last successful batch
4. **Exponential Backoff**: Smart retries for transient failures
5. **Rate Limiting**: Respects API limits automatically

## 🔧 Troubleshooting

### Import Errors
```bash
pip install -r requirements.txt
```

### API Connection Failed
- Check internet connection
- Verify https://issues.apache.org/jira is accessible
- Check firewall settings

### Rate Limited
The scraper handles HTTP 429 automatically. You can also:
- Reduce `RATE_LIMIT` in `.env`
- Add Jira credentials for higher limits

## 📞 Support

- Check logs in `logs/` directory
- Review checkpoint state in `checkpoints/`
- Run setup check: `python setup_check.py`

---

**Built with Python for efficient, fault-tolerant data scraping**
