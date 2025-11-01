import re
from typing import Dict, List, Any, Optional
from datetime import datetime
from html import unescape
import json

class DataTransformer:
    """Transform raw Jira data into structured format for LLM training."""
    
    @staticmethod
    def clean_text(text: Optional[str]) -> str:
        """
        Clean and normalize text content.
        
        Args:
            text: Raw text content
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        text = unescape(text)
        
        text = re.sub(r'\{code[:\w]*\}.*?\{code\}', '[CODE_BLOCK]', text, flags=re.DOTALL)
        text = re.sub(r'\{quote\}.*?\{quote\}', '', text, flags=re.DOTALL)
        text = re.sub(r'\{noformat\}.*?\{noformat\}', '', text, flags=re.DOTALL)
        text = re.sub(r'\{color[:\w#]*\}(.*?)\{color\}', r'\1', text)
        text = re.sub(r'h(\d)\.\s*', r'### ', text)
        text = re.sub(r'\*(\w[^*]*)\*', r'**\1**', text)
        text = re.sub(r'_(\w[^_]*)_', r'*\1*', text)
        text = re.sub(r'\[([^\]]+)\|([^\]]+)\]', r'[\1](\2)', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        return text.strip()
    
    @staticmethod
    def extract_user_info(user_data: Optional[Dict]) -> Dict[str, str]:
        """
        Extract user information safely.
        
        Args:
            user_data: Raw user data from API
            
        Returns:
            Dictionary with user information
        """
        if not user_data:
            return {'name': 'Unknown', 'display_name': 'Unknown'}
        
        return {
            'name': user_data.get('name', 'Unknown'),
            'display_name': user_data.get('displayName', 'Unknown'),
            'email': user_data.get('emailAddress', '')
        }
    
    @staticmethod
    def extract_metadata(issue: Dict) -> Dict[str, Any]:
        """
        Extract metadata from issue.
        
        Args:
            issue: Raw issue data
            
        Returns:
            Structured metadata dictionary
        """
        fields = issue.get('fields', {})
        
        metadata = {
            'issue_key': issue.get('key', ''),
            'issue_id': issue.get('id', ''),
            'title': fields.get('summary', ''),
            'project': fields.get('project', {}).get('key', ''),
            'project_name': fields.get('project', {}).get('name', ''),
            'issue_type': fields.get('issuetype', {}).get('name', ''),
            'status': fields.get('status', {}).get('name', ''),
            'priority': fields.get('priority', {}).get('name', 'Unknown'),
            'resolution': fields.get('resolution', {}).get('name', '') if fields.get('resolution') else None,
            'reporter': DataTransformer.extract_user_info(fields.get('reporter')),
            'assignee': DataTransformer.extract_user_info(fields.get('assignee')),
            'created': fields.get('created', ''),
            'updated': fields.get('updated', ''),
            'resolved': fields.get('resolutiondate', ''),
            'labels': fields.get('labels', []),
            'components': [c.get('name', '') for c in fields.get('components', [])],
            'fix_versions': [v.get('name', '') for v in fields.get('fixVersions', [])]
        }
        
        return metadata
    
    @staticmethod
    def extract_description(issue: Dict) -> str:
        """
        Extract and clean issue description.
        
        Args:
            issue: Raw issue data
            
        Returns:
            Cleaned description text
        """
        fields = issue.get('fields', {})
        description = fields.get('description', '')
        return DataTransformer.clean_text(description)
    
    @staticmethod
    def extract_comments(issue: Dict) -> List[Dict[str, str]]:
        """
        Extract and clean comments.
        
        Args:
            issue: Raw issue data
            
        Returns:
            List of comment dictionaries
        """
        fields = issue.get('fields', {})
        comment_data = fields.get('comment', {})
        comments = comment_data.get('comments', [])
        
        extracted_comments = []
        for comment in comments:
            extracted_comments.append({
                'author': DataTransformer.extract_user_info(comment.get('author')),
                'body': DataTransformer.clean_text(comment.get('body', '')),
                'created': comment.get('created', ''),
                'updated': comment.get('updated', '')
            })
        
        return extracted_comments
    
    @staticmethod
    def generate_summarization_task(metadata: Dict, description: str, comments: List[Dict]) -> Dict:
        """
        Generate a summarization task from issue data.
        
        Args:
            metadata: Issue metadata
            description: Issue description
            comments: Issue comments
            
        Returns:
            Summarization task dictionary
        """
        # Combine description and key comments
        full_text = f"Issue: {metadata['title']}\n\n"
        if description:
            full_text += f"Description: {description}\n\n"
        
        # Add first few comments for context
        if comments:
            full_text += "Comments:\n"
            for comment in comments[:5]:  # Limit to first 5 comments
                author = comment['author']['display_name']
                body = comment['body'][:500]  # Limit comment length
                full_text += f"- {author}: {body}\n"
        
        return {
            'task_type': 'summarization',
            'input': full_text.strip(),
            'instruction': 'Summarize the following software issue including the main problem, proposed solutions, and resolution status.',
            'metadata': {
                'issue_key': metadata['issue_key'],
                'project': metadata['project'],
                'status': metadata['status']
            }
        }
    
    @staticmethod
    def generate_classification_task(metadata: Dict, description: str) -> Dict:
        """
        Generate a classification task from issue data.
        
        Args:
            metadata: Issue metadata
            description: Issue description
            
        Returns:
            Classification task dictionary
        """
        text = f"Title: {metadata['title']}\n"
        if description:
            text += f"Description: {description[:1000]}"  # Limit length
        
        return {
            'task_type': 'classification',
            'input': text.strip(),
            'instruction': 'Classify this issue by type, priority, and complexity.',
            'labels': {
                'issue_type': metadata['issue_type'],
                'priority': metadata['priority'],
                'components': metadata['components']
            },
            'metadata': {
                'issue_key': metadata['issue_key'],
                'project': metadata['project']
            }
        }
    
    @staticmethod
    def generate_qna_task(metadata: Dict, description: str, comments: List[Dict]) -> Optional[Dict]:
        """
        Generate Q&A pairs from issue discussions.
        
        Args:
            metadata: Issue metadata
            description: Issue description
            comments: Issue comments
            
        Returns:
            Q&A task dictionary or None if not enough data
        """
        if not comments or len(comments) < 2:
            return None
        
        # Try to find question-answer patterns
        question = f"Issue: {metadata['title']}\n"
        if description:
            question += f"Description: {description[:500]}"
        
        # Use resolution or first substantive comment as answer
        answer = ""
        if metadata.get('resolution') and metadata['status'] in ['Resolved', 'Closed']:
            answer = f"Resolution: {metadata['resolution']}\n"
        
        # Add insights from comments
        for comment in comments[:3]:
            if len(comment['body']) > 100:  # Substantive comments
                answer += f"{comment['body'][:500]}\n"
        
        if not answer:
            return None
        
        return {
            'task_type': 'question_answering',
            'question': question.strip(),
            'answer': answer.strip(),
            'metadata': {
                'issue_key': metadata['issue_key'],
                'project': metadata['project'],
                'status': metadata['status']
            }
        }
    
    @staticmethod
    def transform_issue(issue: Dict) -> Dict[str, Any]:
        """
        Transform a raw issue into structured format with derived tasks.
        
        Args:
            issue: Raw issue data from Jira API
            
        Returns:
            Transformed issue dictionary ready for JSONL export
        """
        try:
            # Extract core components
            metadata = DataTransformer.extract_metadata(issue)
            description = DataTransformer.extract_description(issue)
            comments = DataTransformer.extract_comments(issue)
            
            # Generate derived tasks
            tasks = []
            
            # Summarization task
            summary_task = DataTransformer.generate_summarization_task(
                metadata, description, comments
            )
            tasks.append(summary_task)
            
            # Classification task
            classification_task = DataTransformer.generate_classification_task(
                metadata, description
            )
            tasks.append(classification_task)
            
            # Q&A task (if applicable)
            qna_task = DataTransformer.generate_qna_task(
                metadata, description, comments
            )
            if qna_task:
                tasks.append(qna_task)
            
            # Build final structured output
            transformed = {
                'metadata': metadata,
                'description': description,
                'comments': comments,
                'derived_tasks': tasks,
                'processed_at': datetime.now().isoformat()
            }
            
            return transformed
            
        except Exception as e:
            # Return minimal valid structure on error
            return {
                'metadata': {
                    'issue_key': issue.get('key', 'UNKNOWN'),
                    'error': str(e)
                },
                'description': '',
                'comments': [],
                'derived_tasks': [],
                'processed_at': datetime.now().isoformat()
            }
