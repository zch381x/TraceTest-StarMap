"""生成记录与案例管理服务。

T-1-23：生成记录写入 generation_logs（耗时、过滤条件、手动输入、输出快照）。
案例保存：关联模板 + 输入快照 + 输出内容写入 cases 表。
"""

from __future__ import annotations

import json

from models.base import session_scope
from models.case import Case
from models.generation_log import GenerationLog


class GenerationLogService:
    """生成记录与案例管理。"""

    def log_generation(
        self,
        template_id: int,
        filter_conditions: dict | None,
        manual_inputs: dict,
        generation_duration_ms: float,
        output_preview: str,
    ) -> int:
        """写入生成记录，返回记录 ID。"""
        with session_scope() as session:
            log = GenerationLog(
                template_id=template_id,
                filter_conditions=json.dumps(filter_conditions or {}, ensure_ascii=False),
                manual_inputs=json.dumps(manual_inputs, ensure_ascii=False, default=str),
                generation_duration=generation_duration_ms,
                output_preview=output_preview,
            )
            session.add(log)
            session.flush()
            return log.id

    def save_case(
        self,
        template_id: int,
        input_snapshot: dict,
        output_content: str,
        rating: int = 3,
    ) -> int:
        """保存为案例，返回案例 ID。"""
        with session_scope() as session:
            case = Case(
                template_id=template_id,
                input_snapshot=json.dumps(input_snapshot, ensure_ascii=False, default=str),
                output_content=output_content,
                rating=rating,
                use_count=0,
            )
            session.add(case)
            session.flush()
            return case.id

    def list_cases(self, template_id: int | None = None) -> list[dict]:
        """列出案例。"""
        with session_scope() as session:
            q = session.query(Case)
            if template_id:
                q = q.filter(Case.template_id == template_id)
            rows = q.order_by(Case.created_at.desc()).all()
            return [
                {
                    "id": r.id,
                    "template_id": r.template_id,
                    "rating": r.rating,
                    "use_count": r.use_count,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]

    def list_logs(self, template_id: int | None = None, limit: int = 20) -> list[dict]:
        """列出生成记录。"""
        with session_scope() as session:
            q = session.query(GenerationLog)
            if template_id:
                q = q.filter(GenerationLog.template_id == template_id)
            rows = q.order_by(GenerationLog.created_at.desc()).limit(limit).all()
            return [
                {
                    "id": r.id,
                    "template_id": r.template_id,
                    "duration_ms": r.generation_duration,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in rows
            ]
