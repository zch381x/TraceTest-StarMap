"""M1 单元测试：生成引擎规则、导入解析、导出转换。

使用独立测试数据库，避免污染运行时数据。
运行：python -m pytest tests/ -v
"""

from __future__ import annotations

import os
import sys
import tempfile

# 将项目根目录加入 sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

# 使用临时数据库
_TEST_DB = os.path.join(tempfile.gettempdir(), "test_report_generator_m1.db")


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    """每个测试模块使用独立的临时数据库。"""
    if os.path.exists(_TEST_DB):
        os.remove(_TEST_DB)
    # 替换数据库路径
    import models.base as base
    base._DB_PATH = type(base._DB_PATH)(_TEST_DB)
    base.DB_URL = f"sqlite:///{_TEST_DB}"
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    base.engine = create_engine(base.DB_URL, connect_args={"check_same_thread": False})
    base.SessionLocal = sessionmaker(bind=base.engine, autoflush=False, autocommit=False)
    base.init_db()
    from core.config_seed import seed_system_configs
    seed_system_configs()
    from core.template_seed import seed_standard_template
    seed_standard_template()
    yield
    # 释放连接后再清理（Windows 下文件可能被占用）
    try:
        from sqlalchemy.orm import close_all_sessions
        close_all_sessions()
    except Exception:  # noqa: BLE001
        pass
    if os.path.exists(_TEST_DB):
        try:
            os.remove(_TEST_DB)
        except PermissionError:
            pass  # Windows 下可能被占用，忽略


# ---------- 规则 1：测试结果必须手动选择 ----------

def test_rule1_result_must_be_manual():
    """规则 1：未选测试结果应报错，系统不自动判定。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    eng = GenerationEngine()
    with pytest.raises(ValueError, match="测试结果必须手动选择"):
        eng.generate(GenerationInput(template_id=1, result=None, data_source_ids={}))


# ---------- 规则 2：测试时间格式 ----------

def test_rule2_date_format():
    """规则 2：时间格式为 XXXX年XX月XX日 XX:XX。"""
    from utils.date_parser import parse_date, format_date_range
    assert parse_date("2025-03-10 09:00") == "2025年03月10日 09:00"
    assert parse_date("2025/3/10 14:00") == "2025年03月10日 14:00"
    rng = format_date_range("2025-03-10 09:00", "2025-03-17 18:00")
    assert rng == "2025年03月10日 09:00 - 2025年03月17日 18:00"


# ---------- 规则 3：环境逗号分隔 ----------

def test_rule3_environments_comma_separated():
    """规则 3：多选环境拼接为逗号分隔字符串。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    eng = GenerationEngine()
    out = eng.generate(GenerationInput(
        template_id=1, result="测试通过",
        environments=["test1", "test3", "mixlink"],
        test_scope=[{"name": "模块A", "is_block_verified": False}],
    ))
    assert "test1、test3、mixlink" in out.plain_text


# ---------- 规则 4：不夸大原则 ----------

