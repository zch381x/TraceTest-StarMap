"""模板表 ORM 模型。

对应 TechnicalProposal.md 3.1 节 templates 表。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Index, Integer, String, Text

from models.base_model import Base


def _now() -> datetime:
    """默认时间工厂（避免 default=datetime.now 在导入时被求值）。"""
    return datetime.now()


class Template(Base):
    """模板表：存储含变量占位符与循环/条件语法的文档结构。"""

    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False, default="通用")
    format_type = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="published")
    created_at = Column(DateTime, nullable=False, default=_now)
    updated_at = Column(DateTime, nullable=False, default=_now, onupdate=_now)

    __table_args__ = (
        Index("idx_templates_name", "name"),
        Index("idx_templates_category", "category"),
    )

    def __repr__(self) -> str:
        return f"<Template(id={self.id}, name={self.name!r}, version={self.version})>"
