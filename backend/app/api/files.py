

import os
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.run import FileNode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/files", tags=["files"])

# Mock project structure for demo
MOCK_FILES = {
    "src": {
        "type": "directory",
        "children": {
            "main.py": {
                "type": "file",
                "content": """#!/usr/bin/env python3
\"\"\"
Main application entry point
\"\"\"

import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

async def main():
    \"\"\"Main function\"\"\"
    logger.info("Starting application...")
    
    # TODO: Implement main logic here
    print("Hello, FVS-Agent!")
    
    logger.info("Application completed successfully")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
""",
                "size": 425
            },
            "utils": {
                "type": "directory",
                "children": {
                    "helpers.py": {
                        "type": "file",
                        "content": """\"\"\"
Utility helper functions
\"\"\"

from typing import Any, Dict, List
import json
import logging

logger = logging.getLogger(__name__)

def safe_json_load(file_path: str) -> Dict[str, Any]:
    \"\"\"Safely load JSON from file\"\"\"
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load JSON from {file_path}: {e}")
        return {}

def format_timestamp(dt: datetime) -> str:
    \"\"\"Format datetime for display\"\"\"
    return dt.strftime("%Y-%m-%d %H:%M:%S")
""",
                        "size": 523
                    },
                    "constants.py": {
                        "type": "file", 
                        "content": """\"\"\"
Application constants
\"\"\"

# API Configuration
API_VERSION = "1.0.0"
API_TITLE = "FVS-Agent"
DEFAULT_TIMEOUT = 30

# File paths
DATA_DIR = "data"
LOGS_DIR = "logs"
CONFIG_FILE = "config.yaml"

# Status codes
STATUS_SUCCESS = "success"
STATUS_ERROR = "error"
STATUS_PENDING = "pending"
""",
                        "size": 312
                    }
                }
            },
            "config.py": {
                "type": "file",
                "content": """\"\"\"
Application configuration
\"\"\"

import os
from typing import Optional

class Config:
    \"\"\"Configuration class\"\"\"
    
    def __init__(self):
        self.debug = os.getenv("DEBUG", "false").lower() == "true"
        self.api_key = os.getenv("API_KEY")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///agent.db")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        
    @property
    def is_production(self) -> bool:
        return not self.debug

config = Config()
""",
                "size": 456
            }
        }
    },
    "tests": {
        "type": "directory",
        "children": {
            "test_main.py": {
                "type": "file",
                "content": """\"\"\"
Tests for main module
\"\"\"

import pytest
import asyncio
from src.main import main

@pytest.mark.asyncio
async def test_main():
    \"\"\"Test main function\"\"\"
    # This would normally test the main function
    # For now, just ensure it doesn't crash
    await main()
    assert True

def test_imports():
    \"\"\"Test that all imports work\"\"\"
    from src import main, config
    from src.utils import helpers, constants
    assert True
""",
                "size": 398
            }
        }
    },
    "README.md": {
        "type": "file",
        "content": """# FVS-Agent Project

This is a sample project structure for the FVS-Agent IDE demo.

## Structure

- `src/` - Source code directory
- `tests/` - Test files
- `README.md` - This file

## Getting Started

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   python src/main.py
   ```

## Features

- Async/await support
- Logging configuration
- Utility helpers
- Test framework setup

## Development

This project demonstrates the IDE capabilities of FVS-Agent.
""",
        "size": 567
    },
    "requirements.txt": {
        "type": "file",
        "content": """# Core dependencies
asyncio
logging
datetime
json
pathlib

# Development dependencies
pytest
pytest-asyncio

# Optional dependencies
pydantic
fastapi
uvicorn
""",
        "size": 168
    }
}


def build_file_tree(files_dict: Dict[str, Any], parent_path: str = "") -> List[FileNode]:
    """Build file tree from nested dictionary"""
    nodes = []
    
    for name, info in files_dict.items():
        full_path = f"{parent_path}/{name}".lstrip("/")
        
        if info["type"] == "directory":
            children = build_file_tree(info.get("children", {}), full_path)
            node = FileNode(
                name=name,
                path=full_path,
                type="directory",
                modified_at=datetime.utcnow(),
                children=children
            )
        else:
            node = FileNode(
                name=name,
                path=full_path,
                type="file",
                size=info.get("size", 0),
                modified_at=datetime.utcnow()
            )
        
        nodes.append(node)
    
    return nodes


def find_file_in_tree(files_dict: Dict[str, Any], path: str) -> Dict[str, Any]:
    """Find a file in the nested structure by path"""
    parts = path.strip("/").split("/")
    current = files_dict
    
    for part in parts:
        if part in current:
            current = current[part]
        else:
            return None
    
    return current


class FileContentRequest(BaseModel):
    """Request model for updating file content"""
    content: str


@router.get("/", response_model=List[FileNode])
async def get_file_tree():
    """Get the file tree structure"""
    try:
        tree = build_file_tree(MOCK_FILES)
        return tree
    except Exception as e:
        logger.error(f"Error getting file tree: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{file_path:path}")
async def get_file_content(file_path: str):
    """Get file content by path"""
    try:
        file_info = find_file_in_tree(MOCK_FILES, file_path)
        
        if not file_info:
            raise HTTPException(status_code=404, detail="File not found")
        
        if file_info["type"] != "file":
            raise HTTPException(status_code=400, detail="Path is not a file")
        
        return {
            "path": file_path,
            "content": file_info.get("content", ""),
            "size": file_info.get("size", 0)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting file content: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{file_path:path}")
async def update_file_content(file_path: str, request: FileContentRequest):
    """Update file content"""
    try:
        file_info = find_file_in_tree(MOCK_FILES, file_path)
        
        if not file_info:
            raise HTTPException(status_code=404, detail="File not found")
        
        if file_info["type"] != "file":
            raise HTTPException(status_code=400, detail="Path is not a file")
        
        # Update content (in memory for demo)
        file_info["content"] = request.content
        file_info["size"] = len(request.content)
        
        return {"success": True, "message": "File updated successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating file content: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

