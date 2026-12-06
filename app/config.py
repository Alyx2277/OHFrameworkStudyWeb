"""运行配置：路径与少量环境变量。

一期只支持单机单进程，配置项刻意保持最少，都可用环境变量覆盖。

内容分两块：
- content/public/intro/  公开·入门，会被扫描入库并展示在首页
- content/private/       私有·专精，随仓库被 git 忽略，一期不参与入库
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONTENT_DIR = Path(os.getenv("CONTENT_DIR") or BASE_DIR / "content")
POSTS_DIR = CONTENT_DIR / "public" / "intro"   # 唯一入库根目录
DB_PATH = Path(os.getenv("DB_PATH") or BASE_DIR / "data" / "blog.db")
WEB_DIR = BASE_DIR / "web"

PAGE_SIZE = int(os.getenv("PAGE_SIZE", "20"))
