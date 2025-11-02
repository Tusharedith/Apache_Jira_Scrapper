import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent / 'src'))

from core.scraper import JiraScraper
from core.config import Config

if __name__ == "__main__":
    if len(sys.argv) > 1:
        projects = sys.argv[1].split(',')
    else:
        projects = Config.JIRA_PROJECTS
    
    print(f"Starting scraping for projects: {', '.join(projects)}")
    
    for project in projects:
        print(f"\nScraping {project}...")
        scraper = JiraScraper(project.strip())
        scraper.scrape(resume=True)
    
    print("\nScraping completed!")
