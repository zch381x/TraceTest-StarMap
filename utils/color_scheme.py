"""颜色方案配置。

对齐 must.md 第 7 章颜色标记规范（Hex 值固定，不得更改）：
- 测试通过：绿色 #00AA00
- 测试不通过：红色 #DD0000
- 严重问题占比 > 阈值：占比数值红色
- P0 标题：红色加粗
- "主要风险"文字：橙色 #FF8C00
"""

from __future__ import annotations

# 颜色常量（Hex 值固定，对齐 must.md 第 7 章）
COLOR_PASS = "#00AA00"        # 测试通过 - 绿色
COLOR_FAIL = "#DD0000"        # 测试不通过 - 红色
COLOR_P0_BOLD = "#DD0000"     # P0 标题 - 红色加粗（与不通过同色，加粗区分）
COLOR_MAJOR_RISK = "#FF8C00"  # "主要风险"文字 - 橙色
COLOR_OVERVIEW_RATIO = "#DD0000"  # 概述严重问题占比超阈值 - 红色

# 默认颜色方案（存入 system_configs.color_scheme）
DEFAULT_COLOR_SCHEME = {
    "pass": COLOR_PASS,
    "fail": COLOR_FAIL,
    "p0_bold": COLOR_P0_BOLD,
    "major_risk": COLOR_MAJOR_RISK,
    "overview_ratio": COLOR_OVERVIEW_RATIO,
}

# 概述中严重问题占比超阈值显示红色的阈值（可配置）
DEFAULT_OVERVIEW_RATIO_THRESHOLD = 10  # 百分比，>10% 显示红色


def get_color_scheme(config_value: dict | None = None) -> dict:
    """合并默认颜色方案与用户配置，保证关键字段始终存在。"""
    scheme = dict(DEFAULT_COLOR_SCHEME)
    if config_value:
        scheme.update(config_value)
    return scheme
