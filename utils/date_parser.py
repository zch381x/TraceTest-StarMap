"""日期解析工具。

对齐 PRD 规则 2：测试时间格式 XXXX年XX月XX日 XX:XX，颗粒度为半天（精确到上午/下午，如 09:00 或 14:00）。
"""

from __future__ import annotations

import re
from datetime import datetime

# 半天粒度时间点
MORNING_TIME = "09:00"
AFTERNOON_TIME = "14:00"


def parse_date(raw: str | None) -> str | None:
    """解析日期为标准格式。

    BUG-002：支持上午/下午粒度。
    - '2025-03-10 上午' -> '2025年03月10日 上午'
    - '2025-03-10 下午' -> '2025年03月10日 下午'
    - '2025-03-10 09:00' -> '2025年03月10日 09:00'（兼容旧格式）
    - '2025-03-10' -> '2025年03月10日 上午'（无时段默认上午）
    """
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None

    # 提取日期部分（年月日）
    m = re.search(r"(\d{4})[/\-年](\d{1,2})[/\-月](\d{1,2})", s)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))

    # 优先识别上午/下午（BUG-002）
    if "下午" in s:
        halfday = "下午"
    elif "上午" in s:
        halfday = "上午"
    else:
        # 检查是否含 HH:MM 时分
        tm = re.search(r"(\d{1,2}):(\d{2})", s)
        if tm:
            # 兼容旧 HH:MM 格式
            hh, mm = int(tm.group(1)), int(tm.group(2))
            try:
                return datetime(y, mo, d, hh, mm).strftime("%Y年%m月%d日 %H:%M")
            except ValueError:
                return None
        # 无时段默认上午
        halfday = "上午"
    try:
        return f"{y}年{mo:02d}月{d:02d}日 {halfday}"
    except ValueError:
        return None


def format_date_range(start: str | None, end: str | None) -> str:
    """格式化时间区间：'YYYY年MM月DD日 HH:MM - YYYY年MM月DD日 HH:MM'。"""
    s = parse_date(start) or ""
    e = parse_date(end) or ""
    if s and e:
        return f"{s} - {e}"
    return s or e or ""


def to_halfday_time(dt: datetime) -> str:
    """将时间规范到半天粒度（上午 09:00 / 下午 14:00）。"""
    if dt.hour < 12:
        return MORNING_TIME
    return AFTERNOON_TIME
