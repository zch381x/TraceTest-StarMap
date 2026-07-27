"""测试范围文本清洗器。

BUG-013/014：用户粘贴的测试计划文本含标题行、自带序号、标签行、非范围内容，
直接作为模块会导致序号堆叠与标题行混入。本模块清洗为干净的功能模块列表。

清洗规则：
1. 去除每行原有序号前缀（"1." "2." "1、" "1）" "1、" 等）
2. 过滤标题行/标签行（以【】开头的行、"需求变更："、"测试人员"、"测试设备" 等）
3. 截断非范围内容：遇到"服务单元影响范围"后停止（BUG-014）
4. 保留真正的功能模块条目（含子项，如"会前：智能预约会议..."）
"""

from __future__ import annotations

import re

# 序号前缀正则：匹配行首的 "1." "2." "1、" "1）" "1) " "1. " 等
_NUM_PREFIX_RE = re.compile(r"^\s*\d+\s*[.、）)]\s*")

# 需过滤的标题行/标签行关键字（行首匹配，整行短）
_LABEL_KEYWORDS = [
    "测试人员", "测试设备", "测试范围", "测试时间", "测试环境",
    "需求变更", "测试轮次", "测试结果",
]

# 需截断的非范围标签（遇到即停止，其后续内容不属于测试范围）
_STOP_KEYWORDS = [
    "服务单元影响范围",
]


def clean_test_scope(text: str) -> list[str]:
    """清洗测试范围文本，返回干净的功能模块列表。

    Args:
        text: 用户粘贴的测试计划/测试范围文本

    Returns:
        清洗后的功能模块列表（去序号、去标题行、截断非范围内容）
    """
    if not text or not text.strip():
        return []

    lines = text.splitlines()
    modules: list[str] = []

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        # BUG-014：遇到"服务单元影响范围"等停止关键字，截断后续内容
        if any(kw in line for kw in _STOP_KEYWORDS):
            break

        # 过滤标题行：以【开头（如【测试人员】【测试范围】）
        if line.startswith("【") and "】" in line:
            continue

        # 过滤标签行：以"测试人员："、"需求变更："等开头
        if any(line.startswith(kw) for kw in _LABEL_KEYWORDS):
            # 但"需求变更"可能后跟内容，整行作为标签过滤
            continue

        # 去除原有序号前缀（BUG-013：避免序号堆叠）
        cleaned = _NUM_PREFIX_RE.sub("", line).strip()
        if not cleaned:
            continue

        # 过滤纯标点/无意义行
        if len(cleaned) < 2:
            continue

        modules.append(cleaned)

    return modules


def clean_test_plan_modules(text: str) -> list[str]:
    """清洗测试计划模块（与测试范围同规则）。

    测试计划与执行数据分开后，两者都需清洗序号与标题行。
    """
    return clean_test_scope(text)
