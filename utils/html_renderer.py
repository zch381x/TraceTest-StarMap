"""富文本渲染器。

对齐 must.md 第 7 章颜色标记规范（Hex 值固定）：
- 【测试结果】测试通过 -> 绿色 #00AA00；测试不通过 -> 红色 #DD0000
- 【测试概述】严重问题占比 > 阈值 -> 占比数值红色
- 【测试主要问题】P0 标题 -> 红色加粗
- 【项目风险】"主要风险"文字 -> 橙色 #FF8C00

将生成引擎输出的纯文本转换为带颜色标记的 HTML，供预览/导出/复制使用。
"""

from __future__ import annotations

import html as html_lib
import re

from core.config_seed import get_config
from utils.color_scheme import (
    COLOR_FAIL,
    COLOR_MAJOR_RISK,
    COLOR_OVERVIEW_RATIO,
    COLOR_PASS,
    COLOR_P0_BOLD,
)


class HtmlRenderer:
    """将纯文本生成结果转换为带颜色标记的 HTML。"""

    def render(self, plain_text: str, result: str | None, context: dict) -> str:
        """渲染纯文本为富文本 HTML。

        Args:
            plain_text: 生成引擎输出的纯文本
            result: 测试结果（"测试通过"/"测试不通过"），用于规则 1 颜色
            context: 渲染上下文（含 _stat 等统计信息）
        """
        color_scheme = get_config("color_scheme") or {}
        color_pass = color_scheme.get("pass", COLOR_PASS)
        color_fail = color_scheme.get("fail", COLOR_FAIL)
        color_p0 = color_scheme.get("p0_bold", COLOR_P0_BOLD)
        color_major_risk = color_scheme.get("major_risk", COLOR_MAJOR_RISK)
        color_ratio = color_scheme.get("overview_ratio", COLOR_OVERVIEW_RATIO)

        ratio_threshold = get_config("overview_ratio_threshold", 10)
        stat = context.get("_stat")

        # 按行处理，转义 HTML 特殊字符
        lines = plain_text.splitlines()
        html_lines: list[str] = []
        for line in lines:
            rendered = self._render_line(
                line, result, stat, color_pass, color_fail, color_p0,
                color_major_risk, color_ratio, ratio_threshold,
            )
            html_lines.append(rendered)

        # 包裹为 HTML 段落
        body = "<br>".join(html_lines)
        return f"<div style='font-family: Microsoft YaHei, sans-serif; font-size: 14px;'>{body}</div>"

    def _render_line(
        self, line: str, result: str | None, stat,
        color_pass: str, color_fail: str, color_p0: str,
        color_major_risk: str, color_ratio: str, ratio_threshold: int,
    ) -> str:
        """渲染单行，应用颜色标记规则。"""
        escaped = html_lib.escape(line)

        # 规则 1：【测试结果】行，结果文字染色
        if line.startswith("【测试结果】"):
            value = line[len("【测试结果】"):].strip()
            color = color_pass if result == "测试通过" else color_fail
            return (
                f"<b>【测试结果】</b> "
                f"<span style='color: {color}; font-weight: bold;'>{html_lib.escape(value)}</span>"
            )

        # 规则 7：【测试概述】中占比数值染色（严重问题占比 > 阈值）
        if line.startswith("本次测试共提交缺陷") and stat is not None:
            return self._color_overview_ratios(escaped, stat, color_ratio, ratio_threshold)

        # 规则 8：【测试主要问题】P0 标题红色加粗
        if "（P0）" in line or "(P0)" in line:
            # 整行 P0 标题红色加粗（保留编号）
            return f"<span style='color: {color_p0}; font-weight: bold;'>{escaped}</span>"

        # 规则 9：【项目风险】"主要风险"文字橙色
        if line.strip() == "主要风险：" or line.strip() == "主要风险":
            return f"<span style='color: {color_major_risk}; font-weight: bold;'>{escaped}</span>"

        # 章节标题加粗
        if line.startswith("【") and "】" in line:
            idx = line.index("】") + 1
            title = html_lib.escape(line[:idx])
            rest = html_lib.escape(line[idx:])
            return f"<b>{title}</b>{rest}"

        # 平台分组标题（Android端：/iOS端：/Web端：）
        if re.match(r"^(Android端|iOS端|Web端)：?$", line.strip()):
            return f"<b>{escaped}</b>"

        return escaped

    def _color_overview_ratios(
        self, escaped_line: str, stat, color_ratio: str, ratio_threshold: int
    ) -> str:
        """规则 7：概述行中，严重问题占比超阈值时占比数值显示红色。"""
        if stat.p0_ratio > ratio_threshold:
            # 将 "占比 X%" 中的 X% 染红（针对严重问题占比）
            # 严重问题占比出现在 "严重问题 N 个，占比 X%" 部分
            pattern = r"(严重问题 \d+ 个，占比 )(\d+(?:\.\d+)?%)"
            replaced = re.sub(
                pattern,
                lambda m: f"{m.group(1)}<span style='color: {color_ratio}; font-weight: bold;'>{m.group(2)}</span>",
                escaped_line,
            )
            return replaced
        return escaped_line