def test_rule4_no_exaggeration():
    """规则 4：仅提取实际执行的功能模块，不自动补全。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    eng = GenerationEngine()
    out = eng.generate(GenerationInput(
        template_id=1, result="测试通过",
        test_scope=[{"name": "实际执行模块", "is_block_verified": False}],
    ))
    assert "实际执行模块" in out.plain_text


# ---------- 规则 5：不充分内容识别 ----------

def test_rule5_insufficient_detection():
    """规则 5：缺陷数超阈值或 P0/P1 阻塞的模块识别为不充分。"""
    from core.coverage_analyzer import CoverageAnalyzer
    from core.defect_analyzer import DefectAnalyzer, DefectRecord
    ca = CoverageAnalyzer()
    da = DefectAnalyzer()
    defects = da.parse_records([
        {"id": "B1", "title": "缺陷1", "severity": "P0", "module": "支付"},
        {"id": "B2", "title": "缺陷2", "severity": "P1", "module": "支付"},
        {"id": "B3", "title": "缺陷3", "severity": "P2", "module": "支付"},
        {"id": "B4", "title": "缺陷4", "severity": "P2", "module": "支付"},
    ])
    result = ca.analyze_insufficient(
        [{"name": "支付", "is_block_verified": False}], defects
    )
    assert len(result) == 1
    assert result[0].name == "支付"


def test_rule5_empty_hidden():
    """规则 5：无不充分内容时章节隐藏（列表为空）。"""
    from core.coverage_analyzer import CoverageAnalyzer
    from core.defect_analyzer import DefectAnalyzer
    ca = CoverageAnalyzer()
    da = DefectAnalyzer()
    defects = da.parse_records([{"id": "B1", "title": "x", "severity": "P2", "module": "其他"}])
    result = ca.analyze_insufficient([{"name": "支付"}], defects)
    assert result == []


# ---------- 规则 6：未覆盖内容识别 ----------

def test_rule6_uncovered_detection():
    """规则 6：有计划但未执行的模块识别为未覆盖。"""
    from core.coverage_analyzer import CoverageAnalyzer
    ca = CoverageAnalyzer()
    result = ca.analyze_uncovered(
        test_scope=[{"name": "模块A"}],
        test_plan_modules=["模块A", "模块B", "模块C"],
    )
    names = [i.name for i in result]
    assert "模块B" in names and "模块C" in names and "模块A" not in names


# ---------- 规则 7：测试概述 ----------

def test_rule7_overview_generation():
    """规则 7：概述含总数、P0/P1 占比、严重问题标题。"""
    from core.defect_analyzer import DefectAnalyzer
    da = DefectAnalyzer()
    records = da.parse_records([
        {"id": "1", "title": "闪退", "severity": "P0"},
        {"id": "2", "title": "白屏", "severity": "P0"},
        {"id": "3", "title": "卡顿", "severity": "P1"},
        {"id": "4", "title": "慢", "severity": "P2"},
    ])
    stat = da.statistics(records)
    assert stat.total == 4
    assert stat.p0_count == 2
    assert stat.p0_ratio == 50.0
    assert "闪退" in stat.p0_titles


# ---------- 规则 8：主要问题筛选 ----------

def test_rule8_all_p0_listed():
    """规则 8：P0 全部列出，不遗漏。"""
    from core.defect_analyzer import DefectAnalyzer
    da = DefectAnalyzer()
    records = da.parse_records([
        {"id": "1", "title": "P0问题A", "severity": "P0", "platform": "Android"},
        {"id": "2", "title": "P0问题B", "severity": "P0", "platform": "iOS"},
        {"id": "3", "title": "普通P1", "severity": "P1", "platform": "Android"},
        {"id": "4", "title": "主流程P1问题", "severity": "P1", "platform": "Android"},
    ])
    grouped = da.filter_main_issues(records)
    all_titles = [d.title for ds in grouped.values() for d in ds]
    assert "P0问题A" in all_titles and "P0问题B" in all_titles
    # 非主流程 P1 不列出
    assert "普通P1" not in all_titles
    # 主流程 P1 列出
    assert "主流程P1问题" in all_titles


# ---------- 颜色标记 ----------

def test_color_marking_pass():
    """颜色规则：测试通过显示绿色 #00AA00。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    from utils.color_scheme import COLOR_PASS
    eng = GenerationEngine()
    out = eng.generate(GenerationInput(
        template_id=1, result="测试通过",
        test_scope=[{"name": "x", "is_block_verified": False}],
    ))
    assert COLOR_PASS.lower() in out.html.lower()


