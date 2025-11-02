# Apache Jira Data Scraping Pipeline

A production-ready web scraping system for extracting public issue data from Apache's Jira instance using REST API and transforming it into structured JSONL format suitable for training Large Language Models.

## 🎯 Features

- **REST API Integration**: Uses Jira REST API v2 (not HTML scraping) for reliable data extraction
- **FastAPI Server**: Simple REST endpoints for remote scraping and data retrieval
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

### Option 1: Command Line Interface

#### Scrape All Issues (Default)

```bash
python main.py
```

This will scrape **ALL available issues** from HARMONY, KAFKA, and BEAM projects.

#### Scrape Specific Projects

```bash
python main.py KAFKA,HARMONY
```

#### Resume After Interruption

The scraper automatically saves checkpoints. Just run again:
```bash
python main.py
```

### Option 2: FastAPI Server (Recommended)

#### Start the API Server

```bash
python start_api.py
```

Server will start on: `http://127.0.0.1:8000`

#### API Endpoints

**Scraping (Background Tasks):**
```bash
# Scrape specific projects
POST http://127.0.0.1:8000/scrape/kafka
POST http://127.0.0.1:8000/scrape/harmony
POST http://127.0.0.1:8000/scrape/beam

# Scrape all projects at once
POST http://127.0.0.1:8000/scrape/all
```

**Get Data:**
```bash
# Get 5 sample issues (default)
GET http://127.0.0.1:8000/get/kafka
GET http://127.0.0.1:8000/get/harmony
GET http://127.0.0.1:8000/get/beam

# Get custom number of issues
GET http://127.0.0.1:8000/get/kafka?limit=10    # Get 10 issues
GET http://127.0.0.1:8000/get/kafka?limit=100   # Get 100 issues
GET http://127.0.0.1:8000/get/kafka?limit=0     # Get ALL issues

# Get summary of all projects
GET http://127.0.0.1:8000/get/all
```

**Root Endpoint:**
```bash
GET http://127.0.0.1:8000/                      # API info and available endpoints
```

#### Interactive API Documentation

Visit `http://127.0.0.1:8000/docs` for Swagger UI with interactive testing

#### Postman Testing

**Quick Test Flow:**
1. **Start server**: `python start_api.py`
2. **Scrape a project**: `POST http://127.0.0.1:8000/scrape/kafka`
3. **Check data**: `GET http://127.0.0.1:8000/get/kafka`

**Available Endpoints:**
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/scrape/kafka` | Start scraping KAFKA project (background) |
| POST | `/scrape/all` | Start scraping all projects (background) |
| GET | `/get/kafka` | Get KAFKA data (default: 5 samples) |
| GET | `/get/kafka?limit=100` | Get 100 KAFKA issues |
| GET | `/get/kafka?limit=0` | Get ALL KAFKA issues |
| GET | `/get/all` | Get summary of all projects |
| GET | `/` | API info and available endpoints |

**Example Request - Start Scraping:**
```bash
POST http://127.0.0.1:8000/scrape/kafka
```

**Response:**
```json
{
  "message": "Scraping started for KAFKA",
  "project": "KAFKA",
  "status": "started"
}
```

**Example Request - Get Data:**
```bash
GET http://127.0.0.1:8000/get/kafka?limit=10
```

**Response:**
```json
{
  "project": "KAFKA",
  "total_issues": 18585,
  "issues_with_comments": 8234,
  "returned_count": 10,
  "data": [
    {
      "metadata": {
        "issue_key": "KAFKA-12345",
        "title": "Issue title",
        "project": "KAFKA",
        "issue_type": "Bug",
        "status": "Resolved",
        "priority": "Major"
      },
      "description": "...",
      "comments": [...],
      "derived_tasks": [...]
    }
  ],
  "output_file": "D:\\Scrapping_Project\\output\\KAFKA_issues.jsonl"
}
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
├── src/
│   ├── core/                  # Core scraping modules
│   │   ├── scraper.py         # Main orchestrator
│   │   ├── jira_client.py     # API client with retries
│   │   ├── transformer.py     # Data transformation
│   │   ├── checkpoint.py      # State management
│   │   ├── config.py          # Configuration
│   │   └── logger.py          # Logging utilities
│   └── api/                   # FastAPI application
│       └── api.py             # API endpoints & routes
├── main.py                    # CLI entry point
├── start_api.py               # API server entry point
├── requirements.txt           # Dependencies
├── .env.example               # Config template
├── .env                       # Your configuration (create from .env.example)
├── output/                    # JSONL output files (auto-created)
│   ├── KAFKA_issues.jsonl
│   ├── BEAM_issues.jsonl
│   └── HARMONY_issues.jsonl
├── checkpoints/               # Resume state (auto-created)
│   ├── KAFKA_checkpoint.json
│   ├── BEAM_checkpoint.json
│   └── HARMONY_checkpoint.json
└── logs/                      # Log files (auto-created)
    ├── jira_scraper_KAFKA.log
    ├── jira_scraper_BEAM.log
    └── jira_scraper_HARMONY.log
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


**Built with Python for efficient, fault-tolerant data scraping**
