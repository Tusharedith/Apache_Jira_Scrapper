from fastapi import FastAPI, BackgroundTasks, HTTPException
from typing import Dict, List
import jsonlines

from core.scraper import JiraScraper
from core.config import Config

app = FastAPI(
    title="Jira Scraper API",
    description="Simple API for scraping Apache Jira projects",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

scraping_status: Dict[str, str] = {}

def scrape_project(project: str):
    try:
        scraping_status[project] = "running"
        scraper = JiraScraper(project)
        scraper.scrape(resume=True)
        scraping_status[project] = "completed"
    except Exception as e:
        scraping_status[project] = f"failed: {str(e)}"

def scrape_all_projects():
    try:
        for project in Config.JIRA_PROJECTS:
            scraping_status[project] = "running"
            scraper = JiraScraper(project)
            scraper.scrape(resume=True)
            scraping_status[project] = "completed"
    except Exception as e:
        for project in Config.JIRA_PROJECTS:
            scraping_status[project] = f"failed: {str(e)}"

@app.get("/")
async def root():
    return {
        "service": "Apache Jira Scraper API",
        "available_projects": Config.JIRA_PROJECTS,
        "endpoints": {
            "scrape_single": "POST /scrape/{project}",
            "scrape_all": "POST /scrape/all",
            "get_single": "GET /get/{project}",
            "get_all": "GET /get/all"
        }
    }

@app.post("/scrape/all")
async def scrape_all(background_tasks: BackgroundTasks):
    background_tasks.add_task(scrape_all_projects)
    
    return {
        "message": f"Scraping started for all projects",
        "projects": Config.JIRA_PROJECTS,
        "status": "started"
    }

@app.post("/scrape/{project}")
async def scrape_single_project(project: str, background_tasks: BackgroundTasks):
    project = project.upper()
    if project not in Config.JIRA_PROJECTS:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{project}' not found. Available: {', '.join(Config.JIRA_PROJECTS)}"
        )
    
    background_tasks.add_task(scrape_project, project)
    
    return {
        "message": f"Scraping started for {project}",
        "project": project,
        "status": "started"
    }

@app.get("/get/all")
async def get_all_data():
    all_data = {}
    
    for project in Config.JIRA_PROJECTS:
        output_file = Config.get_output_path(project)
        
        if output_file.exists():
            total_issues = 0
            issues_with_comments = 0
            
            try:
                with jsonlines.open(output_file) as reader:
                    for issue in reader:
                        total_issues += 1
                        if issue.get('comments'):
                            issues_with_comments += 1
                
                all_data[project] = {
                    "total_issues": total_issues,
                    "issues_with_comments": issues_with_comments,
                    "output_file": str(output_file),
                    "status": scraping_status.get(project, "not started")
                }
            except:
                all_data[project] = {
                    "total_issues": 0,
                    "issues_with_comments": 0,
                    "output_file": str(output_file),
                    "status": "error reading file"
                }
        else:
            all_data[project] = {
                "total_issues": 0,
                "issues_with_comments": 0,
                "output_file": None,
                "status": scraping_status.get(project, "not scraped")
            }
    
    return {
        "projects": all_data,
        "total_projects": len(Config.JIRA_PROJECTS)
    }

@app.get("/get/{project}")
async def get_project_data(project: str, limit: int = None):
    """
    Get data for a specific project.
    
    Args:
        project: Project name (e.g., KAFKA, BEAM, HARMONY)
        limit: Number of issues to return. Default: 5. Use 0 or None for all issues.
    """
    project = project.upper()
    if project not in Config.JIRA_PROJECTS:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{project}' not found. Available: {', '.join(Config.JIRA_PROJECTS)}"
        )
    
    output_file = Config.get_output_path(project)
    if not output_file.exists():
        raise HTTPException(
            status_code=404,
            detail=f"No data found for '{project}'. Run scraping first: POST /scrape/{project.lower()}"
        )
    
    # If limit is None, default to 5 for sample
    if limit is None:
        limit = 5
    
    # If limit is 0 or negative, return all
    return_all = (limit <= 0)
    
    total_issues = 0
    issues_with_comments = 0
    sample_data = []
    
    try:
        with jsonlines.open(output_file) as reader:
            for issue in reader:
                total_issues += 1
                if issue.get('comments'):
                    issues_with_comments += 1
                
                # Add to sample data based on limit
                if return_all or len(sample_data) < limit:
                    sample_data.append(issue)
        
        return {
            "project": project,
            "total_issues": total_issues,
            "issues_with_comments": issues_with_comments,
            "returned_count": len(sample_data),
            "data": sample_data,
            "output_file": str(output_file)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading data: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
