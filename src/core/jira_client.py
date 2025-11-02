import time
import requests
from typing import Dict, List, Optional, Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
import logging

from .config import Config

class JiraAPIClient:
    """Client for interacting with Jira REST API."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize Jira API client.
        
        Args:
            logger: Logger instance for logging
        """
        self.base_url = Config.JIRA_BASE_URL
        self.session = requests.Session()
        self.logger = logger or logging.getLogger(__name__)
        
        auth = Config.get_auth()
        if auth:
            self.session.auth = auth
            self.logger.info("Using authenticated requests")
        
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        
        self.rate_limit = Config.RATE_LIMIT
        self.last_request_time = 0
    
    def _rate_limit_wait(self):
        if self.rate_limit > 0:
            elapsed = time.time() - self.last_request_time
            wait_time = 1.0 / self.rate_limit
            if elapsed < wait_time:
                time.sleep(wait_time - elapsed)
        self.last_request_time = time.time()
    
    @retry(
        stop=stop_after_attempt(Config.MAX_RETRIES),
        wait=wait_exponential(multiplier=Config.RETRY_BACKOFF, min=1, max=60),
        retry=retry_if_exception_type((
            requests.exceptions.RequestException,
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError
        )),
        before_sleep=before_sleep_log(logging.getLogger(__name__), logging.WARNING)
    )
    def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict:
        """
        Make an API request with retries and error handling.
        
        Args:
            endpoint: API endpoint path
            params: Query parameters
            
        Returns:
            JSON response as dictionary
            
        Raises:
            requests.exceptions.RequestException: On request failure
        """
        self._rate_limit_wait()
        
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.session.get(
                url,
                params=params,
                timeout=Config.TIMEOUT
            )
            
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                self.logger.warning(f"Rate limited. Waiting {retry_after} seconds...")
                time.sleep(retry_after)
                return self._make_request(endpoint, params)
            
            if 500 <= response.status_code < 600:
                self.logger.error(f"Server error {response.status_code}: {response.text[:200]}")
                response.raise_for_status()
            
            if 400 <= response.status_code < 500:
                self.logger.error(f"Client error {response.status_code}: {response.text[:200]}")
                response.raise_for_status()
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.Timeout:
            self.logger.error(f"Request timeout for {url}")
            raise
        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"Connection error: {e}")
            raise
        except requests.exceptions.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON response: {e}")
            raise requests.exceptions.RequestException("Invalid JSON response")
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            raise
    
    def search_issues(
        self,
        project: str,
        start_at: int = 0,
        max_results: int = None
    ) -> Dict:
        """
        Search for issues in a project using JQL.
        
        Args:
            project: Project key (e.g., 'SPARK')
            start_at: Starting index for pagination
            max_results: Maximum number of results per page
            
        Returns:
            Dictionary containing issues and metadata
        """
        if max_results is None:
            max_results = Config.ISSUES_PER_PAGE
        
        jql = f'project = {project} ORDER BY created DESC'
        
        params = {
            'jql': jql,
            'startAt': start_at,
            'maxResults': max_results,
            'fields': ','.join(Config.JIRA_FIELDS),
            'expand': 'renderedFields'
        }
        
        self.logger.info(f"Searching issues for {project} (start: {start_at}, max: {max_results})")
        
        try:
            return self._make_request(Config.JIRA_SEARCH_ENDPOINT, params)
        except Exception as e:
            self.logger.error(f"Failed to search issues: {e}")
            raise
    
    def get_issue(self, issue_key: str) -> Dict:
        """
        Get detailed information about a specific issue.
        
        Args:
            issue_key: Issue key (e.g., 'SPARK-12345')
            
        Returns:
            Dictionary containing issue details
        """
        endpoint = f"{Config.JIRA_API_PATH}/issue/{issue_key}"
        params = {
            'fields': ','.join(Config.JIRA_FIELDS),
            'expand': 'renderedFields'
        }
        
        self.logger.debug(f"Fetching issue {issue_key}")
        
        try:
            return self._make_request(endpoint, params)
        except Exception as e:
            self.logger.error(f"Failed to fetch issue {issue_key}: {e}")
            raise
    
    def get_issue_comments(self, issue_key: str) -> List[Dict]:
        """
        Get comments for a specific issue.
        
        Args:
            issue_key: Issue key
            
        Returns:
            List of comment dictionaries
        """
        endpoint = f"{Config.JIRA_API_PATH}/issue/{issue_key}/comment"
        
        try:
            response = self._make_request(endpoint)
            return response.get('comments', [])
        except Exception as e:
            self.logger.warning(f"Failed to fetch comments for {issue_key}: {e}")
            return []
    
    def close(self):
        """Close the session."""
        self.session.close()
