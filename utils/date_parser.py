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
    """解析日期为标准格式 'YYYY年MM月DD日 HH:MM'。

    支持多种输入：
    - '2025-03-10 09:00'
    - '2025/03/10 14:00'
    - '2025年03月10日 09:00'
    - '2025-03-10'（无时间则默认 09:00）
    """
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None

    # 尝试 dateparser 灵活解析
    try:
        import dateparser
        dt = dateparser.parse(s, languages=["zh", "en"])
        if dt:
            return dt.strftime("%Y年%m月%d日 %H:%M")
    except Exception:  # noqa: BLE001
        pass

    # 正则兜底：提取日期与时间
    m = re.search(r"(\d{4})[/\-年](\d{1,2})[/\-月](\d{1,2})", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        tm = re.search(r"(\d{1,2}):(\d{2})", s)
        if tm:
            hh, mm = int(tm.group(1)), int(tm.group(2))
        else:
            hh, mm = 9, 0
        try:
            return datetime(y, mo, d, hh, mm).strftime("%Y年%m月%d日 %H:%M")
        except ValueError:
            return None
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
