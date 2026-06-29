"""
广告素材工厂 — FastAPI 应用入口
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(
    title="广告素材工厂 API",
    description="libtv-cli Web 后端 — 游戏广告素材 AI 生成 + 合成",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── 注册路由 ──
import traceback
try:
    from .routers import materials, templates, borders, pipeline, compose, tasks, ws

    app.include_router(materials.router)
    app.include_router(templates.router)
    app.include_router(borders.router)
    app.include_router(pipeline.router)
    app.include_router(compose.router)
    app.include_router(tasks.router)
    app.include_router(ws.router)
except Exception:
    print("Router registration failed:", traceback.format_exc())


@app.get("/api/health")
def health_check():
    return {"status": "ok", "version": "1.0.0"}
