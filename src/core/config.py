import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Base directory is project root (2 levels up from this file)
    BASE_DIR = Path(__file__).parent.parent.parent
    
    JIRA_BASE_URL = os.getenv('JIRA_BASE_URL', 'https://issues.apache.org/jira')
    JIRA_API_PATH = '/rest/api/2'
    JIRA_SEARCH_ENDPOINT = f'{JIRA_API_PATH}/search'
    
    JIRA_PROJECTS = os.getenv('JIRA_PROJECTS', 'HARMONY,KAFKA,BEAM').split(',')
    
    MAX_ISSUES_PER_PROJECT = int(os.getenv('MAX_ISSUES_PER_PROJECT', '999999'))
    ISSUES_PER_PAGE = int(os.getenv('ISSUES_PER_PAGE', '100'))
    MAX_WORKERS = int(os.getenv('MAX_WORKERS', '3'))
    
    RATE_LIMIT = float(os.getenv('RATE_LIMIT', '2'))
    
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '5'))
    RETRY_BACKOFF = float(os.getenv('RETRY_BACKOFF', '2'))
    TIMEOUT = int(os.getenv('TIMEOUT', '30'))
    
    JIRA_USERNAME = os.getenv('JIRA_USERNAME', '')
    JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN', '')
    
    OUTPUT_DIR = BASE_DIR / os.getenv('OUTPUT_DIR', 'output')
    CHECKPOINT_DIR = BASE_DIR / os.getenv('CHECKPOINT_DIR', 'checkpoints')
    LOG_DIR = BASE_DIR / os.getenv('LOG_DIR', 'logs')
    
    OUTPUT_DIR.mkdir(exist_ok=True)
    CHECKPOINT_DIR.mkdir(exist_ok=True)
    LOG_DIR.mkdir(exist_ok=True)
    
    JIRA_FIELDS = [
        'summary',
        'description',
        'status',
        'priority',
        'issuetype',
        'project',
        'reporter',
        'assignee',
        'created',
        'updated',
        'resolutiondate',
        'labels',
        'components',
        'fixVersions',
        'comment',
        'attachment',
        'resolution'
    ]
    
    @classmethod
    def get_auth(cls):
        """Get authentication tuple if credentials are provided."""
        if cls.JIRA_USERNAME and cls.JIRA_API_TOKEN:
            return (cls.JIRA_USERNAME, cls.JIRA_API_TOKEN)
        return None
    
    @classmethod
    def get_checkpoint_path(cls, project: str) -> Path:
        """Get checkpoint file path for a specific project."""
        return cls.CHECKPOINT_DIR / f'{project}_checkpoint.json'
    
    @classmethod
    def get_output_path(cls, project: str) -> Path:
        """Get output JSONL file path for a specific project."""
        return cls.OUTPUT_DIR / f'{project}_issues.jsonl'
