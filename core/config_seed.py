"""系统配置预置数据初始化。

对齐 TechnicalProposal.md 3.5 节预置配置项与 must.md 第 7、8 章。
程序首次启动时调用 seed_system_configs() 写入默认配置；已存在的键不覆盖。
"""

from __future__ import annotations

import json

from models.base import session_scope
from models.system_config import SystemConfig
from utils.color_scheme import DEFAULT_COLOR_SCHEME
from utils.template_variables import ENVIRONMENT_VALUES

# 预置配置项（config_key -> (config_value, description)）
PRESET_CONFIGS = {
    # 缺陷阈值（对齐 must.md 规则 5、规则 7）
    "insufficient_defect_threshold": (3, "不充分内容判断缺陷阈值：功能模块关联缺陷数超过此值视为不充分"),
    "overview_defect_threshold": (5, "概述中主要问题模块的缺陷数阈值"),
    "overview_ratio_threshold": (10, "概述中严重问题占比超此值(%)时占比数值显示红色"),
    # 未覆盖识别的 Block 原因（对齐 must.md 规则 6）
    "uncovered_block_reasons": (
        ["缺陷阻塞", "环境阻塞", "需求阻塞"],
        "未覆盖识别的 Block 原因列表",
    ),
    # 测试环境预定义列表（对齐 must.md 第 8 章，固定值）
    "environment_list": (ENVIRONMENT_VALUES, "测试环境预定义列表（固定值，不得增删）"),
    # 颜色方案（对齐 must.md 第 7 章）
    "color_scheme": (DEFAULT_COLOR_SCHEME, "颜色标记方案（Hex 值固定）"),
    # 项目风险预置模板（对齐 PRD 规则 9）
    "risk_templates": (
        [
            {
                "id": "new_req_many_bugs",
                "trigger": "新增需求实现缺陷较多",
                "description": "本项目新需求实现bug较多（研发要做好充分自测后再提测，避免引入新缺陷），有增加测试轮次的风险。",
                "severity": "major",
            },
            {
                "id": "no_compat_test",
                "trigger": "未做兼容专项测试（检测到测试设备包含客户端，且无兼容测试标记）",
                "description": "本项目由于时间关系且测试设备有限，不进行兼容测试专项，可能存在兼容风险。",
                "severity": "minor",
            },
            {
                "id": "severe_block_flow",
                "trigger": "存在严重影响测试流程的问题（如P0主流程缺陷阻塞后续测试）",
                "description": "轮次中存在严重影响测试流程的问题，包括但不限于严重主流程缺陷导致无法继续后续功能测试。",
                "severity": "major",
            },
            {
                "id": "req_change_after_test",
                "trigger": "测试过程中出现新增需求或需求变更",
                "description": "已经提测后又新增需求或需求变更，影响测试周期，建议评估是否增加测试轮次。",
                "severity": "major",
            },
            {
                "id": "insufficient_many",
                "trigger": "测试不充分内容较多",
                "description": "因[模块A/B]测试不充分，存在上线后该模块功能不稳定的风险。",
                "severity": "major",
            },
            {
                "id": "uncovered_many",
                "trigger": "测试未覆盖内容较多",
                "description": "因[模块C/D]未测试，可能遗漏关键问题，建议评估是否需要补充测试。",
                "severity": "minor",
            },
        ],
        "项目风险预置模板列表（规则 9 自动匹配）",
    ),
}


def seed_system_configs() -> int:
    """写入预置系统配置。

    已存在的 config_key 不覆盖，保证用户自定义配置不被重置。
    返回新增配置数量。
    """
    added = 0
    with session_scope() as session:
        for key, (value, desc) in PRESET_CONFIGS.items():
            exists = session.query(SystemConfig).filter_by(config_key=key).first()
            if exists is not None:
                continue
            cfg = SystemConfig(
                config_key=key,
                config_value=json.dumps(value, ensure_ascii=False),
                description=desc,
            )
            session.add(cfg)
            added += 1
    return added


def get_config(key: str, default=None):
    """读取单个系统配置值（自动反序列化 JSON）。"""
    with session_scope() as session:
        cfg = session.query(SystemConfig).filter_by(config_key=key).first()
        if cfg is None:
            return default
        try:
            return json.loads(cfg.config_value)
        except (json.JSONDecodeError, TypeError):
            return cfg.config_value


def set_config(key: str, value, description: str | None = None) -> None:
    """写入或更新单个系统配置。"""
    with session_scope() as session:
        cfg = session.query(SystemConfig).filter_by(config_key=key).first()
        if cfg is None:
            session.add(
                SystemConfig(
                    config_key=key,
                    config_value=json.dumps(value, ensure_ascii=False),
                    description=description,
                )
            )
        else:
            cfg.config_value = json.dumps(value, ensure_ascii=False)
            if description is not None:
                cfg.description = description
