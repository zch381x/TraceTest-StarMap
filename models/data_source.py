"""数据源配置表 ORM 模型。

对应 TechnicalProposal.md 3.4 节 data_source_configs 表。
独立存储导入数据源信息，原始数据缓存在 data_cache（JSON）。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Index, Integer, String, Text

from models.base_model import Base


def _now() -> datetime:
    return datetime.now()


class DataSourceConfig(Base):
    """数据源配置表：记录导入的数据源及其缓存数据。"""

    __tablename__ = "data_source_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(50), nullable=False)  # test_plan/defect/change_requirement/unexecuted_case
    display_name = Column(String(100))
    file_path = Column(String(500))
    last_sync_time = Column(DateTime)
    data_cache = Column(Text)  # JSON 格式：缓存的数据
    created_at = Column(DateTime, nullable=False, default=_now)

    __table_args__ = (Index("idx_datasource_type", "source_type"),)

    def __repr__(self) -> str:
        return f"<DataSourceConfig(id={self.id}, type={self.source_type!r}, name={self.display_name!r})>"
