"""
Configuration loader for UAV Deconfliction System
"""

import yaml
import os
from typing import Dict, Any


class Config:
    """Configuration manager"""

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load(self, config_file: str = 'config.yaml') -> Dict[str, Any]:
        """Load configuration from YAML file"""
        if not os.path.exists(config_file):
            return self._default_config()

        with open(config_file, 'r') as f:
            self._config = yaml.safe_load(f)

        return self._config

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key"""
        if self._config is None:
            self.load()

        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default

        return value if value is not None else default

    @staticmethod
    def _default_config() -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'system': {
                'safety_buffer': 50.0,
                'time_resolution': 0.5,
                'max_altitude': 500.0,
                'min_altitude': 30.0
            },
            'visualization': {
                'plot_dpi': 300,
                'animation_fps': 10,
                'figure_size': [12, 8]
            },
            'performance': {
                'enable_caching': True,
                'cache_ttl': 300,
                'max_registered_missions': 1000
            },
            'output': {
                'save_reports': True,
                'save_visualizations': True,
                'report_format': 'json',
                'output_directory': './output'
            },
            'logging': {
                'level': 'INFO',
                'file': 'deconfliction.log'
            }
        }


# Example usage
if __name__ == "__main__":
    config = Config()
    config.load()

    safety_buffer = config.get('system.safety_buffer')
    print(f"Safety buffer: {safety_buffer}m")