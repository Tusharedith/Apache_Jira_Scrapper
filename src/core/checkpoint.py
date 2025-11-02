import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

class CheckpointManager:
    """Manages checkpoint state for resumable scraping."""
    
    def __init__(self, checkpoint_path: Path):
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_path: Path to checkpoint file
        """
        self.checkpoint_path = checkpoint_path
        self.state = self._load_checkpoint()
    
    def _load_checkpoint(self) -> Dict[str, Any]:
        if self.checkpoint_path.exists():
            try:
                with open(self.checkpoint_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load checkpoint: {e}")
                return self._create_initial_state()
        return self._create_initial_state()
    
    def _create_initial_state(self) -> Dict[str, Any]:
        return {
            'project': '',
            'last_issue_key': None,
            'last_start_at': 0,
            'total_issues_scraped': 0,
            'last_updated': None,
            'completed': False,
            'errors': []
        }
    
    def save_checkpoint(self, **kwargs):
        """
        Save current state to checkpoint file.
        
        Args:
            **kwargs: State fields to update
        """
        self.state.update(kwargs)
        self.state['last_updated'] = datetime.now().isoformat()
        
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(self.checkpoint_path, 'w', encoding='utf-8') as f:
                json.dump(self.state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error saving checkpoint: {e}")
    
    def get_last_position(self) -> int:
        return self.state.get('last_start_at', 0)
    
    def get_total_scraped(self) -> int:
        return self.state.get('total_issues_scraped', 0)
    
    def is_completed(self) -> bool:
        return self.state.get('completed', False)
    
    def mark_completed(self):
        self.save_checkpoint(completed=True)
    
    def reset(self):
        self.state = self._create_initial_state()
        if self.checkpoint_path.exists():
            self.checkpoint_path.unlink()
    
    def add_error(self, error_msg: str):
        errors = self.state.get('errors', [])
        errors.append({
            'timestamp': datetime.now().isoformat(),
            'message': error_msg
        })
        self.save_checkpoint(errors=errors)
