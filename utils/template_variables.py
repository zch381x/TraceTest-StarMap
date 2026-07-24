"""固定变量定义列表。

对齐 PRD 4.2.2 节系统预设变量与 must.md 第 5.2 节。
同时定义测试环境预定义列表（must.md 第 8 章，固定值不得增删）。
"""

from __future__ import annotations

# 系统预设变量名（对齐 must.md 第 5.2 节）
PRESET_VARIABLES = {
    "result": "测试结果（纯手动选择，系统不自动判定，无默认值）",
    "start_date": "起始时间（默认从测试计划提取，可手动修改）",
    "end_date": "结束时间（默认从测试计划提取，可手动修改）",
    "environments": "测试环境（默认从测试计划提取，可手动修改）",
    "test_scope": "测试范围（默认从测试计划提取，可手动修改）",
    "insufficient": "测试不充分内容（智能生成：缺陷阻塞 vs 测试范围）",
    "uncovered": "测试未覆盖内容（智能生成：Block/NA 标记）",
    "overview_text": "测试概述（智能生成：缺陷分布）",
    "main_issues": "测试主要问题（智能生成：全部 P0 + 部分 P1）",
    "risks": "项目风险（智能生成：综合前述章节）",
}

# 测试环境预定义列表（must.md 第 8 章，固定值不得增删）
ENVIRONMENT_OPTIONS = [
    ("test1", "测试环境 1"),
    ("test2", "测试环境 2"),
    ("test3", "测试环境 3"),
    ("test4", "测试环境 4"),
    ("test5", "测试环境 5"),
    ("mixlink", "混合链路环境"),
    ("rtcvcsin.ezv-test", "RTC VCS 测试环境"),
    ("IM：test12", "IM 服务测试环境 12"),
    ("IM：test13", "IM 服务测试环境 13"),
    ("api.ys7", "萤石 API 环境"),
]

# 环境选项值列表（用于复选框）
ENVIRONMENT_VALUES = [key for key, _ in ENVIRONMENT_OPTIONS]

# 环境值 -> 说明 映射
ENVIRONMENT_LABELS = dict(ENVIRONMENT_OPTIONS)

# 环境分类（BUG-003/008：分为 IM 测试环境、服务测试环境两类）
# BUG-008：api.ys7（IM线上环境）、mixlink（线上版本）归入 IM 类
IM_ENVIRONMENT_OPTIONS = [
    ("IM：test12", "IM 服务测试环境 12"),
    ("IM：test13", "IM 服务测试环境 13"),
    ("api.ys7", "萤石 API 环境（IM 线上）"),
    ("mixlink", "混合链路环境（线上版本）"),
]
SERVICE_ENVIRONMENT_OPTIONS = [
    ("test1", "测试环境 1"),
    ("test2", "测试环境 2"),
    ("test3", "测试环境 3"),
    ("test4", "测试环境 4"),
    ("test5", "测试环境 5"),
    ("rtcvcsin.ezv-test", "RTC VCS 测试环境"),
]

# 半天时段选项（BUG-002：测试时间改为上午/下午粒度）
HALFDAY_OPTIONS = ["上午", "下午"]

# 测试结果选项（must.md 规则 1：纯手动选择，无默认值）
RESULT_OPTIONS = ["测试通过", "测试不通过"]
