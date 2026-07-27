"""测试计划文本解析器。

BUG-012：从用户粘贴的测试计划文本中尝试提取关键内容：
- 起止时间（含上午/下午）
- 测试环境（匹配预定义环境关键字）
- 功能模块列表

测试计划文本格式不固定，采用启发式解析：
- 日期：识别 YYYY-MM-DD / YYYY年MM月DD日，含上午/下午
- 环境：匹配预定义环境列表中的关键字
- 模块：剩余非空行视为功能模块
"""

from __future__ import annotations

import re

from utils.template_variables import ENVIRONMENT_VALUES


def parse_test_plan_text(text: str) -> dict:
    """解析测试计划文本，提取关键字段。

    返回:
        {
            "start_date": str | None,   # "YYYY-MM-DD 上午/下午"
            "end_date": str | None,
            "environments": list[str],  # 匹配到的环境
            "modules": list[str],       # 功能模块
            "raw_lines": list[str],     # 原始非空行
        }
    """
    result = {
        "start_date": None,
        "end_date": None,
        "environments": [],
        "modules": [],
        "raw_lines": [],
    }
    if not text or not text.strip():
        return result

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    result["raw_lines"] = lines

    # 日期正则：YYYY-MM-DD 或 YYYY年MM月DD日，可能带 上午/下午 或 HH:MM
    date_re = re.compile(
        r"(\d{4})[/\-年](\d{1,2})[/\-月](\d{1,2})(?:\s*(上午|下午|AM|PM|\d{1,2}:\d{2}))?"
    )
    found_dates: list[str] = []
    for ln in lines:
        for m in date_re.finditer(ln):
            y, mo, d = m.group(1), m.group(2), m.group(3)
            suffix = m.group(4) or ""
            if "下午" in suffix or suffix.upper() == "PM":
                half = "下午"
            elif "上午" in suffix or suffix.upper() == "AM":
                half = "上午"
            elif ":" in suffix:
                half = "下午" if int(suffix.split(":")[0]) >= 12 else "上午"
            else:
                half = "上午"
            found_dates.append(f"{y}-{int(mo):02d}-{int(d):02d} {half}")

    if len(found_dates) >= 1:
        result["start_date"] = found_dates[0]
    if len(found_dates) >= 2:
        result["end_date"] = found_dates[1]

    # 环境匹配：扫描每行是否含预定义环境关键字
    env_found: list[str] = []
    for ln in lines:
        for env in ENVIRONMENT_VALUES:
            if env in ln and env not in env_found:
                env_found.append(env)
    result["environments"] = env_found

    # 功能模块：排除已被识别为日期/环境的行，剩余非空行视为模块
    used_lines: set[int] = set()
    for i, ln in enumerate(lines):
        # 含日期的行不算模块
        if date_re.search(ln):
            used_lines.add(i)
            continue
        # 含环境关键字的行不算模块
        if any(env in ln for env in ENVIRONMENT_VALUES):
            used_lines.add(i)
            continue
        # 含"时间""环境""日期"等标签词的行不算模块
        if re.search(r"(时间|环境|日期|起止|开始|结束|轮次)", ln) and len(ln) < 30:
            used_lines.add(i)
            continue
    candidate_modules = [lines[i] for i in range(len(lines)) if i not in used_lines]

    # BUG-013/014：复用清洗器，去除序号前缀、过滤标题行、截断"服务单元影响范围"
    from utils.test_scope_parser import clean_test_scope
    result["modules"] = clean_test_scope("\n".join(candidate_modules))

    return result
