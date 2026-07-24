"""数据配置面板（左侧）。

BUG 修复后的布局（2026-07-24）：
- BUG-001：移除模板选择，直接用预置标准版 V3.0 模板
- BUG-002：测试时间改为日期 + 上午/下午下拉（无需时分）
- BUG-003：测试环境改为 IM 测试环境、服务测试环境两个下拉
- BUG-004：测试计划改为文本框粘贴（无需上传文件）
- BUG-006：测试计划（计划模块）与执行数据（测试范围）分开
- BUG-007：需求变更为单行文本输入（无需上传文件）

通过信号 generate_requested 发送 GenerationInput 给主窗口。
"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox, QDateEdit, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from core.data_source_types import SOURCE_DEFECT, SOURCE_TYPE_LABELS
from core.generation_engine import GenerationInput
from core.template_service import TemplateService
from ui.import_dialog import ImportDialog
from utils.template_variables import (
    HALFDAY_OPTIONS,
    IM_ENVIRONMENT_OPTIONS,
    RESULT_OPTIONS,
    SERVICE_ENVIRONMENT_OPTIONS,
)


class DataPanel(QWidget):
    """左侧数据配置面板。"""

    # 生成请求信号：携带 GenerationInput
    generate_requested = pyqtSignal(object)
    # 数据源导入成功信号：携带 {source_type: data_source_id}
    data_source_imported = pyqtSignal(str, int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._template_service = TemplateService()
        self._data_source_ids: dict[str, int] = {}
        self._standard_template_id: int | None = None
        self._build_ui()
        self._ensure_standard_template()

    def _ensure_standard_template(self) -> None:
        """BUG-001：确保预置标准模板存在，生成时直接使用。"""
        from core.template_seed import seed_standard_template
        self._standard_template_id = seed_standard_template()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 测试结果（必选，对齐规则 1）
        result_box = QGroupBox("测试结果（必选，系统不自动判定）")
        rb_layout = QVBoxLayout(result_box)
        self.result_combo = QComboBox()
        self.result_combo.addItem("-- 请选择 --", None)
        for opt in RESULT_OPTIONS:
            self.result_combo.addItem(opt, opt)
        rb_layout.addWidget(self.result_combo)
        layout.addWidget(result_box)

        # 测试时间（BUG-002：日期 + 上午/下午）
        time_box = QGroupBox("测试时间（日期 + 上午/下午）")
        tl = QHBoxLayout(time_box)
        tl.addWidget(QLabel("起:"))
        self.start_date = QDateEdit()
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.start_date.setCalendarPopup(True)
        tl.addWidget(self.start_date)
        self.start_halfday = QComboBox()
        self.start_halfday.addItems(HALFDAY_OPTIONS)
        tl.addWidget(self.start_halfday)
        tl.addWidget(QLabel("止:"))
        self.end_date = QDateEdit()
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date.setCalendarPopup(True)
        tl.addWidget(self.end_date)
        self.end_halfday = QComboBox()
        self.end_halfday.addItems(HALFDAY_OPTIONS)
        tl.addWidget(self.end_halfday)
        layout.addWidget(time_box)

        # 测试环境（BUG-003/009：IM 测试环境、服务测试环境两个下拉，必填）
        env_box = QGroupBox("测试环境 *（必填，IM/服务至少选一个）")
        el = QVBoxLayout(env_box)
        # IM 测试环境
        im_row = QHBoxLayout()
        im_row.addWidget(QLabel("IM测试环境:"))
        self.im_env_combo = QComboBox()
        self.im_env_combo.addItem("（请选择）", "")
        for key, label in IM_ENVIRONMENT_OPTIONS:
            self.im_env_combo.addItem(f"{key}（{label}）", key)
        im_row.addWidget(self.im_env_combo, 1)
        el.addLayout(im_row)
        # 服务测试环境
        svc_row = QHBoxLayout()
        svc_row.addWidget(QLabel("服务测试环境:"))
        self.svc_env_combo = QComboBox()
        self.svc_env_combo.addItem("（请选择）", "")
        for key, label in SERVICE_ENVIRONMENT_OPTIONS:
            self.svc_env_combo.addItem(f"{key}（{label}）", key)
        svc_row.addWidget(self.svc_env_combo, 1)
        el.addLayout(svc_row)
        layout.addWidget(env_box)

        # 测试计划（BUG-004/006/012：文本框粘贴，可智能解析提取时间/环境/模块）
        plan_box = QGroupBox("测试计划（粘贴测试计划内容，可点「智能解析」提取时间/环境/模块）")
        pl = QVBoxLayout(plan_box)
        self.plan_edit = QPlainTextEdit()
        self.plan_edit.setPlaceholderText(
            "粘贴测试计划内容，例如：\n"
            "测试时间：2025-03-10 上午 - 2025-03-17 下午\n"
            "测试环境：test1、IM：test12\n"
            "用户登录功能\n支付迭代功能\n订单查询"
        )
        self.plan_edit.setMaximumHeight(100)
        pl.addWidget(self.plan_edit)
        parse_row = QHBoxLayout()
        self.parse_btn = QPushButton("智能解析（提取时间/环境/模块）")
        self.parse_btn.clicked.connect(self._parse_test_plan)
        parse_row.addWidget(self.parse_btn)
        parse_row.addStretch()
        self.parse_status = QLabel("")
        self.parse_status.setStyleSheet("color: #888;")
        parse_row.addWidget(self.parse_status)
        pl.addLayout(parse_row)
        layout.addWidget(plan_box)

        # 执行数据/测试范围（BUG-006：实际执行的功能模块，与测试计划分开）
        scope_box = QGroupBox("执行数据 / 测试范围（实际执行的功能模块，每行一个，直接粘贴）")
        sl = QVBoxLayout(scope_box)
        self.scope_edit = QPlainTextEdit()
        self.scope_edit.setPlaceholderText("粘贴实际执行的功能模块，每行一个（不夸大原则：仅实际执行的）")
        self.scope_edit.setMaximumHeight(100)
        sl.addWidget(self.scope_edit)
        layout.addWidget(scope_box)

        # 需求变更（BUG-007/010：多行文本，每行一条，支持多条）
        req_box = QGroupBox("需求变更（每行一条，可输入多条）")
        rl = QVBoxLayout(req_box)
        self.req_edit = QPlainTextEdit()
        self.req_edit.setPlaceholderText("每行一条需求变更，例如：\n新增会员积分需求，影响支付与订单模块\n修改登录逻辑，影响用户登录功能")
        self.req_edit.setMaximumHeight(80)
        rl.addWidget(self.req_edit)
        layout.addWidget(req_box)

        # 缺陷数据导入（保留文件导入，缺陷数据为结构化表格）
        ds_box = QGroupBox("缺陷数据导入（.xlsx/.xls/.csv/.json）")
        dl = QVBoxLayout(ds_box)
        self.import_btn = QPushButton("导入缺陷数据...")
        self.import_btn.clicked.connect(lambda: self._import_data(SOURCE_DEFECT))
        dl.addWidget(self.import_btn)
        self.ds_status = QLabel("未导入缺陷数据")
        self.ds_status.setStyleSheet("color: #888;")
        dl.addWidget(self.ds_status)
        layout.addWidget(ds_box)

        # 生成按钮
        self.generate_btn = QPushButton("生成")
        self.generate_btn.setStyleSheet("font-size: 16px; font-weight: bold; padding: 8px;")
        self.generate_btn.clicked.connect(self._on_generate)
        layout.addWidget(self.generate_btn)
        layout.addStretch()

    # ---------- 模板（BUG-001：移除选择，直接用标准模板） ----------

    def current_template_id(self) -> int | None:
        return self._standard_template_id

    # ---------- 环境（BUG-003：两个下拉） ----------

    def selected_environments(self) -> list[str]:
        result = []
        im = self.im_env_combo.currentData()
        svc = self.svc_env_combo.currentData()
        if im:
            result.append(im)
        if svc:
            result.append(svc)
        return result

    # ---------- 测试计划/范围（BUG-004/006：文本框解析） ----------

    def get_test_plan_modules(self) -> list[str]:
        """从测试计划文本框解析计划模块列表（每行一个）。"""
        text = self.plan_edit.toPlainText().strip()
        if not text:
            return []
        return [line.strip() for line in text.splitlines() if line.strip()]

    def _parse_test_plan(self) -> None:
        """BUG-012：智能解析测试计划文本，提取时间/环境/模块并填充到对应输入框。"""
        from utils.test_plan_parser import parse_test_plan_text
        text = self.plan_edit.toPlainText()
        if not text.strip():
            QMessageBox.warning(self, "提示", "请先粘贴测试计划内容")
            return
        parsed = parse_test_plan_text(text)

        filled = []
        # 填充时间
        if parsed["start_date"]:
            self._set_date(self.start_date, parsed["start_date"])
            self._set_halfday(self.start_halfday, parsed["start_date"])
            filled.append("起始时间")
        if parsed["end_date"]:
            self._set_date(self.end_date, parsed["end_date"])
            self._set_halfday(self.end_halfday, parsed["end_date"])
            filled.append("结束时间")
        # 填充环境
        if parsed["environments"]:
            self._set_environments(parsed["environments"])
            filled.append(f"环境({len(parsed['environments'])}个)")
        # 填充模块到执行范围（计划模块也作为执行范围默认值，用户可改）
        if parsed["modules"]:
            # 测试计划框保留原文本；模块填入执行范围供用户确认
            self.scope_edit.setPlainText("\n".join(parsed["modules"]))
            # 同时把模块作为计划模块（plan_edit 已是原文本，这里不覆盖）
            filled.append(f"模块({len(parsed['modules'])}个)")

        if filled:
            self.parse_status.setText("已提取: " + "、".join(filled))
            self.parse_status.setStyleSheet("color: #00AA00;")
        else:
            self.parse_status.setText("未识别到时间/环境/模块，请检查格式")
            self.parse_status.setStyleSheet("color: #DD0000;")

    def _set_date(self, date_edit, date_str: str) -> None:
        """从 'YYYY-MM-DD 上午' 设置 QDateEdit。"""
        from PyQt5.QtCore import QDate
        try:
            ymd = date_str.split(" ")[0]
            y, m, d = ymd.split("-")
            date_edit.setDate(QDate(int(y), int(m), int(d)))
        except (ValueError, IndexError):
            pass

    def _set_halfday(self, combo, date_str: str) -> None:
        """从 'YYYY-MM-DD 上午/下午' 设置时段下拉。"""
        if "下午" in date_str:
            combo.setCurrentText("下午")
        else:
            combo.setCurrentText("上午")

    def _set_environments(self, envs: list[str]) -> None:
        """根据解析到的环境自动选择对应下拉项。"""
        from utils.template_variables import IM_ENVIRONMENT_OPTIONS, SERVICE_ENVIRONMENT_OPTIONS
        im_keys = [k for k, _ in IM_ENVIRONMENT_OPTIONS]
        svc_keys = [k for k, _ in SERVICE_ENVIRONMENT_OPTIONS]
        for env in envs:
            if env in im_keys:
                idx = self.im_env_combo.findData(env)
                if idx >= 0:
                    self.im_env_combo.setCurrentIndex(idx)
            elif env in svc_keys:
                idx = self.svc_env_combo.findData(env)
                if idx >= 0:
                    self.svc_env_combo.setCurrentIndex(idx)

    def get_test_scope(self) -> list[dict]:
        """从执行数据文本框解析实际执行模块（每行一个）。"""
        text = self.scope_edit.toPlainText().strip()
        if not text:
            return []
        return [
            {"name": line.strip(), "is_block_verified": False}
            for line in text.splitlines()
            if line.strip()
        ]

    def get_requirement_changes(self) -> list[str]:
        """BUG-010：从需求变更文本框解析多条需求变更（每行一条）。"""
        text = self.req_edit.toPlainText().strip()
        if not text:
            return []
        return [line.strip() for line in text.splitlines() if line.strip()]

    # ---------- 缺陷数据导入 ----------

    def _import_data(self, source_type: str) -> None:
        dlg = ImportDialog(self)
        idx = dlg.type_combo.findData(source_type)
        if idx >= 0:
            dlg.type_combo.setCurrentIndex(idx)
        dlg.imported.connect(self._on_imported)
        dlg.exec_()

    def _on_imported(self, summary: dict) -> None:
        source_type = summary["source_type"]
        ds_id = summary["data_source_id"]
        self._data_source_ids[source_type] = ds_id
        self.data_source_imported.emit(source_type, ds_id)
        self._update_ds_status()

    def _update_ds_status(self) -> None:
        if SOURCE_DEFECT in self._data_source_ids:
            self.ds_status.setText("已导入缺陷数据")
            self.ds_status.setStyleSheet("color: #00AA00;")
        else:
            self.ds_status.setText("未导入缺陷数据")
            self.ds_status.setStyleSheet("color: #888;")

    # ---------- 生成 ----------

    def _on_generate(self) -> None:
        # BUG-001：模板直接用标准模板
        template_id = self.current_template_id()
        if template_id is None:
            QMessageBox.warning(self, "提示", "标准模板未初始化，请重启程序")
            return
        result = self.result_combo.currentData()
        if not result:
            QMessageBox.warning(self, "提示", "请手动选择测试结果（系统不自动判定）")
            return

        # BUG-009：测试环境必填（IM/服务至少选一个）
        environments = self.selected_environments()
        if not environments:
            QMessageBox.warning(self, "提示", "请选择测试环境（IM 测试环境或服务测试环境至少选一个）")
            return

        # BUG-002：时间格式 日期 + 上午/下午
        start = f"{self.start_date.date().toString('yyyy-MM-dd')} {self.start_halfday.currentText()}"
        end = f"{self.end_date.date().toString('yyyy-MM-dd')} {self.end_halfday.currentText()}"

        # BUG-006：测试计划与执行数据分开
        test_scope = self.get_test_scope()
        test_plan_modules = self.get_test_plan_modules()

        # BUG-010：需求变更多条（每行一条）
        requirement_changes = self.get_requirement_changes()

        manual = GenerationInput(
            template_id=template_id,
            result=result,
            start_date=start,
            end_date=end,
            environments=environments,
            test_scope=test_scope,
            test_plan_modules=test_plan_modules,
            requirement_change=requirement_changes,  # 改为列表
            data_source_ids=dict(self._data_source_ids),
        )
        self.generate_requested.emit(manual)
