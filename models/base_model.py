"""SQLAlchemy 声明式基类。

所有 ORM 模型继承自 Base，共享同一 metadata 与 registry。
"""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """所有 ORM 模型的声明式基类。"""
