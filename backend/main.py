from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from backend.config.settings import settings
from backend.api.v1.game import router as game_router

app = FastAPI(title=settings.项目名称, version=settings.版本)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(game_router)

@app.get("/health")
async def health_check():
    logger.info("Health check requested")
    return {"code": 0, "msg": "success", "data": {"status": "ok", "version": settings.版本}}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