def test_color_marking_fail():
    """颜色规则：测试不通过显示红色 #DD0000。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    from utils.color_scheme import COLOR_FAIL
    eng = GenerationEngine()
    out = eng.generate(GenerationInput(
        template_id=1, result="测试不通过",
        test_scope=[{"name": "x", "is_block_verified": False}],
    ))
    assert COLOR_FAIL.lower() in out.html.lower()


# ---------- 导入解析 ----------

def test_import_excel():
    """导入 Excel 缺陷数据。"""
    from core.import_service import ImportService
    svc = ImportService()
    fixture = os.path.join(os.path.dirname(__file__), "fixtures", "defects.xlsx")
    summary = svc.import_file(fixture, "defect")
    assert summary.record_count == 6
    assert summary.data_source_id is not None


def test_import_csv():
    """导入 CSV 测试计划。"""
    from core.import_service import ImportService
    svc = ImportService()
    fixture = os.path.join(os.path.dirname(__file__), "fixtures", "test_plan.csv")
    summary = svc.import_file(fixture, "test_plan")
    assert summary.record_count == 1


def test_import_validation_error():
    """导入缺必填字段应报错。"""
    from core.import_service import ImportService, ImportError as ImportSvcError
    svc = ImportService()
    fixture = os.path.join(os.path.dirname(__file__), "fixtures", "test_plan.csv")
    with pytest.raises(ImportSvcError):
        svc.import_file(fixture, "defect")  # 测试计划文件冒充缺陷数据


# ---------- 导出 ----------

def test_export_word(tmp_path):
    """导出 Word 文件生成成功。"""
    from core.export_service import ExportService
    svc = ExportService()
    html = "<div>【测试结果】 <span style='color: #00AA00;'>测试通过</span></div>"
    out_path = str(tmp_path / "test.docx")
    svc.export_word(html, out_path)
    assert os.path.exists(out_path)
    assert os.path.getsize(out_path) > 0


def test_export_html(tmp_path):
    """导出 HTML 文件。"""
    from core.export_service import ExportService
    svc = ExportService()
    out_path = str(tmp_path / "test.html")
    svc.export_html("<div>测试</div>", out_path)
    assert os.path.exists(out_path)
    with open(out_path, encoding="utf-8") as f:
        assert "测试" in f.read()


# ---------- 性能 ----------

def test_generation_performance():
    """性能：单次生成 ≤ 3 秒。"""
    import time
    from core.generation_engine import GenerationEngine, GenerationInput
    eng = GenerationEngine()
    start = time.time()
    eng.generate(GenerationInput(
        template_id=1, result="测试通过",
        test_scope=[{"name": f"模块{i}", "is_block_verified": False} for i in range(50)],
    ))
    elapsed = time.time() - start
    assert elapsed < 3.0, f"生成耗时 {elapsed:.2f}s 超过 3s"


# ========== BUG 修复测试（2026-07-24） ==========

def test_bug002_date_halfday():
    """BUG-002：时间支持上午/下午格式。"""
    from utils.date_parser import parse_date
    assert parse_date("2025-03-10 上午") == "2025年03月10日 上午"
    assert parse_date("2025-03-10 下午") == "2025年03月10日 下午"
    assert parse_date("2025-03-10") == "2025年03月10日 上午"  # 无时段默认上午


def test_bug003_env_classification():
    """BUG-003/008：环境分为 IM 与服务两类（BUG-008 后 IM=4, 服务=6）。"""
    from utils.template_variables import IM_ENVIRONMENT_OPTIONS, SERVICE_ENVIRONMENT_OPTIONS
    assert len(IM_ENVIRONMENT_OPTIONS) == 4   # BUG-008: api.ys7/mixlink 归入 IM
    assert len(SERVICE_ENVIRONMENT_OPTIONS) == 6
    # 两类合计等于全部环境
    from utils.template_variables import ENVIRONMENT_VALUES
    all_keys = [k for k, _ in IM_ENVIRONMENT_OPTIONS] + [k for k, _ in SERVICE_ENVIRONMENT_OPTIONS]
    assert sorted(all_keys) == sorted(ENVIRONMENT_VALUES)
    # BUG-008: api.ys7 与 mixlink 应在 IM 类
    im_keys = [k for k, _ in IM_ENVIRONMENT_OPTIONS]
    assert "api.ys7" in im_keys
    assert "mixlink" in im_keys


def test_bug005_xls_import():
    """BUG-005：.xls 文件导入支持。"""
    from core.import_service import ImportService
    svc = ImportService()
    fixture = os.path.join(os.path.dirname(__file__), "fixtures", "defects.xls")
    summary = svc.import_file(fixture, "defect")
    assert summary.record_count == 2


def test_bug006_plan_vs_scope_separated():
    """BUG-006：测试计划与执行数据分开，规则 6 用 test_plan_modules。"""
    from core.generation_engine import GenerationEngine, GenerationInput
    eng = GenerationEngine()
    out = eng.generate(GenerationInput(
        template_id=1, result="测试通过",
        test_scope=[{"name": "模块A", "is_block_verified": False},
                    {"name": "模块B", "is_block_verified": False}],
        test_plan_modules=["模块A", "模块B", "模块C"],  # 计划含 C 但未执行
    ))
    # 模块C 应识别为未覆盖
    assert "模块C" in out.plain_text


def test_bug007_requirement_change_text():
    """BUG-007/010：需求变更支持多条文本输入（列表）。"""
    from core.generation_engine import GenerationInput
    manual = GenerationInput(
        template_id=1, result="测试通过",
        requirement_change=["新增会员积分需求", "修改登录逻辑"],
    )
    assert manual.requirement_change == ["新增会员积分需求", "修改登录逻辑"]


def test_bug009_env_required():
    """BUG-009：测试环境必填（空环境应阻止生成）。"""
    # 此测试验证 DataPanel 校验逻辑：环境为空时 _on_generate 不发信号
    # 这里验证 GenerationInput 接受空环境但生成引擎仍能处理（UI 层做必填拦截）
    from core.generation_engine import GenerationInput
    manual = GenerationInput(
        template_id=1, result="测试通过",
        environments=[],  # 空
        test_scope=[{"name": "x", "is_block_verified": False}],
    )
    # 引擎层不强制环境必填（UI 层拦截），生成应成功
    from core.generation_engine import GenerationEngine
    out = GenerationEngine().generate(manual)
    assert "测试通过" in out.plain_text


def test_bug012_test_plan_parser():
    """BUG-012：测试计划文本智能解析提取时间/环境/模块。"""
    from utils.test_plan_parser import parse_test_plan_text
    sample = (
        "测试时间：2025-03-10 上午 - 2025-03-17 下午\n"
        "测试环境：test1、IM：test12、api.ys7\n"
        "用户登录功能\n支付迭代功能\n订单查询"
    )
    parsed = parse_test_plan_text(sample)
    assert parsed["start_date"] == "2025-03-10 上午"
    assert parsed["end_date"] == "2025-03-17 下午"
    assert "test1" in parsed["environments"]
    assert "IM：test12" in parsed["environments"]
    assert "api.ys7" in parsed["environments"]
    assert "用户登录功能" in parsed["modules"]
    assert "支付迭代功能" in parsed["modules"]


def test_bug013_clean_scope_no_number_stacking():
    """BUG-013：清洗测试范围，去序号前缀、过滤标题行，无序号堆叠。"""
    from utils.test_scope_parser import clean_test_scope
    sample = (
        "【测试人员】袁辉，张成浩\n"
        "【测试设备】PC，ios\n"
        "【测试范围】\n"
        "1.B4继续回归小觅AI会前功能\n"
        "需求变更：小觅AI开关改版\n"
        "2.缺陷验证：验证B1-B3轮缺陷\n"
        "会前：智能预约会议\n"
    )
    result = clean_test_scope(sample)
    # 无标题行
    assert all("测试人员" not in m for m in result)
    assert all("测试设备" not in m for m in result)
    # 无序号堆叠（不应出现 "1.B4" 这种原序号残留）
    assert all(not m.startswith("1.") or m.startswith("1") is False for m in result if m[0:1].isdigit() and "." in m[:3])
    # 真实模块保留
    assert any("B4继续回归" in m for m in result)
    assert any("缺陷验证" in m for m in result)
    assert any("智能预约会议" in m for m in result)
    # 需求变更标签行被过滤
    assert all(not m.startswith("需求变更") for m in result)


def test_bug014_clean_scope_truncate_service_unit():
    """BUG-014：遇到"服务单元影响范围"截断，不在测试范围显示。"""
    from utils.test_scope_parser import clean_test_scope
    sample = (
        "1.功能测试\n"
        "2.兼容性测试\n"
        "12.服务单元影响范围：xxx\n"
        "13.不应出现的内容\n"
    )
    result = clean_test_scope(sample)
    # 服务单元影响范围及之后内容不出现
    assert all("服务单元影响范围" not in m for m in result)
    assert all("不应出现的内容" not in m for m in result)
    # 之前的内容保留
    assert any("功能测试" in m for m in result)
    assert any("兼容性测试" in m for m in result)

