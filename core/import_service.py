"""数据导入服务。

对齐 must.md 第 4.3 节：支持 Excel/CSV/JSON 三种格式，字段级校验与错误提示。
解析为统一 records 列表（每条为 dict），并按数据源类型做字段映射与校验。

T-1-4：解析与校验。
T-1-5：数据源缓存（data_source_configs.data_cache）。
T-1-6：测试计划与缺陷两类数据源导入适配。
"""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import openpyxl

from core.data_source_types import (
    SOURCE_FIELD_SPECS,
    SOURCE_TYPE_LABELS,
    ALL_SOURCE_TYPES,
)
from models.base import session_scope
from models.data_source import DataSourceConfig


class ImportError(Exception):
    """数据导入异常，携带字段级错误信息。"""


@dataclass
class ImportSummary:
    """导入结果摘要。"""

    source_type: str
    display_name: str
    file_path: str
    record_count: int
    fields: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    data_source_id: int | None = None

    def to_dict(self) -> dict:
        return {
            "source_type": self.source_type,
            "display_name": self.display_name,
            "file_path": self.file_path,
            "record_count": self.record_count,
            "fields": self.fields,
            "warnings": self.warnings,
            "data_source_id": self.data_source_id,
        }


class ImportService:
    """数据导入服务：解析文件 → 字段映射 → 校验 → 缓存入库。"""

    # 支持的文件格式
    SUPPORTED_EXCEL = (".xlsx", ".xls")  # .xlsx→openpyxl, .xls→xlrd
    SUPPORTED_CSV = (".csv",)
    SUPPORTED_JSON = (".json",)

    def import_file(self, file_path: str, source_type: str) -> ImportSummary:
        """导入数据文件。

        Args:
            file_path: 本地文件路径
            source_type: 数据源类型（core.data_source_types.ALL_SOURCE_TYPES）

        Returns:
            ImportSummary 导入摘要

        Raises:
            ImportError: 文件不存在/格式不支持/必填字段缺失等
        """
        if source_type not in ALL_SOURCE_TYPES:
            raise ImportError(f"不支持的数据源类型: {source_type}")

        if not os.path.exists(file_path):
            raise ImportError(f"文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()

        # 按格式解析为 records（list[dict]）
        if ext == ".xls":
            records, raw_fields = self._parse_xls(file_path)
        elif ext == ".xlsx":
            records, raw_fields = self._parse_excel(file_path)
        elif ext in self.SUPPORTED_CSV:
            records, raw_fields = self._parse_csv(file_path)
        elif ext in self.SUPPORTED_JSON:
            records, raw_fields = self._parse_json(file_path)
        else:
            raise ImportError(
                f"不支持的文件格式: {ext}（仅支持 .xlsx/.xls/.csv/.json）"
            )

        if not records:
            raise ImportError("文件无有效数据行")

        # 字段映射：原始字段名 -> 标准字段名
        field_spec = SOURCE_FIELD_SPECS.get(source_type, {})
        mapped_records, warnings = self._map_fields(records, field_spec, source_type)

        # 字段校验：必填字段缺失则报错
        self._validate_required(mapped_records, field_spec, source_type)

        # 缓存入库（T-1-5）
        display_name = self._build_display_name(file_path, source_type)
        ds_id = self._save_to_cache(source_type, display_name, file_path, mapped_records)

        return ImportSummary(
            source_type=source_type,
            display_name=display_name,
            file_path=file_path,
            record_count=len(mapped_records),
            fields=list(field_spec.keys()) if field_spec else raw_fields,
            warnings=warnings,
            data_source_id=ds_id,
        )

    # ---------- 解析器 ----------

    def _parse_excel(self, file_path: str) -> tuple[list[dict], list[str]]:
        """解析 .xlsx Excel（首行为表头，openpyxl）。"""
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if not rows:
            return [], []
        headers = [str(c).strip() if c is not None else "" for c in rows[0]]
        records = []
        for row in rows[1:]:
            if all(c is None or str(c).strip() == "" for c in row):
                continue  # 跳过空行
            rec = {headers[i]: row[i] for i in range(len(headers)) if i < len(row)}
            records.append(rec)
        return records, headers

    def _parse_xls(self, file_path: str) -> tuple[list[dict], list[str]]:
        """解析 .xls 旧格式 Excel（首行为表头，xlrd）。

        BUG-005：缺陷数据为 .xls 文件时 openpyxl 不支持，改用 xlrd 解析。
        BUG-011：xlrd 缺失时给出明确提示（需用 .venv 或安装 xlrd）。
        xlrd 2.0+ 仅支持 .xls（不再支持 .xlsx），正好适配。
        """
        try:
            import xlrd
        except ImportError:
            raise ImportError(
                "解析 .xls 文件需要 xlrd 库，但当前 Python 环境未安装。\n"
                "请使用项目虚拟环境启动：.venv/Scripts/python.exe main.py\n"
                "或在当前环境执行：pip install xlrd"
            ) from None

        book = xlrd.open_workbook(file_path)
        sheet = book.sheet_by_index(0)
        if sheet.nrows == 0:
            return [], []
        headers = [str(sheet.cell_value(0, c)).strip() if sheet.cell_value(0, c) else "" for c in range(sheet.ncols)]
        records = []
        for r in range(1, sheet.nrows):
            row = [sheet.cell_value(r, c) for c in range(sheet.ncols)]
            if all(str(c).strip() == "" for c in row):
                continue  # 跳过空行
            rec = {headers[c]: row[c] for c in range(len(headers))}
            records.append(rec)
        return records, headers

    def _parse_csv(self, file_path: str) -> tuple[list[dict], list[str]]:
        """解析 CSV（首行为表头，兼容 UTF-8/GBK）。"""
        # 尝试 UTF-8，失败回退 GBK（Windows 导出常见）
        for encoding in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
            try:
                with open(file_path, newline="", encoding=encoding) as f:
                    reader = csv.DictReader(f)
                    records = [dict(r) for r in reader]
                    return records, list(reader.fieldnames or [])
            except UnicodeDecodeError:
                continue
        raise ImportError("CSV 编码无法识别（尝试 UTF-8/GBK 均失败）")

    def _parse_json(self, file_path: str) -> tuple[list[dict], list[str]]:
        """解析 JSON（支持数组或 {data:[...]} 结构）。"""
        for encoding in ("utf-8-sig", "utf-8", "gbk"):
            try:
                with open(file_path, encoding=encoding) as f:
                    obj = json.load(f)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ImportError("JSON 编码无法识别")
        if isinstance(obj, list):
            records = obj
        elif isinstance(obj, dict) and isinstance(obj.get("data"), list):
            records = obj["data"]
        elif isinstance(obj, dict):
            records = [obj]
        else:
            raise ImportError("JSON 结构不支持（需为对象数组或 {data:[...]}）")
        # 字段集合
        fields: list[str] = []
        for r in records:
            if isinstance(r, dict):
                for k in r.keys():
                    if k not in fields:
                        fields.append(k)
        return records, fields

    # ---------- 字段映射与校验 ----------

    def _map_fields(
        self,
        records: list[dict],
        field_spec: dict,
        source_type: str,
    ) -> tuple[list[dict], list[str]]:
        """将原始字段名映射为标准字段名。"""
        if not field_spec:
            # 无标准字段定义的数据源，原样返回
            return records, []

        # 构建 原始字段名 -> 标准字段名 映射（大小写不敏感）
        alias_map: dict[str, str] = {}
        for std_name, (aliases, _required) in field_spec.items():
            for alias in aliases:
                alias_map[alias.lower()] = std_name

        mapped: list[dict] = []
        warnings: list[str] = []
        for idx, rec in enumerate(records, start=2):  # 行号从 2 起（首行表头）
            new_rec: dict[str, Any] = {}
            for raw_key, value in rec.items():
                if raw_key is None:
                    continue
                std = alias_map.get(str(raw_key).strip().lower())
                if std:
                    new_rec[std] = self._normalize_value(value)
                else:
                    # 未知字段保留原始键
                    new_rec[str(raw_key)] = self._normalize_value(value)
            mapped.append(new_rec)

        # 检查是否有任何记录缺失全部标准字段
        std_names = set(field_spec.keys())
        if std_names and not any(std_names.intersection(r.keys()) for r in mapped):
            warnings.append(
                f"未匹配到任何标准字段，请检查表头是否包含: {list(std_names)}"
            )
        return mapped, warnings

    def _validate_required(self, records: list[dict], field_spec: dict, source_type: str) -> None:
        """校验必填字段，缺失则抛出字段级错误。"""
        if not field_spec:
            return
        required = [name for name, (_aliases, req) in field_spec.items() if req]
        if not required:
            return
        for idx, rec in enumerate(records, start=2):
            missing = [f for f in required if not rec.get(f)]
            if missing:
                raise ImportError(
                    f"第 {idx} 行缺少必填字段: {missing}（数据源: {SOURCE_TYPE_LABELS.get(source_type, source_type)}）"
                )

    @staticmethod
    def _normalize_value(value: Any) -> Any:
        """规范化值：None/空串保留为 None，其余转字符串去首尾空白。"""
        if value is None:
            return None
        s = str(value).strip()
        return s if s != "" else None

    @staticmethod
    def _build_display_name(file_path: str, source_type: str) -> str:
        """生成可读名称，如"2025-03-17 测试计划与执行数据"。"""
        label = SOURCE_TYPE_LABELS.get(source_type, source_type)
        mtime = datetime.now().strftime("%Y-%m-%d")
        try:
            ts = datetime.fromtimestamp(os.path.getmtime(file_path))
            mtime = ts.strftime("%Y-%m-%d")
        except OSError:
            pass
        return f"{mtime} {label}"

    # ---------- 缓存入库（T-1-5） ----------

    def _save_to_cache(
        self,
        source_type: str,
        display_name: str,
        file_path: str,
        records: list[dict],
    ) -> int:
        """将解析后的数据缓存到 data_source_configs.data_cache（JSON）。"""
        cache_json = json.dumps(records, ensure_ascii=False, default=str)
        with session_scope() as session:
            cfg = DataSourceConfig(
                source_type=source_type,
                display_name=display_name,
                file_path=file_path,
                last_sync_time=datetime.now(),
                data_cache=cache_json,
            )
            session.add(cfg)
            session.flush()
            return cfg.id

    # ---------- 读取缓存 ----------

    @staticmethod
    def get_cached_records(data_source_id: int) -> list[dict]:
        """从缓存读取某数据源的记录。"""
        with session_scope() as session:
            cfg = session.get(DataSourceConfig, data_source_id)
            if cfg is None:
                raise ImportError(f"数据源不存在: id={data_source_id}")
            if not cfg.data_cache:
                return []
            return json.loads(cfg.data_cache)

    @staticmethod
    def list_data_sources(source_type: str | None = None) -> list[dict]:
        """列出已导入的数据源。"""
        with session_scope() as session:
            q = session.query(DataSourceConfig)
            if source_type:
                q = q.filter_by(source_type=source_type)
            rows = q.order_by(DataSourceConfig.created_at.desc()).all()
            return [
                {
                    "id": r.id,
                    "source_type": r.source_type,
                    "display_name": r.display_name,
                    "file_path": r.file_path,
                    "last_sync_time": r.last_sync_time.isoformat() if r.last_sync_time else None,
                }
                for r in rows
            ]

    @staticmethod
    def delete_data_source(data_source_id: int) -> bool:
        """删除数据源缓存。"""
        with session_scope() as session:
            cfg = session.get(DataSourceConfig, data_source_id)
            if cfg is None:
                return False
            session.delete(cfg)
            return True

    @staticmethod
    def preview_data_source(data_source_id: int, limit: int = 50) -> dict:
        """预览数据源内容（字段 + 前 N 行）。"""
        records = ImportService.get_cached_records(data_source_id)
        fields: list[str] = []
        for r in records:
            for k in r.keys():
                if k not in fields:
                    fields.append(k)
        return {"fields": fields, "rows": records[:limit], "total": len(records)}
