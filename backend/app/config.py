"""
路径 + 环境配置
"""
import os
from dataclasses import dataclass, field


@dataclass
class Settings:
    img_dir: str = "D:/project/demo/img"
    materials_dirs: list = field(default_factory=lambda: [
        "D:/project/demo/img/materials_output",
        "D:/project/demo/img/materials_output_v2",
        "D:/project/demo/img/materials_output_v3",
    ])
    borders_dir: str = "D:/project/demo/img/borders"
    database_url: str = "sqlite:///./data.db"
    cors_origins: list = field(default_factory=lambda: [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ])
    dashscope_api_key: str = field(
        default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", "")
    )


settings = Settings()
