"""系统配置表 ORM 模型。

对应 TechnicalProposal.md 3.5 节 system_configs 表。
独立存储全局配置（阈值、颜色方案、环境列表、风险模板等）。
"""

from __future__ import annotations

from sqlalchemy import Column, Index, Integer, String, Text

from models.base_model import Base


class SystemConfig(Base):
    """系统配置表：键值对存储全局配置，值为 JSON 格式。"""

    __tablename__ = "system_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    config_key = Column(String(100), nullable=False, unique=True)
    config_value = Column(Text, nullable=False)  # JSON 格式
    description = Column(String(200))

    __table_args__ = (Index("idx_config_key", "config_key"),)

    def __repr__(self) -> str:
        return f"<SystemConfig(key={self.config_key!r})>"
