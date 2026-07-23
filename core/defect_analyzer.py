"""缺陷分析器。

对齐 PRD 规则 7（测试概述）与规则 8（测试主要问题）的数据统计需求：
- 当前轮次共提交缺陷数（总数量）
- 严重问题（P0）数量及占比
- 主要问题（P1）数量及占比
- 主要问题中缺陷过多的功能模块（缺陷数超过阈值，默认 ≥5，可配置）
- 按平台分组的缺陷列表（用于规则 8 排序）
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from core.config_seed import get_config


@dataclass
class DefectStat:
    """缺陷分布统计结果。"""

    total: int = 0
    p0_count: int = 0
    p1_count: int = 0
    p0_ratio: float = 0.0   # 百分比
    p1_ratio: float = 0.0   # 百分比
    p0_titles: list[str] = field(default_factory=list)
    # 模块 -> 缺陷数（用于识别缺陷过多的模块）
    module_counts: dict[str, int] = field(default_factory=dict)
    # 缺陷过多的模块（缺陷数 > 阈值）
    heavy_modules: list[tuple[str, int]] = field(default_factory=list)


@dataclass
class DefectRecord:
    """标准化缺陷记录。"""

    id: str
    title: str
    severity: str   # P0/P1/P2/P3...
    status: str | None = None
    platform: str | None = None
    module: str | None = None
    created_date: str | None = None

    @property
    def severity_level(self) -> int:
        """严重等级数值，P0=0, P1=1... 越小越严重。无法解析返回 99。"""
        s = (self.severity or "").upper().replace("P", "")
        try:
            return int(s)
        except ValueError:
            return 99


def normalize_severity(raw: str | None) -> str:
    """规范化严重等级为 P0/P1/P2... 形式。"""
    if not raw:
        return ""
    s = str(raw).strip().upper()
    # 提取 P+数字
    import re
    m = re.search(r"P?(\d+)", s)
    if m:
        return f"P{m.group(1)}"
    return s


def normalize_platform(raw: str | None) -> str:
    """规范化平台名（Android/iOS/Web）。"""
    if not raw:
        return "其他"
    s = str(raw).strip().lower()
    if "android" in s:
        return "Android"
    if "ios" in s:
        return "iOS"
    if "web" in s or "h5" in s:
        return "Web"
    return str(raw).strip()


class DefectAnalyzer:
    """缺陷分布分析与主要问题筛选。"""

    def parse_records(self, raw_records: list[dict]) -> list[DefectRecord]:
        """将原始 dict 列表解析为 DefectRecord 列表。"""
        out: list[DefectRecord] = []
        for r in raw_records:
            out.append(
                DefectRecord(
                    id=str(r.get("id") or r.get("ID") or ""),
                    title=str(r.get("title") or r.get("标题") or ""),
                    severity=normalize_severity(r.get("severity") or r.get("严重等级")),
                    status=r.get("status"),
                    platform=normalize_platform(r.get("platform") or r.get("所属平台")),
                    module=r.get("module") or r.get("关联功能模块"),
                    created_date=r.get("created_date") or r.get("创建日期"),
                )
            )
        return out

    def statistics(self, records: list[DefectRecord]) -> DefectStat:
        """统计缺陷分布（对齐规则 7）。"""
        stat = DefectStat(total=len(records))
        module_counter: Counter = Counter()
        for r in records:
            if r.severity == "P0":
                stat.p0_count += 1
                stat.p0_titles.append(r.title)
            elif r.severity == "P1":
                stat.p1_count += 1
            if r.module:
                module_counter[r.module] += 1

        stat.p0_ratio = round(stat.p0_count / stat.total * 100, 1) if stat.total else 0.0
        stat.p1_ratio = round(stat.p1_count / stat.total * 100, 1) if stat.total else 0.0
        stat.module_counts = dict(module_counter)

        # 缺陷过多的模块（缺陷数 > 阈值，默认 ≥5）
        threshold = get_config("overview_defect_threshold", 5)
        heavy = [(m, c) for m, c in module_counter.items() if c >= threshold]
        heavy.sort(key=lambda x: x[1], reverse=True)
        stat.heavy_modules = heavy
        return stat

    def filter_main_issues(self, records: list[DefectRecord]) -> dict[str, list[DefectRecord]]:
        """筛选主要问题（对齐规则 8）。

        - P0：全部列出，不遗漏
        - P1：仅列出影响主流程的（标题含关键字 / 核心模块 / 阻塞后续）
        - 按平台分组，组内按严重等级排序，同等级按创建时间降序

        返回: {platform: [DefectRecord, ...]}
        """
        # P1 主流程关键字（可配置扩展）
        main_flow_keywords = ("主流程", "核心功能", "关键路径")
        # 简化：P1 缺陷若标题含关键字则视为影响主流程
        # （核心模块/阻塞后续标记在 MVP 阶段以关键字近似）

        grouped: dict[str, list[DefectRecord]] = defaultdict(list)
        for r in records:
            if r.severity == "P0":
                grouped[r.platform or "其他"].append(r)
            elif r.severity == "P1":
                if any(kw in r.title for kw in main_flow_keywords):
                    grouped[r.platform or "其他"].append(r)
                # 非主流程 P1 不列出（对齐规则 8）

        # 组内排序：严重等级升序（P0<P1），同等级按创建时间降序
        for plat in grouped:
            grouped[plat].sort(key=lambda r: (r.severity_level, _sort_key_desc(r.created_date)))
        return dict(grouped)

    def unlisted_p1_count(self, records: list[DefectRecord]) -> int:
        """统计未列出的 P1 缺陷数（用于备注"另有X个主要问题未列出"）。"""
        main_flow_keywords = ("主流程", "核心功能", "关键路径")
        count = 0
        for r in records:
            if r.severity == "P1" and not any(kw in r.title for kw in main_flow_keywords):
                count += 1
        return count


def _sort_key_desc(date_str: str | None) -> str:
    """创建时间降序排序键（None 排最后）。"""
    return date_str or ""
