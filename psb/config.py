"""
PSB Configuration

Load settings from environment variables, config file, or sensible defaults.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any


class Config:
    """Configuration loader for PSB."""

    def __init__(self):
        self.db_path: str = os.getenv('PSB_DB_PATH', './psb.db')
        self.timezone: str = os.getenv('PSB_TIMEZONE', 'UTC')
        self.full_name: str = os.getenv('PSB_FULL_NAME', 'User')
        self.mood_scale_min: int = 1
        self.mood_scale_max: int = 10
        self.energy_scale_min: int = 1
        self.energy_scale_max: int = 10
        self.config_path: Optional[Path] = self._find_config_file()
        
        if self.config_path and self.config_path.exists():
            self._load_from_file()

    def _find_config_file(self) -> Optional[Path]:
        """Look for config in standard locations."""
        candidates = [
            Path.home() / '.psb' / 'config.json',
            Path.home() / '.psb' / 'psb.json',
            Path('/etc/psb/config.json'),
        ]
        for path in candidates:
            if path.exists():
                return path
        return candidates[0]  # Return first as default location

    def _load_from_file(self) -> None:
        """Load config from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
                self.db_path = data.get('db_path', self.db_path)
                self.timezone = data.get('timezone', self.timezone)
                self.full_name = data.get('full_name', self.full_name)
                self.mood_scale_min = data.get('mood_scale_min', self.mood_scale_min)
                self.mood_scale_max = data.get('mood_scale_max', self.mood_scale_max)
                self.energy_scale_min = data.get('energy_scale_min', self.energy_scale_min)
                self.energy_scale_max = data.get('energy_scale_max', self.energy_scale_max)
        except Exception as e:
            print(f"Warning: Failed to load config from {self.config_path}: {e}")

    def save(self, path: Optional[Path] = None) -> None:
        """Save current config to file."""
        target = path or self.config_path
        target.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            'db_path': self.db_path,
            'timezone': self.timezone,
            'full_name': self.full_name,
            'mood_scale_min': self.mood_scale_min,
            'mood_scale_max': self.mood_scale_max,
            'energy_scale_min': self.energy_scale_min,
            'energy_scale_max': self.energy_scale_max,
        }
        
        with open(target, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"✓ Config saved to {target}")

    def to_dict(self) -> Dict[str, Any]:
        """Return config as dict."""
        return {
            'db_path': self.db_path,
            'timezone': self.timezone,
            'full_name': self.full_name,
            'mood_scale_min': self.mood_scale_min,
            'mood_scale_max': self.mood_scale_max,
            'energy_scale_min': self.energy_scale_min,
            'energy_scale_max': self.energy_scale_max,
        }

    def __repr__(self) -> str:
        return f"<Config db={self.db_path} tz={self.timezone} user={self.full_name}>"


# Global config instance
config = Config()
