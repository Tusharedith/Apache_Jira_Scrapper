import sys
import jsonlines
from pathlib import Path
from typing import List, Optional
from tqdm import tqdm

from .config import Config
from .logger import setup_logger
from .checkpoint import CheckpointManager
from .jira_client import JiraAPIClient
from .transformer import DataTransformer


class JiraScraper:
    """Main scraper class that orchestrates the data extraction pipeline."""
    
    def __init__(self, project: str):
        """
        Initialize the scraper for a specific project.
        
        Args:
            project: Jira project key (e.g., 'SPARK')
        """
        self.project = project.upper()
        self.logger = setup_logger(f'jira_scraper_{self.project}', Config.LOG_DIR)
        self.client = JiraAPIClient(self.logger)
        self.transformer = DataTransformer()
        self.checkpoint = CheckpointManager(Config.get_checkpoint_path(self.project))
        self.output_path = Config.get_output_path(self.project)
        
        self.logger.info(f"Initialized scraper for project: {self.project}")
        self.logger.info(f"Output path: {self.output_path}")
        self.logger.info(f"Checkpoint path: {self.checkpoint.checkpoint_path}")
    
    def scrape(self, resume: bool = True) -> int:
        """
        Scrape issues from the project.
        
        Args:
            resume: Whether to resume from last checkpoint
            
        Returns:
            Total number of issues scraped
        """
        if not resume:
            self.logger.info("Starting fresh scrape (ignoring checkpoint)")
            self.checkpoint.reset()
        
        if self.checkpoint.is_completed():
            self.logger.info(f"Project {self.project} already completed. Use resume=False to restart.")
            return self.checkpoint.get_total_scraped()
        
        start_at = self.checkpoint.get_last_position() if resume else 0
        total_scraped = self.checkpoint.get_total_scraped() if resume else 0
        
        self.logger.info(f"Starting scrape from position {start_at}")
        self.logger.info(f"Already scraped: {total_scraped} issues")
        
        file_mode = 'a' if resume and self.output_path.exists() else 'w'
        
        try:
            with jsonlines.open(self.output_path, mode=file_mode) as writer:
                while True:
                    try:
                        self.logger.info(f"Fetching issues starting at {start_at}")
                        response = self.client.search_issues(
                            project=self.project,
                            start_at=start_at,
                            max_results=Config.ISSUES_PER_PAGE
                        )
                        
                        issues = response.get('issues', [])
                        total_available = response.get('total', 0)
                        
                        if not issues:
                            self.logger.info("No more issues to fetch")
                            break
                        
                        self.logger.info(f"Fetched {len(issues)} issues (total available: {total_available})")
                        
                        for issue in tqdm(issues, desc=f"Processing {self.project}", unit="issue"):
                            try:
                                transformed = self.transformer.transform_issue(issue)
                                writer.write(transformed)
                                
                                total_scraped += 1
                                
                                if total_scraped % 100 == 0:
                                    self.logger.info(f"Processed {total_scraped} issues")
                                
                            except Exception as e:
                                issue_key = issue.get('key', 'UNKNOWN')
                                self.logger.error(f"Error processing issue {issue_key}: {e}")
                                self.checkpoint.add_error(f"Error processing {issue_key}: {str(e)}")
                                continue
                        
                        start_at += len(issues)
                        self.checkpoint.save_checkpoint(
                            project=self.project,
                            last_start_at=start_at,
                            total_issues_scraped=total_scraped,
                            last_issue_key=issues[-1].get('key') if issues else None
                        )
                        
                        if start_at >= total_available:
                            self.logger.info(f"Reached end of available issues: {total_available}")
                            break
                    
                    except Exception as e:
                        self.logger.error(f"Error in scraping batch: {e}")
                        self.checkpoint.add_error(f"Batch error at {start_at}: {str(e)}")
                        start_at += Config.ISSUES_PER_PAGE
                        continue
            
            self.checkpoint.mark_completed()
            self.logger.info(f"Scraping completed! Total issues: {total_scraped}")
            
            return total_scraped
            
        except KeyboardInterrupt:
            self.logger.warning("Scraping interrupted by user")
            self.logger.info(f"Progress saved. Total scraped: {total_scraped}")
            return total_scraped
        
        except Exception as e:
            self.logger.error(f"Fatal error during scraping: {e}")
            self.checkpoint.add_error(f"Fatal error: {str(e)}")
            raise
        
        finally:
            self.client.close()
    
    def get_stats(self) -> dict:
        """
        Get statistics about the scraping process.
        
        Returns:
            Dictionary with statistics
        """
        stats = {
            'project': self.project,
            'total_scraped': self.checkpoint.get_total_scraped(),
            'completed': self.checkpoint.is_completed(),
            'last_position': self.checkpoint.get_last_position(),
            'output_file': str(self.output_path),
            'file_exists': self.output_path.exists()
        }
        
        if self.output_path.exists():
            stats['file_size_mb'] = self.output_path.stat().st_size / (1024 * 1024)
        
        return stats


def scrape_projects(projects: List[str] = None, resume: bool = True):
    """
    Scrape multiple projects sequentially.
    
    Args:
        projects: List of project keys to scrape (defaults to Config.JIRA_PROJECTS)
        resume: Whether to resume from checkpoints
    """
    if projects is None:
        projects = Config.JIRA_PROJECTS
    
    logger = setup_logger('main', Config.LOG_DIR)
    logger.info(f"Starting scraping for projects: {', '.join(projects)}")
    
    results = {}
    
    for project in projects:
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping project: {project}")
        logger.info(f"{'='*60}\n")
        
        try:
            scraper = JiraScraper(project)
            total_scraped = scraper.scrape(resume=resume)
            stats = scraper.get_stats()
            
            results[project] = {
                'status': 'success',
                'total_scraped': total_scraped,
                'stats': stats
            }
            
            logger.info(f"\nProject {project} completed:")
            logger.info(f"  - Issues scraped: {total_scraped}")
            logger.info(f"  - Output file: {stats['output_file']}")
            if 'file_size_mb' in stats:
                logger.info(f"  - File size: {stats['file_size_mb']:.2f} MB")
            
        except Exception as e:
            logger.error(f"Failed to scrape project {project}: {e}")
            results[project] = {
                'status': 'failed',
                'error': str(e)
            }
    
    # Print summary
    logger.info(f"\n{'='*60}")
    logger.info("SCRAPING SUMMARY")
    logger.info(f"{'='*60}")
    
    for project, result in results.items():
        status = result['status']
        if status == 'success':
            logger.info(f"✓ {project}: {result['total_scraped']} issues scraped")
        else:
            logger.error(f"✗ {project}: Failed - {result.get('error', 'Unknown error')}")
    
    return results


if __name__ == '__main__':
    # Allow command-line arguments for projects
    if len(sys.argv) > 1:
        projects = sys.argv[1].split(',')
    else:
        projects = None
    
    try:
        scrape_projects(projects=projects, resume=True)
    except KeyboardInterrupt:
        print("\n\nScraping interrupted by user. Progress has been saved.")
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)
