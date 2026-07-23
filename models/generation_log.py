"""生成记录表 ORM 模型。

对应 TechnicalProposal.md 3.3 节 generation_logs 表。
关联 templates 1—* generation_logs。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import REAL, Column, DateTime, ForeignKey, Index, Integer, Text

from models.base_model import Base


def _now() -> datetime:
    return datetime.now()


class GenerationLog(Base):
    """生成记录表：记录每次内容生成的输入、耗时与输出快照。"""

    __tablename__ = "generation_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_id = Column(Integer, ForeignKey("templates.id"), nullable=False)
    filter_conditions = Column(Text)  # JSON 格式：数据过滤条件
    manual_inputs = Column(Text)  # JSON 格式：用户手动输入
    generation_duration = Column(REAL)  # 毫秒
    output_preview = Column(Text)  # 生成结果的 HTML 快照
    created_at = Column(DateTime, nullable=False, default=_now)

    __table_args__ = (
        Index("idx_logs_template", "template_id"),
        Index("idx_logs_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<GenerationLog(id={self.id}, template_id={self.template_id}, duration={self.generation_duration}ms)>"
