"""Workspace management for the AI agent"""

import logging
import shutil
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


class WorkspaceManager:
    """Manages workspace directories for agent execution"""
    
    def __init__(self, base_workspace_dir: str = "/tmp/agent_workspace"):
        """
        Initialize workspace manager
        
        Args:
            base_workspace_dir: Base directory for all workspaces
        """
        self.base_workspace_dir = Path(base_workspace_dir)
        self.base_workspace_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"WorkspaceManager initialized with base dir: {self.base_workspace_dir}")
    
    def create_workspace(self, run_id: str) -> Path:
        """
        Create a new workspace for a run
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Path to the created workspace
        """
        workspace_path = self.base_workspace_dir / run_id
        workspace_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Created workspace: {workspace_path}")
        return workspace_path
    
    def get_workspace(self, run_id: str) -> Optional[Path]:
        """
        Get workspace path for a run
        
        Args:
            run_id: Run identifier
            
        Returns:
            Path to workspace if it exists, None otherwise
        """
        workspace_path = self.base_workspace_dir / run_id
        if workspace_path.exists():
            return workspace_path
        return None
    
    def clean_workspace(self, run_id: str) -> bool:
        """
        Clean/delete a workspace
        
        Args:
            run_id: Run identifier
            
        Returns:
            True if workspace was cleaned, False if it didn't exist
        """
        workspace_path = self.base_workspace_dir / run_id
        if workspace_path.exists():
            shutil.rmtree(workspace_path)
            logger.info(f"Cleaned workspace: {workspace_path}")
            return True
        return False
    
    def list_files(self, run_id: str, relative_path: str = "") -> List[Dict[str, Any]]:
        """
        List files in workspace
        
        Args:
            run_id: Run identifier
            relative_path: Relative path within workspace
            
        Returns:
            List of file/directory information
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return []
        
        target_path = workspace_path / relative_path
        if not target_path.exists():
            return []
        
        if target_path.is_file():
            return [{
                "name": target_path.name,
                "path": str(target_path.relative_to(workspace_path)),
                "type": "file",
                "size": target_path.stat().st_size,
                "modified_at": datetime.fromtimestamp(target_path.stat().st_mtime).isoformat()
            }]
        
        items = []
        for item in target_path.iterdir():
            items.append({
                "name": item.name,
                "path": str(item.relative_to(workspace_path)),
                "type": "directory" if item.is_dir() else "file",
                "size": item.stat().st_size if item.is_file() else None,
                "modified_at": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
            })
        
        return sorted(items, key=lambda x: (x["type"] == "file", x["name"]))
    
    def get_file_tree(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complete file tree for workspace
        
        Args:
            run_id: Run identifier
            
        Returns:
            File tree structure
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return None
        
        def build_tree(path: Path) -> Dict[str, Any]:
            """Recursively build file tree"""
            node = {
                "name": path.name if path != workspace_path else "workspace",
                "path": str(path.relative_to(workspace_path)) if path != workspace_path else "",
                "type": "directory" if path.is_dir() else "file"
            }
            
            if path.is_file():
                node["size"] = path.stat().st_size
                node["modified_at"] = datetime.fromtimestamp(path.stat().st_mtime).isoformat()
            else:
                children = []
                try:
                    for item in sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name)):
                        children.append(build_tree(item))
                    node["children"] = children
                except PermissionError:
                    node["error"] = "Permission denied"
            
            return node
        
        return build_tree(workspace_path)
    
    def read_file(self, run_id: str, relative_path: str) -> Optional[str]:
        """
        Read file content from workspace
        
        Args:
            run_id: Run identifier
            relative_path: Relative path to file
            
        Returns:
            File content or None if not found
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return None
        
        file_path = workspace_path / relative_path
        if not file_path.exists() or not file_path.is_file():
            return None
        
        try:
            return file_path.read_text()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            return None
    
    def write_file(self, run_id: str, relative_path: str, content: str) -> bool:
        """
        Write file to workspace
        
        Args:
            run_id: Run identifier
            relative_path: Relative path to file
            content: File content
            
        Returns:
            True if successful, False otherwise
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return False
        
        file_path = workspace_path / relative_path
        
        try:
            # Create parent directories if needed
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content)
            return True
        except Exception as e:
            logger.error(f"Error writing file {file_path}: {str(e)}")
            return False
    
    def get_workspace_stats(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        Get statistics about workspace
        
        Args:
            run_id: Run identifier
            
        Returns:
            Workspace statistics
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return None
        
        file_count = 0
        dir_count = 0
        total_size = 0
        
        for item in workspace_path.rglob("*"):
            if item.is_file():
                file_count += 1
                total_size += item.stat().st_size
            elif item.is_dir():
                dir_count += 1
        
        return {
            "workspace_path": str(workspace_path),
            "file_count": file_count,
            "directory_count": dir_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2)
        }
    
    def initialize_project(self, run_id: str, project_type: str) -> bool:
        """
        Initialize a project structure in workspace
        
        Args:
            run_id: Run identifier
            project_type: Type of project (node, python, express, etc.)
            
        Returns:
            True if successful, False otherwise
        """
        workspace_path = self.get_workspace(run_id)
        if not workspace_path:
            return False
        
        try:
            if project_type == "node" or project_type == "express":
                # Create basic Node.js structure
                (workspace_path / "src").mkdir(exist_ok=True)
                (workspace_path / "tests").mkdir(exist_ok=True)
                
                # Create package.json
                package_json = {
                    "name": "agent-project",
                    "version": "1.0.0",
                    "description": "Project created by FVS-Agent",
                    "main": "src/index.js",
                    "scripts": {
                        "test": "jest",
                        "start": "node src/index.js"
                    },
                    "keywords": [],
                    "author": "FVS-Agent",
                    "license": "ISC"
                }
                
                import json
                (workspace_path / "package.json").write_text(
                    json.dumps(package_json, indent=2)
                )
                
                # Create .gitignore
                gitignore_content = "node_modules/\n.env\n*.log\n"
                (workspace_path / ".gitignore").write_text(gitignore_content)
                
            elif project_type == "python":
                # Create basic Python structure
                (workspace_path / "src").mkdir(exist_ok=True)
                (workspace_path / "tests").mkdir(exist_ok=True)
                
                # Create requirements.txt
                (workspace_path / "requirements.txt").write_text("")
                
                # Create .gitignore
                gitignore_content = "__pycache__/\n*.pyc\n.env\nvenv/\n"
                (workspace_path / ".gitignore").write_text(gitignore_content)
            
            logger.info(f"Initialized {project_type} project in workspace: {workspace_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error initializing project: {str(e)}")
            return False
