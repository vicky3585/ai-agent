
"""CI Configuration - Define checks to run before deployment"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class CICheckType(str, Enum):
    """Types of CI checks"""
    LINT = "lint"
    BUILD = "build"
    TEST = "test"
    SECURITY = "security"
    CUSTOM = "custom"


@dataclass
class CICheck:
    """A single CI check configuration"""
    
    name: str
    check_type: CICheckType
    command: str
    working_dir: str = "."
    timeout: int = 300  # 5 minutes default
    required: bool = True  # If True, failure blocks deployment
    enabled: bool = True
    env_vars: Optional[Dict[str, str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CICheck':
        """Create from dictionary"""
        if 'check_type' in data and isinstance(data['check_type'], str):
            data['check_type'] = CICheckType(data['check_type'])
        return cls(**data)


class CIConfig:
    """CI Configuration Manager"""
    
    # Default CI checks for common project types
    DEFAULT_CHECKS = {
        "javascript": [
            CICheck(
                name="ESLint",
                check_type=CICheckType.LINT,
                command="npm run lint || npx eslint . --ext .js,.jsx,.ts,.tsx",
                required=True
            ),
            CICheck(
                name="Build",
                check_type=CICheckType.BUILD,
                command="npm run build",
                required=True,
                timeout=600
            ),
            CICheck(
                name="Tests",
                check_type=CICheckType.TEST,
                command="npm test",
                required=True
            )
        ],
        "python": [
            CICheck(
                name="Flake8",
                check_type=CICheckType.LINT,
                command="flake8 . || python -m flake8 .",
                required=True
            ),
            CICheck(
                name="Pytest",
                check_type=CICheckType.TEST,
                command="pytest",
                required=True
            )
        ],
        "go": [
            CICheck(
                name="Go Fmt",
                check_type=CICheckType.LINT,
                command="gofmt -l .",
                required=True
            ),
            CICheck(
                name="Go Vet",
                check_type=CICheckType.LINT,
                command="go vet ./...",
                required=True
            ),
            CICheck(
                name="Go Build",
                check_type=CICheckType.BUILD,
                command="go build ./...",
                required=True
            ),
            CICheck(
                name="Go Test",
                check_type=CICheckType.TEST,
                command="go test ./...",
                required=True
            )
        ]
    }
    
    def __init__(self, workspace_path: Path):
        """
        Initialize CI config
        
        Args:
            workspace_path: Path to workspace directory
        """
        self.workspace_path = Path(workspace_path)
        self.config_file = self.workspace_path / ".fvs-ci.json"
        self.checks: List[CICheck] = []
        
        # Try to load existing config
        if self.config_file.exists():
            self.load_config()
        else:
            # Auto-detect project type and use defaults
            self.auto_detect_and_configure()
    
    def auto_detect_and_configure(self) -> None:
        """Auto-detect project type and configure default checks"""
        detected_type = self._detect_project_type()
        
        if detected_type:
            logger.info(f"Detected project type: {detected_type}")
            self.checks = self.DEFAULT_CHECKS.get(detected_type, []).copy()
        else:
            logger.info("No specific project type detected, using minimal checks")
            # Minimal generic checks
            self.checks = [
                CICheck(
                    name="Syntax Check",
                    check_type=CICheckType.LINT,
                    command="echo 'No syntax checker configured'",
                    required=False
                )
            ]
    
    def _detect_project_type(self) -> Optional[str]:
        """Detect project type based on files in workspace"""
        # JavaScript/Node.js
        if (self.workspace_path / "package.json").exists():
            return "javascript"
        
        # Python
        if (self.workspace_path / "requirements.txt").exists() or \
           (self.workspace_path / "setup.py").exists() or \
           (self.workspace_path / "pyproject.toml").exists():
            return "python"
        
        # Go
        if (self.workspace_path / "go.mod").exists():
            return "go"
        
        return None
    
    def load_config(self) -> None:
        """Load CI config from file"""
        try:
            with open(self.config_file, 'r') as f:
                data = json.load(f)
            
            self.checks = [CICheck.from_dict(check) for check in data.get('checks', [])]
            logger.info(f"Loaded {len(self.checks)} CI checks from config")
        
        except Exception as e:
            logger.error(f"Failed to load CI config: {e}")
            self.auto_detect_and_configure()
    
    def save_config(self) -> None:
        """Save CI config to file"""
        try:
            config_data = {
                "version": "1.0",
                "checks": [check.to_dict() for check in self.checks]
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info(f"Saved CI config to {self.config_file}")
        
        except Exception as e:
            logger.error(f"Failed to save CI config: {e}")
    
    def add_check(self, check: CICheck) -> None:
        """Add a CI check"""
        self.checks.append(check)
        self.save_config()
    
    def remove_check(self, check_name: str) -> bool:
        """Remove a CI check by name"""
        original_len = len(self.checks)
        self.checks = [c for c in self.checks if c.name != check_name]
        
        if len(self.checks) < original_len:
            self.save_config()
            return True
        return False
    
    def get_check(self, check_name: str) -> Optional[CICheck]:
        """Get a check by name"""
        for check in self.checks:
            if check.name == check_name:
                return check
        return None
    
    def get_enabled_checks(self) -> List[CICheck]:
        """Get all enabled checks"""
        return [c for c in self.checks if c.enabled]
    
    def get_required_checks(self) -> List[CICheck]:
        """Get all required checks"""
        return [c for c in self.checks if c.required and c.enabled]
    
    def update_check(self, check_name: str, updates: Dict[str, Any]) -> bool:
        """Update a check's properties"""
        check = self.get_check(check_name)
        if not check:
            return False
        
        for key, value in updates.items():
            if hasattr(check, key):
                setattr(check, key, value)
        
        self.save_config()
        return True
    
    def validate(self) -> List[str]:
        """Validate configuration and return any issues"""
        issues = []
        
        if not self.checks:
            issues.append("No CI checks configured")
        
        for check in self.checks:
            if not check.name:
                issues.append("Check missing name")
            
            if not check.command:
                issues.append(f"Check '{check.name}' missing command")
            
            if check.timeout <= 0:
                issues.append(f"Check '{check.name}' has invalid timeout: {check.timeout}")
        
        return issues
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary"""
        return {
            "workspace": str(self.workspace_path),
            "config_file": str(self.config_file),
            "checks": [check.to_dict() for check in self.checks],
            "enabled_count": len(self.get_enabled_checks()),
            "required_count": len(self.get_required_checks())
        }
