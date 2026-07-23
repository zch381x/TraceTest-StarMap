"""案例表 ORM 模型。

对应 TechnicalProposal.md 3.2 节 cases 表。
关联 templates 1—* cases。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, Text

from models.base_model import Base


def _now() -> datetime:
    return datetime.now()


class Case(Base):
    """案例表：历史人工撰写的完整反馈内容，用于学习写作风格。"""

    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(Integer, ForeignKey("templates.id"), nullable=False)
    input_snapshot = Column(Text, nullable=False)
    output_content = Column(Text, nullable=False)
    rating = Column(Integer, nullable=False, default=3)
    use_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=_now)

    __table_args__ = (Index("idx_cases_template", "template_id"),)

    def __repr__(self) -> str:
        return f"<Case(id={self.id}, template_id={self.template_id}, rating={self.rating})>"
