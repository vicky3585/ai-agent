"""Templates API Endpoints - Phase 6"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from pathlib import Path

from app.tools.template_generator_tool import TemplateGeneratorTool

router = APIRouter(prefix="/api/templates", tags=["templates"])

# Initialize template tool
template_tool = TemplateGeneratorTool()


class TemplateInfo(BaseModel):
    """Template information model"""
    id: str
    name: str
    description: str
    tech_stack: str


class GenerateTemplateRequest(BaseModel):
    """Template generation request model"""
    template: str
    project_name: str
    init_git: bool = True


class GenerateTemplateResponse(BaseModel):
    """Template generation response model"""
    success: bool
    message: str
    project_path: Optional[str] = None
    report: Optional[str] = None
    error: Optional[str] = None


@router.get("/list")
async def list_templates() -> List[TemplateInfo]:
    """
    List all available templates
    
    Returns:
        List of template information
    """
    templates = []
    for template_id, info in template_tool.AVAILABLE_TEMPLATES.items():
        templates.append(TemplateInfo(
            id=template_id,
            name=info["name"],
            description=info["description"],
            tech_stack=info["tech_stack"]
        ))
    
    return templates


@router.get("/{template_id}")
async def get_template_info(template_id: str) -> TemplateInfo:
    """
    Get information about a specific template
    
    Args:
        template_id: Template identifier (saas, crm, or ai)
        
    Returns:
        Template information
    """
    if template_id not in template_tool.AVAILABLE_TEMPLATES:
        raise HTTPException(
            status_code=404, 
            detail=f"Template not found: {template_id}"
        )
    
    info = template_tool.AVAILABLE_TEMPLATES[template_id]
    return TemplateInfo(
        id=template_id,
        name=info["name"],
        description=info["description"],
        tech_stack=info["tech_stack"]
    )


@router.post("/generate")
async def generate_template(request: GenerateTemplateRequest) -> GenerateTemplateResponse:
    """
    Generate a new project from template
    
    Args:
        request: Template generation request
        
    Returns:
        Generation result with report
    """
    try:
        # Validate template
        if request.template not in template_tool.AVAILABLE_TEMPLATES:
            return GenerateTemplateResponse(
                success=False,
                message="Invalid template",
                error=f"Template '{request.template}' not found. Available: {', '.join(template_tool.AVAILABLE_TEMPLATES.keys())}"
            )
        
        # Validate project name
        if not request.project_name or not request.project_name.strip():
            return GenerateTemplateResponse(
                success=False,
                message="Invalid project name",
                error="Project name cannot be empty"
            )
        
        # Sanitize project name (remove special characters)
        project_name = request.project_name.strip().replace(" ", "-").lower()
        
        # Determine target path (workspace directory)
        workspace_dir = Path("/workspace")
        if not workspace_dir.exists():
            # Fallback to a local directory
            workspace_dir = Path.cwd() / "generated_projects"
            workspace_dir.mkdir(exist_ok=True)
        
        target_path = workspace_dir / project_name
        
        # Check if project already exists
        if target_path.exists():
            return GenerateTemplateResponse(
                success=False,
                message="Project already exists",
                error=f"A project with name '{project_name}' already exists at {target_path}"
            )
        
        # Generate template
        result = await template_tool.execute(
            template=request.template,
            target_path=str(target_path),
            project_name=project_name,
            init_git=request.init_git
        )
        
        if result.success:
            return GenerateTemplateResponse(
                success=True,
                message=f"Successfully generated {template_tool.AVAILABLE_TEMPLATES[request.template]['name']}",
                project_path=str(target_path),
                report=result.output
            )
        else:
            return GenerateTemplateResponse(
                success=False,
                message="Template generation failed",
                error=result.error
            )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Template generation error: {str(e)}"
        )


@router.get("/workspace/projects")
async def list_workspace_projects() -> List[Dict[str, Any]]:
    """
    List all projects in workspace
    
    Returns:
        List of projects with their details
    """
    workspace_dir = Path("/workspace")
    if not workspace_dir.exists():
        workspace_dir = Path.cwd() / "generated_projects"
        if not workspace_dir.exists():
            return []
    
    projects = []
    for item in workspace_dir.iterdir():
        if item.is_dir() and not item.name.startswith('.'):
            # Check for common project indicators
            has_package_json = (item / "package.json").exists()
            has_requirements = (item / "requirements.txt").exists()
            has_readme = (item / "README.md").exists()
            
            project_type = "unknown"
            if has_package_json:
                project_type = "nodejs"
            elif has_requirements:
                project_type = "python"
            
            projects.append({
                "name": item.name,
                "path": str(item),
                "type": project_type,
                "has_readme": has_readme,
                "created_at": item.stat().st_ctime
            })
    
    # Sort by creation time (newest first)
    projects.sort(key=lambda x: x["created_at"], reverse=True)
    
    return projects
