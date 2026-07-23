"""预置标准模板（V3.0）。

对齐 PRD 附录 10.1 节模板示例，程序首次启动时写入。
"""

from __future__ import annotations

from core.template_service import FORMAT_TEXT, TemplateService

# 标准版 V3.0 模板内容（对齐 PRD 10.1）
STANDARD_V3_TEMPLATE = """【测试结果】 {result}
【测试时间】 {start_date} - {end_date}
【测试环境】 {environments}
【测试范围】
{% for item in test_scope %}{{loop.index}}. {{item.name}}{% if item.is_block_verified %}（本轮已验证通过）{% endif %}
{% endfor %}
{% if insufficient %}【测试不充分内容】
{% for item in insufficient %}{{loop.index}}. {{item.name}}（因{{item.reason}}）
{% endfor %}{% endif %}
{% if uncovered %}【测试未覆盖内容】
{% for item in uncovered %}{{loop.index}}. {{item.name}}（因{{item.reason}}）
{% endfor %}{% endif %}
【测试概述】
{{overview_text}}
{% if issues_android %}【测试主要问题】
Android端：
{% for issue in issues_android %}{{loop.index}}. {{issue.title}}（P{{issue.severity}}）
{% endfor %}{% endif %}{% if issues_ios %}iOS端：
{% for issue in issues_ios %}{{loop.index}}. {{issue.title}}（P{{issue.severity}}）
{% endfor %}{% endif %}
{% if major_risks %}【项目风险】
主要风险：
{% for risk in major_risks %}{{loop.index}}. {{risk.description}}
{% endfor %}{% endif %}{% if minor_risks %}次要风险：
{% for risk in minor_risks %}{{loop.index}}. {{risk.description}}
{% endfor %}{% endif %}
"""


def seed_standard_template() -> int | None:
    """写入标准 V3.0 模板（若不存在）。返回模板 ID。"""
    svc = TemplateService()
    existing = svc.list_templates()
    for t in existing:
        if t.name == "标准版 V3.0":
            return t.id
    tid = svc.create_template(
        name="标准版 V3.0",
        content=STANDARD_V3_TEMPLATE,
        format_type=FORMAT_TEXT,
        category="通用",
    )
    svc.publish_template(tid)
    return tid
