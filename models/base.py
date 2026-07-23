"""数据库引擎与会话管理。

提供 SQLAlchemy 引擎、Session 工厂、建表入口。
数据库文件存于项目 data/ 目录（对齐 must.md 第 4 章：本地数据存于用户指定目录）。
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 数据库文件路径：项目根目录 / data / database.db
_BASE_DIR = Path(__file__).resolve().parent.parent
_DATA_DIR = _BASE_DIR / "data"
_DB_PATH = _DATA_DIR / "database.db"

# 运行时自动创建 data 目录（.gitignore 已排除提交）
_DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite 连接字符串；check_same_thread=False 允许 PyQt 信号槽跨线程使用 Session
DB_URL = f"sqlite:///{_DB_PATH.as_posix()}"

# 全局引擎与 Session 工厂（进程级单例，单进程架构下安全）
engine = create_engine(
    DB_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db() -> None:
    """创建所有表。

    在程序启动时调用一次。导入所有模型确保元数据注册后再 create_all。
    """
    # 显式导入模型，触发 SQLAlchemy 元数据注册
    from models import (  # noqa: F401  pylint: disable=unused-import
        case,
        data_source,
        generation_log,
        system_config,
        template,
    )

    from sqlalchemy.orm import registry

    # 使用共享 registry 确保所有模型注册到同一 metadata
    from models.base_model import Base

    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope():
    """提供事务范围的 Session 上下文管理器。

    用法：
        with session_scope() as session:
            session.add(obj)
    退出时自动 commit；异常时 rollback 并抛出。
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session():
    """获取一个独立 Session（需调用方负责 close）。

    优先使用 session_scope 上下文管理器。
    """
    return SessionLocal()
