"""数据源类型与字段定义。

对齐 must.md 第 4.3 节数据源类型枚举与 PRD 4.1 节关键字段。
"""

from __future__ import annotations

# 数据源类型枚举（固定值）
SOURCE_TEST_PLAN = "test_plan"
SOURCE_DEFECT = "defect"
SOURCE_CHANGE_REQUIREMENT = "change_requirement"
SOURCE_UNEXECUTED_CASE = "unexecuted_case"

ALL_SOURCE_TYPES = [
    SOURCE_TEST_PLAN,
    SOURCE_DEFECT,
    SOURCE_CHANGE_REQUIREMENT,
    SOURCE_UNEXECUTED_CASE,
]

# 各数据源关键字段定义（用于校验与映射）
# 字段名 -> (中文别名列表, 是否必填)
SOURCE_FIELD_SPECS = {
    SOURCE_DEFECT: {
        "id": (["ID", "缺陷ID", "id"], True),
        "title": (["标题", "缺陷标题", "title"], True),
        "severity": (["严重等级", "严重度", "severity", "等级"], True),
        "status": (["状态", "缺陷状态", "status"], False),
        "platform": (["所属平台", "平台", "platform"], False),
        "module": (["关联功能模块", "功能模块", "模块", "module"], False),
        "created_date": (["创建日期", "创建时间", "created_date"], False),
    },
    SOURCE_TEST_PLAN: {
        # 测试计划字段较灵活，主要提取时间、环境、功能模块
        "round": (["测试轮次", "轮次", "round"], False),
        "start_date": (["起始时间", "开始时间", "start_date", "开始日期"], False),
        "end_date": (["结束时间", "end_date", "结束日期"], False),
        "environments": (["测试环境", "环境", "environments"], False),
        "modules": (["功能模块", "测试模块", "modules"], False),
    },
    SOURCE_CHANGE_REQUIREMENT: {
        "title": (["变更标题", "标题", "title"], True),
        "change_type": (["变更类型", "类型", "change_type"], False),
        "arranged_test": (["是否已安排测试", "arranged_test"], False),
        "change_date": (["变更日期", "change_date"], False),
        "modules": (["影响功能模块", "功能模块", "modules"], False),
    },
    SOURCE_UNEXECUTED_CASE: {
        "case_id": (["用例ID", "用例编号", "case_id"], True),
        "module": (["功能模块", "模块", "module"], True),
        "status": (["状态", "用例状态", "status"], True),  # Block/NA
        "block_reason": (["Block原因", "阻塞原因", "block_reason"], False),
        "na_tag": (["NA标签", "na_tag"], False),
    },
}

# 数据源可读名称
SOURCE_TYPE_LABELS = {
    SOURCE_TEST_PLAN: "测试计划与执行数据",
    SOURCE_DEFECT: "缺陷数据",
    SOURCE_CHANGE_REQUIREMENT: "需求变更数据",
    SOURCE_UNEXECUTED_CASE: "未执行用例分析数据",
}
