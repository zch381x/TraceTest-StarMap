"""核心生成引擎。

对齐 PRD 4.3.2 节 9 条智能填充规则（M1 实现规则 1~8，规则 9 在 M2）：
- 规则 1：测试结果（纯手动选择，系统不自动判定）
- 规则 2：测试时间（从测试计划提取，可手动修改，半天粒度）
- 规则 3：测试环境（从测试计划提取，可手动修改，多选拼接逗号分隔）
- 规则 4：测试范围（从测试计划提取，可手动修改，不夸大原则）
- 规则 5：测试不充分内容（智能识别：缺陷阻塞 vs 测试范围）
- 规则 6：测试未覆盖内容（智能识别：Block/NA 标记）
- 规则 7：测试概述（智能生成：基于缺陷分布分析）
- 规则 8：测试主要问题（智能筛选：全部 P0 + 部分主流程 P1）

核心约束（must.md 第 6 章）：
- 测试结果必须手动选择，系统不得自动判定，无默认值
- 不夸大原则：仅提取实际执行过的功能模块，不自动补全
- 空值章节必须自动隐藏（通过 Jinja2 {% if %} 实现）
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from jinja2 import Environment, StrictUndefined

from core.config_seed import get_config
from core.coverage_analyzer import CoverageAnalyzer, CoverageItem
from core.defect_analyzer import DefectAnalyzer, DefectRecord, DefectStat
from core.import_service import ImportService
from core.template_service import TemplateService
from utils.date_parser import format_date_range, parse_date


@dataclass
class GenerationInput:
    """生成输入参数。

    对齐 TechnicalProposal.md 4.3 节 manual_inputs 结构。
    BUG-006：测试计划（计划模块）与执行数据（测试范围）分开。
    BUG-007：需求变更为文本输入。
    """

    template_id: int
    result: str | None = None                 # 规则1：必须手动选择
    start_date: str | None = None              # 规则2：含上午/下午
    end_date: str | None = None               # 规则2：含上午/下午
    environments: list[str] | None = None      # 规则3
    test_scope: list[dict] | None = None       # 规则4：实际执行的功能模块（执行数据）
    test_plan_modules: list[str] | None = None  # BUG-006：计划测试的功能模块（测试计划）
    requirement_change: list[str] | None = None  # BUG-007/010：需求变更文本列表（每行一条）
    data_source_ids: dict[str, int] = field(default_factory=dict)
    # data_source_ids: {"defect": id, "unexecuted_case": id, ...}
    insufficient_override: list[dict] | None = None
    uncovered_override: list[dict] | None = None

    def to_dict(self) -> dict:
        return {
            "template_id": self.template_id,
            "result": self.result,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "environments": self.environments,
            "test_scope": self.test_scope,
            "test_plan_modules": self.test_plan_modules,
            "requirement_change": self.requirement_change,
            "data_source_ids": self.data_source_ids,
            "insufficient_override": self.insufficient_override,
            "uncovered_override": self.uncovered_override,
        }


@dataclass
class GenerationOutput:
    """生成结果。"""

    plain_text: str          # 纯文本（无颜色）
    html: str                # 富文本 HTML（含颜色标记）
    variables_used: dict     # 实际填充的变量
    duration_ms: float       # 生成耗时（毫秒）

    def to_dict(self) -> dict:
        return {
            "plain_text": self.plain_text,
            "html": self.html,
            "variables_used": self.variables_used,
            "duration_ms": self.duration_ms,
        }


class GenerationEngine:
    """核心生成引擎：调度各分析器，按规则填充模板变量。"""

    def __init__(self) -> None:
        self.template_service = TemplateService()
        self.import_service = ImportService()
        self.defect_analyzer = DefectAnalyzer()
        self.coverage_analyzer = CoverageAnalyzer()

    def generate(self, manual_input: GenerationInput) -> GenerationOutput:
        """执行一次内容生成。

        Raises:
            ValueError: 测试结果未手动选择（对齐 must.md 规则 1：必须手动选择）
        """
        start_ts = time.time()

        # 规则 1：测试结果必须手动选择，系统不自动判定
        if not manual_input.result:
            raise ValueError("测试结果必须手动选择（系统不自动判定）")

        # 加载模板
        template = self.template_service.get_template(manual_input.template_id)
        if template is None:
            raise ValueError(f"模板不存在: id={manual_input.template_id}")
        template_content = template["content"]

        # 读取数据源缓存
        defect_records = self._load_defects(manual_input)
        test_plan_data = self._load_test_plan(manual_input)
        unexecuted_cases = self._load_unexecuted(manual_input)

        # 从测试计划提取默认值（规则 2/3/4 的默认来源）
        defaults = self._extract_defaults_from_plan(test_plan_data, manual_input)

        # 构建渲染上下文（各规则填充）
        context = self._build_context(
            manual_input, defaults, defect_records, test_plan_data, unexecuted_cases
        )

        # Jinja2 渲染（空值章节通过 {% if %} 自动隐藏）
        plain_text = self._render(template_content, context)

        # 富文本 HTML（含颜色标记，T-1-18 HtmlRenderer）
        from utils.html_renderer import HtmlRenderer
        html = HtmlRenderer().render(plain_text, manual_input.result, context)

        duration_ms = (time.time() - start_ts) * 1000
        return GenerationOutput(
            plain_text=plain_text,
            html=html,
            variables_used=self._summarize_variables(context),
            duration_ms=round(duration_ms, 2),
        )

    # ---------- 数据源加载 ----------

    def _load_defects(self, manual_input: GenerationInput) -> list[DefectRecord]:
        ds_id = manual_input.data_source_ids.get("defect")
        if not ds_id:
            return []
        raw = ImportService.get_cached_records(ds_id)
        return self.defect_analyzer.parse_records(raw)

    def _load_test_plan(self, manual_input: GenerationInput) -> dict:
        ds_id = manual_input.data_source_ids.get("test_plan")
        if not ds_id:
            return {}
        raw = ImportService.get_cached_records(ds_id)
        return raw[0] if raw else {}

    def _load_unexecuted(self, manual_input: GenerationInput) -> list[dict]:
        ds_id = manual_input.data_source_ids.get("unexecuted_case")
        if not ds_id:
            return []
        return ImportService.get_cached_records(ds_id)

    # ---------- 默认值提取（规则 2/3/4） ----------

    def _extract_defaults_from_plan(self, plan: dict, manual_input: GenerationInput) -> dict:
        """从测试计划提取时间、环境、范围的默认值。"""
        defaults: dict = {}
        # 规则 2：时间
        if not manual_input.start_date:
            defaults["start_date"] = parse_date(plan.get("start_date"))
        if not manual_input.end_date:
            defaults["end_date"] = parse_date(plan.get("end_date"))
        # 规则 3：环境
        if not manual_input.environments:
            env_raw = plan.get("environments")
            if env_raw:
                defaults["environments"] = [
                    e.strip() for e in str(env_raw).replace(";", ",").split(",") if e.strip()
                ]
        # 规则 4：测试范围（不夸大原则：仅提取实际执行的功能模块）
        if not manual_input.test_scope:
            modules_raw = plan.get("modules")
            if modules_raw:
                mod_names = [
                    m.strip() for m in str(modules_raw).replace(";", ",").split(",") if m.strip()
                ]
                defaults["test_scope"] = [{"name": m, "is_block_verified": False} for m in mod_names]
        return defaults

    # ---------- 上下文构建（规则 1~8） ----------

    def _build_context(
        self,
        manual_input: GenerationInput,
        defaults: dict,
        defects: list[DefectRecord],
        test_plan_data: dict,
        unexecuted_cases: list[dict],
    ) -> dict:
        """构建 Jinja2 渲染上下文，逐条应用规则 1~8。"""
        # 规则 1：测试结果（手动选择，已校验非空）
        result = manual_input.result

        # 规则 2：测试时间
        start_date = manual_input.start_date or defaults.get("start_date")
        end_date = manual_input.end_date or defaults.get("end_date")
        date_range = format_date_range(start_date, end_date)

        # 规则 3：测试环境（多选拼接为逗号分隔字符串）
        environments_list = manual_input.environments or defaults.get("environments") or []
        environments_str = "、".join(environments_list)

        # 规则 4：测试范围（不夸大原则：仅实际执行的功能模块）
        test_scope = manual_input.test_scope or defaults.get("test_scope") or []

        # 规则 7：测试概述（基于缺陷分布）
        stat = self.defect_analyzer.statistics(defects)
        overview_text = self._build_overview(stat)

        # 规则 5：测试不充分内容
        if manual_input.insufficient_override is not None:
            insufficient = [CoverageItem(**i) for i in manual_input.insufficient_override]
        else:
            insufficient = self.coverage_analyzer.analyze_insufficient(test_scope, defects)

        # 规则 6：测试未覆盖内容
        if manual_input.uncovered_override is not None:
            uncovered = [CoverageItem(**i) for i in manual_input.uncovered_override]
        else:
            # BUG-006：计划模块优先用 manual_input.test_plan_modules（测试计划与执行数据分开）
            # 兼容旧 test_plan 数据源的 modules 字段
            if manual_input.test_plan_modules is not None:
                plan_modules = manual_input.test_plan_modules
            else:
                plan_modules = self._extract_plan_modules(test_plan_data)
            uncovered = self.coverage_analyzer.analyze_uncovered(
                test_scope, plan_modules, unexecuted_cases
            )

        # 规则 8：测试主要问题（按平台分组）
        main_issues_grouped = self.defect_analyzer.filter_main_issues(defects)
        issues_android = main_issues_grouped.get("Android", [])
        issues_ios = main_issues_grouped.get("iOS", [])
        issues_web = main_issues_grouped.get("Web", [])

        context = {
            # 规则 1
            "result": result,
            # 规则 2
            "start_date": parse_date(start_date) or "",
            "end_date": parse_date(end_date) or "",
            # 规则 3
            "environments": environments_str,
            # 规则 4
            "test_scope": test_scope,
            # 规则 5
            "insufficient": self._items_to_dicts(insufficient),
            # 规则 6
            "uncovered": self._items_to_dicts(uncovered),
            # 规则 7
            "overview_text": overview_text,
            # 规则 8
            "issues_android": [{"title": d.title, "severity": d.severity[1:]} for d in issues_android],
            "issues_ios": [{"title": d.title, "severity": d.severity[1:]} for d in issues_ios],
            "issues_web": [{"title": d.title, "severity": d.severity[1:]} for d in issues_web],
            # 规则 9 预留（M2 实现）
            "major_risks": [],
            "minor_risks": [],
            # 概述统计（供 HtmlRenderer 颜色标记）
            "_stat": stat,
        }
        return context

    # ---------- 规则 7：测试概述 ----------

    def _build_overview(self, stat: DefectStat) -> str:
        """规则 7：基于缺陷分布生成概述段落（自动填空 + 句式润色）。

        段落模板（对齐 PRD 规则 7）：
        本次测试共提交缺陷 [总缺陷数] 个。其中严重问题 [P0数量] 个，占比 [P0占比]%；
        主要问题 [P1数量] 个，占比 [P1占比]%。
        严重问题包括：[列出P0缺陷标题，逗号分隔]。
        主要问题中，[模块A]、[模块B] 缺陷较多（分别为 [数量A] 个、[数量B] 个），需重点关注。
        """
        if stat.total == 0:
            return "本次测试未提交缺陷。"

        lines: list[str] = []
        # 第一句：总数 + P0/P1 占比
        lines.append(
            f"本次测试共提交缺陷 {stat.total} 个。"
            f"其中严重问题 {stat.p0_count} 个，占比 {stat.p0_ratio}%；"
            f"主要问题 {stat.p1_count} 个，占比 {stat.p1_ratio}%。"
        )
        # 第二句：严重问题标题
        if stat.p0_titles:
            lines.append(f"严重问题包括：{'、'.join(stat.p0_titles)}。")
        # 第三句：缺陷过多模块
        if stat.heavy_modules:
            mod_parts = "、".join(f"{m}（{c}个）" for m, c in stat.heavy_modules[:2])
            lines.append(f"主要问题中，{mod_parts} 缺陷较多，需重点关注。")

        # 句式润色（M1 简化：基于案例库高频句式，此处先直出，M2 接入案例学习）
        return "\n".join(lines)

    # ---------- 辅助 ----------

    def _extract_plan_modules(self, plan: dict) -> list[str]:
        """从测试计划提取计划测试的功能模块列表（用于规则 6 方法一）。"""
        raw = plan.get("modules")
        if not raw:
            return []
        return [m.strip() for m in str(raw).replace(";", ",").split(",") if m.strip()]

    @staticmethod
    def _items_to_dicts(items: list[CoverageItem]) -> list[dict]:
        return [{"name": i.name, "reason": i.reason} for i in items]

    def _render(self, template_content: str, context: dict) -> str:
        """Jinja2 渲染，空值章节通过 {% if %} 自动隐藏。

        使用宽松策略：未定义变量渲染为空字符串（避免模板中引用未提供变量时报错）。
        """
        env = Environment(autoescape=False)
        processed = self._preprocess_template(template_content)
        template = env.from_string(processed)
        return template.render(**context)

    @staticmethod
    def _preprocess_template(content: str) -> str:
        """预处理模板：将单括号简单变量 {var} 转为 Jinja2 双括号 {{var}}。

        保留 {% %} 控制语法与 {{ }} 双括号语法不变。
        仅转换形如 {result}、{start_date} 的单括号变量。
        """
        import re
        # 匹配 {word} 但不匹配 {% %} 和 {{ }}（排除已含 % 或前后为 { } 的情况）
        def replacer(match):
            inner = match.group(1)
            # 仅转换合法变量名（字母下划线开头）
            if re.match(r"^[a-zA-Z_]\w*$", inner):
                return f"{{{{{inner}}}}}"
            return match.group(0)

        # 匹配 {xxx}，但避免匹配 {{xxx}} 中的部分（用负向断言）
        pattern = re.compile(r"(?<!\{)\{([a-zA-Z_]\w*)\}(?!\})")
        return pattern.sub(replacer, content)

    @staticmethod
    def _summarize_variables(context: dict) -> dict:
        """汇总实际使用的变量（排除内部 _ 开头键）。"""
        return {k: v for k, v in context.items() if not k.startswith("_")}
