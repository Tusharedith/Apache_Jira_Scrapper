import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent / 'src'))

if __name__ == "__main__":
    import uvicorn
    
    print("=" * 60)
    print("Starting Jira Scraper API Server")
    print("=" * 60)
    print("\nInteractive API Documentation:")
    print("   → Swagger UI: http://127.0.0.1:8000/docs")
    print("   → ReDoc:      http://127.0.0.1:8000/redoc")
    print("\nAPI Endpoints:")
    print("   → POST http://127.0.0.1:8000/scrape/kafka")
    print("   → POST http://127.0.0.1:8000/scrape/all")
    print("   → GET  http://127.0.0.1:8000/get/kafka")
    print("   → GET  http://127.0.0.1:8000/get/all")
    print("\nServer: http://127.0.0.1:8000")
    print("=" * 60)
    print("\nPress Ctrl+C to stop\n")
    
    uvicorn.run(
        "api.api:app",
        app_dir="src",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
