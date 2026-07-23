"""覆盖分析器。

对齐 PRD 规则 5（测试不充分内容）与规则 6（测试未覆盖内容）：
- 规则 5：测试内容有覆盖到，但因缺陷阻塞或环境问题导致无法充分测试
- 规则 6：测试内容有计划但未进行测试（Block/NA 标记）

核心约束（must.md 第 6 章）：空值时必须自动隐藏章节。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from core.config_seed import get_config
from core.defect_analyzer import DefectRecord


@dataclass
class CoverageItem:
    """不充分/未覆盖条目。"""

    name: str           # 功能模块名
    reason: str         # 原因描述


@dataclass
class CoverageResult:
    """覆盖分析结果。"""

    insufficient: list[CoverageItem] = field(default_factory=list)  # 测试不充分
    uncovered: list[CoverageItem] = field(default_factory=list)      # 测试未覆盖


class CoverageAnalyzer:
    """测试不充分与未覆盖内容识别。"""

    def analyze_insufficient(
        self,
        test_scope: list[dict],
        defects: list[DefectRecord],
        env_issues: dict[str, str] | None = None,
    ) -> list[CoverageItem]:
        """规则 5：识别测试不充分内容。

        条件（满足任一即视为不充分）：
        - 功能模块在测试范围中已标记为执行，且关联缺陷数超过阈值（默认 ≥3）
        - 该模块存在 P0/P1 严重阻塞缺陷
        - 该模块测试环境存在已知问题

        Args:
            test_scope: 测试范围（实际执行），每项含 name
            defects: 缺陷记录列表
            env_issues: {模块名: 环境问题描述}，可选
        """
        if not test_scope:
            return []

        threshold = get_config("insufficient_defect_threshold", 3)
        env_issues = env_issues or {}

        # 模块 -> 缺陷计数
        module_defects: dict[str, list[DefectRecord]] = defaultdict(list)
        for d in defects:
            if d.module:
                module_defects[d.module].append(d)

        scope_names = [item.get("name", "") for item in test_scope if item.get("name")]
        items: list[CoverageItem] = []

        for name in scope_names:
            mods = module_defects.get(name, [])
            reasons: list[str] = []

            # 条件1：缺陷数超过阈值
            if len(mods) >= threshold:
                reasons.append(f"关联缺陷 {len(mods)} 个，超过阈值 {threshold}，部分用例无法充分执行")

            # 条件2：存在 P0/P1 严重阻塞缺陷
            severe = [d for d in mods if d.severity in ("P0", "P1")]
            if severe:
                block_ids = "、".join(d.id for d in severe[:3])
                reasons.append(f"因缺陷 {block_ids} 阻塞，仅执行了正向用例")

            # 条件3：环境问题
            if name in env_issues:
                reasons.append(env_issues[name])

            if reasons:
                items.append(CoverageItem(name=name, reason="；".join(reasons)))

        return items

    def analyze_uncovered(
        self,
        test_scope: list[dict],
        test_plan_modules: list[str] | None = None,
        unexecuted_cases: list[dict] | None = None,
    ) -> list[CoverageItem]:
        """规则 6：识别测试未覆盖内容。

        方法一：对比测试范围与测试计划，找出有计划但未执行的功能模块。
        方法二：从未执行用例分析模块识别 Block/NA 标记的功能模块。

        Args:
            test_scope: 测试范围（实际执行），每项含 name
            test_plan_modules: 测试计划中计划测试的功能模块列表
            unexecuted_cases: 未执行用例记录列表（含 module/status/block_reason/na_tag）
        """
        items: list[CoverageItem] = []
        seen: set[str] = set()

        scope_names = {item.get("name", "") for item in test_scope if item.get("name")}

        # 方法一：计划 vs 范围
        if test_plan_modules:
            for mod in test_plan_modules:
                if mod and mod not in scope_names and mod not in seen:
                    seen.add(mod)
                    items.append(CoverageItem(name=mod, reason="有计划但本轮未执行"))

        # 方法二：未执行用例 Block/NA 标记
        if unexecuted_cases:
            block_reasons = get_config("uncovered_block_reasons", ["缺陷阻塞", "环境阻塞", "需求阻塞"])
            mod_status: dict[str, list[str]] = defaultdict(list)
            for case in unexecuted_cases:
                mod = case.get("module") or case.get("功能模块")
                status = str(case.get("status") or case.get("状态") or "").strip()
                if mod and status:
                    mod_status[mod].append(status)

            for mod, statuses in mod_status.items():
                if mod in seen:
                    continue
                has_block = any("block" in s.lower() for s in statuses)
                has_na = any(s.upper() == "NA" or "na" in s.lower() for s in statuses)
                if has_block or has_na:
                    seen.add(mod)
                    if has_na:
                        reason = "因需求变更未纳入本轮测试范围，全部用例标记为NA"
                    else:
                        reason = "因缺陷阻塞，全部用例无法执行"
                    items.append(CoverageItem(name=mod, reason=reason))

        return items
