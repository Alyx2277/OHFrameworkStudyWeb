"""运行配置：路径与少量环境变量。

一期只支持单机单进程，配置项刻意保持最少，都可用环境变量覆盖。
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = Path(os.getenv("CONTENT_DIR") or BASE_DIR / "content")
POSTS_DIR = CONTENT_DIR / "posts"
DB_PATH = Path(os.getenv("DB_PATH") or BASE_DIR / "data" / "blog.db")
WEB_DIR = BASE_DIR / "web"

PAGE_SIZE = int(os.getenv("PAGE_SIZE", "20"))
