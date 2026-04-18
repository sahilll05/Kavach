from fastapi import APIRouter, HTTPException
from app.services.template_manager import TemplateManager
from app.schemas import TemplateConfig
from typing import List
from loguru import logger

router = APIRouter(prefix="/v1/templates", tags=["Configuration"])

@router.get("", response_model=List[TemplateConfig])
async def list_templates():
    mgr = TemplateManager()
    return list(mgr._loaded.values())

@router.get("/{name}", response_model=TemplateConfig)
async def get_template(name: str):
    mgr = TemplateManager()
    try:
        return mgr.get(name)
    except Exception:
        raise HTTPException(404, detail=f"Template '{name}' not found or invalid")

@router.post("/reload")
async def reload_templates():
    mgr = TemplateManager()
    result = mgr.reload()
    logger.info(f"🔄 Hot-reload complete: {result}")
    return result