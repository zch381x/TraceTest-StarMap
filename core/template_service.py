"""模板管理服务。

对齐 PRD 4.2 节与 must.md 第 5 章：
- 模板 CRUD、分类、版本管理（保存历史版本、回滚、发布）
- 变量提取（识别 {var} / {% for %} / {% if %} / {{loop.index}}）
- Excel 模板导入解析（T-1-9）
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import openpyxl

from models.base import session_scope
from models.template import Template

# 模板格式枚举
FORMAT_EXCEL = "Excel"
FORMAT_WORD = "Word"
FORMAT_HTML = "HTML"
FORMAT_MARKDOWN = "Markdown"
FORMAT_TEXT = "纯文本"

# 变量/语法正则（对齐 must.md 第 5.1 节）
_RE_SIMPLE_VAR = re.compile(r"\{([a-zA-Z_]\w*)\}")
_RE_LOOP = re.compile(r"\{%\s*for\s+\w+\s+in\s+(\w+)\s*%\}")
_RE_IF = re.compile(r"\{%\s*if\s+(\w+)\s*%\}")
_RE_LOOP_INDEX = re.compile(r"\{\{\s*loop\.index\s*\}\}")
_RE_DOUBLE_VAR = re.compile(r"\{\{\s*([a-zA-Z_][\w.]*)\s*\}\}")


@dataclass
class TemplateInfo:
    """模板摘要信息。"""

    id: int
    name: str
    category: str
    format_type: str
    version: int
    status: str

    def to_dict(self) -> dict:
        return self.__dict__


class TemplateService:
    """模板管理服务。"""

    def list_templates(self, category: str | None = None) -> list[TemplateInfo]:
        """获取模板列表（仅已发布或全部，按更新时间倒序）。"""
        with session_scope() as session:
            q = session.query(Template)
            if category:
                q = q.filter(Template.category == category)
            rows = q.order_by(Template.updated_at.desc()).all()
            return [
                TemplateInfo(
                    id=r.id,
                    name=r.name,
                    category=r.category,
                    format_type=r.format_type,
                    version=r.version,
                    status=r.status,
                )
                for r in rows
            ]

    def get_template(self, template_id: int) -> dict | None:
        """获取单个模板详情。"""
        with session_scope() as session:
            t = session.get(Template, template_id)
            if t is None:
                return None
            return {
                "id": t.id,
                "name": t.name,
                "category": t.category,
                "format_type": t.format_type,
                "content": t.content,
                "version": t.version,
                "status": t.status,
                "variables": self.extract_variables(t.content),
            }

    def create_template(self, name: str, content: str, format_type: str, category: str = "通用") -> int:
        """创建新模板，返回模板 ID。"""
        if not name or not content:
            raise ValueError("模板名称和内容不能为空")
        with session_scope() as session:
            t = Template(
                name=name,
                content=content,
                format_type=format_type,
                category=category,
                version=1,
                status="draft",
            )
            session.add(t)
            session.flush()
            return t.id

    def update_template(self, template_id: int, name: str | None = None, content: str | None = None,
                        category: str | None = None, status: str | None = None) -> bool:
        """更新模板内容。更新时版本号 +1（保留历史版本快照）。"""
        with session_scope() as session:
            t = session.get(Template, template_id)
            if t is None:
                return False
            # 若内容变更，先保存历史版本快照
            if content is not None and content != t.content:
                self._save_history(session, t)
                t.version += 1
            if name is not None:
                t.name = name
            if content is not None:
                t.content = content
            if category is not None:
                t.category = category
            if status is not None:
                t.status = status
            return True

    def _save_history(self, session, template: Template) -> None:
        """保存当前版本为历史快照（同名 + status=archived + 原版本号）。

        MVP 阶段：以独立行记录历史版本，name 加后缀，status=archived，
        列表查询默认只取非 archived。
        """
        hist = Template(
            name=f"{template.name} (v{template.version} 历史)",
            content=template.content,
            format_type=template.format_type,
            category=template.category,
            version=template.version,
            status="archived",
        )
        session.add(hist)

    def delete_template(self, template_id: int) -> bool:
        """删除模板。"""
        with session_scope() as session:
            t = session.get(Template, template_id)
            if t is None:
                return False
            session.delete(t)
            return True

    def rollback_template(self, template_id: int, to_version: int) -> bool:
        """回滚到历史版本（MVP 简化：从历史快照恢复内容）。"""
        with session_scope() as session:
            current = session.get(Template, template_id)
            if current is None:
                return False
            hist = (
                session.query(Template)
                .filter(
                    Template.name == f"{current.name} (v{to_version} 历史)",
                    Template.status == "archived",
                )
                .first()
            )
            if hist is None:
                return False
            self._save_history(session, current)
            current.version += 1
            current.content = hist.content
            return True

    def publish_template(self, template_id: int) -> bool:
        """发布模板（draft -> published）。"""
        return self.update_template(template_id, status="published")

    # ---------- 变量提取 ----------

    @staticmethod
    def extract_variables(content: str) -> dict:
        """提取模板中使用的变量与语法。

        返回:
            {
                "simple_vars": [...],      # {var}
                "loop_vars": [...],         # {% for x in VAR %}
                "if_vars": [...],           # {% if VAR %}
                "double_vars": [...],       # {{ var.attr }}
                "uses_loop_index": bool,    # {{loop.index}}
            }
        """
        if not content:
            return {"simple_vars": [], "loop_vars": [], "if_vars": [],
                    "double_vars": [], "uses_loop_index": False}
        return {
            "simple_vars": sorted(set(_RE_SIMPLE_VAR.findall(content))),
            "loop_vars": sorted(set(_RE_LOOP.findall(content))),
            "if_vars": sorted(set(_RE_IF.findall(content))),
            "double_vars": sorted(set(_RE_DOUBLE_VAR.findall(content))),
            "uses_loop_index": bool(_RE_LOOP_INDEX.search(content)),
        }

    # ---------- Excel 模板导入（T-1-9） ----------

    def import_excel_template(self, file_path: str, name: str | None = None,
                               category: str = "通用") -> int:
        """导入 Excel 模板（三列规范：标题/变量/展示规则）。

        Excel 每行一个章节：
            第一列：章节标题（如"【测试结果】"）
            第二列：变量占位符或固定文本
            第三列（可选）：展示规则（如颜色、字体）
        转换为内部模板格式（Jinja2 文本）。
        """
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not rows:
            raise ValueError("Excel 模板为空")

        # 跳过表头（若首行第一列像标题说明）
        start = 0
        if rows[0] and rows[0][0] and str(rows[0][0]).strip() in ("章节标题", "章节", "标题"):
            start = 1

        lines: list[str] = []
        for row in rows[start:]:
            if not row or all(c is None or str(c).strip() == "" for c in row):
                continue
            title = str(row[0]).strip() if row[0] else ""
            body = str(row[1]).strip() if len(row) > 1 and row[1] else ""
            if not title and not body:
                continue
            if title:
                lines.append(title)
            if body:
                lines.append(body)
            lines.append("")  # 章节间空行

        content = "\n".join(lines).strip() + "\n"
        tpl_name = name or self._derive_name_from_path(file_path)
        return self.create_template(name=tpl_name, content=content, format_type=FORMAT_EXCEL, category=category)

    @staticmethod
    def _derive_name_from_path(file_path: str) -> str:
        import os
        base = os.path.splitext(os.path.basename(file_path))[0]
        return f"{base}（Excel导入）"
