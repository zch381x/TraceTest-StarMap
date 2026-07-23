"""数据配置面板（左侧）。

对齐 PRD 6.1/6.2 节主界面布局：
- 选择模板（下拉列表）
- 测试结果：下拉选择（必选，对齐 must.md 规则 1：系统不自动判定）
- 测试时间：日期时间选择器（半天颗粒度）
- 测试环境：复选框列表（预设环境，对齐 must.md 第 8 章）
- 测试范围：可编辑列表
- 数据源导入按钮
- 手动补充输入区域

通过信号 generate_requested 发送 GenerationInput 给主窗口。
"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDateEdit, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QTimeEdit, QVBoxLayout, QWidget,
)

from core.data_source_types import SOURCE_DEFECT, SOURCE_TEST_PLAN, SOURCE_TYPE_LABELS
from core.generation_engine import GenerationInput
from core.import_service import ImportService
from core.template_service import TemplateService
from ui.import_dialog import ImportDialog
from utils.template_variables import ENVIRONMENT_OPTIONS, RESULT_OPTIONS


class DataPanel(QWidget):
    """左侧数据配置面板。"""

    # 生成请求信号：携带 GenerationInput
    generate_requested = pyqtSignal(object)
    # 数据源导入成功信号：携带 {source_type: data_source_id}
    data_source_imported = pyqtSignal(str, int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._template_service = TemplateService()
        self._import_service = ImportService()
        self._data_source_ids: dict[str, int] = {}
        self._build_ui()
        self.refresh_templates()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 模板选择
        layout.addWidget(QLabel("选择模板:"))
        self.template_combo = QComboBox()
        layout.addWidget(self.template_combo)

        # 测试结果（必选，对齐规则 1）
        result_box = QGroupBox("测试结果（必选，系统不自动判定）")
        rb_layout = QVBoxLayout(result_box)
        self.result_combo = QComboBox()
        self.result_combo.addItem("-- 请选择 --", None)
        for opt in RESULT_OPTIONS:
            self.result_combo.addItem(opt, opt)
        rb_layout.addWidget(self.result_combo)
        layout.addWidget(result_box)

        # 测试时间（半天颗粒度）
        time_box = QGroupBox("测试时间（半天颗粒度）")
        tl = QHBoxLayout(time_box)
        tl.addWidget(QLabel("起:"))
        self.start_date = QDateEdit()
        self.start_date.setDisplayFormat("yyyy-MM-dd")
        self.start_date.setCalendarPopup(True)
        tl.addWidget(self.start_date)
        self.start_time = QTimeEdit()
        self.start_time.setDisplayFormat("HH:mm")
        tl.addWidget(self.start_time)
        tl.addWidget(QLabel("止:"))
        self.end_date = QDateEdit()
        self.end_date.setDisplayFormat("yyyy-MM-dd")
        self.end_date.setCalendarPopup(True)
        tl.addWidget(self.end_date)
        self.end_time = QTimeEdit()
        self.end_time.setDisplayFormat("HH:mm")
        tl.addWidget(self.end_time)
        layout.addWidget(time_box)

        # 测试环境（复选框，预设环境）
        env_box = QGroupBox("测试环境（预设，可多选）")
        el = QVBoxLayout(env_box)
        env_row = QHBoxLayout()
        btn_all = QPushButton("全选")
        btn_none = QPushButton("取消全选")
        btn_all.clicked.connect(lambda: self._set_env_all(True))
        btn_none.clicked.connect(lambda: self._set_env_all(False))
        env_row.addWidget(btn_all)
        env_row.addWidget(btn_none)
        env_row.addStretch()
        el.addLayout(env_row)
        self.env_group = QButtonGroup(self)
        self.env_group.setExclusive(False)
        self.env_checks: list[QCheckBox] = []
        env_grid = QHBoxLayout()
        col = QVBoxLayout()
        for i, (key, label) in enumerate(ENVIRONMENT_OPTIONS):
            cb = QCheckBox(f"{key}（{label}）")
            self.env_group.addButton(cb)
            self.env_checks.append(cb)
            col.addWidget(cb)
        env_grid.addLayout(col)
        el.addLayout(env_grid)
        layout.addWidget(env_box)

        # 测试范围（可编辑列表）
        scope_box = QGroupBox("测试范围（可增删改）")
        sl = QVBoxLayout(scope_box)
        self.scope_list = QListWidget()
        self.scope_list.addItem(QListWidgetItem("（导入测试计划后自动填充，可编辑）"))
        sl.addWidget(self.scope_list)
        scope_row = QHBoxLayout()
        btn_add = QPushButton("添加")
        btn_del = QPushButton("删除选中")
        btn_add.clicked.connect(self._add_scope)
        btn_del.clicked.connect(self._del_scope)
        scope_row.addWidget(btn_add)
        scope_row.addWidget(btn_del)
        scope_row.addStretch()
        sl.addLayout(scope_row)
        self.scope_input = QLineEdit()
        self.scope_input.setPlaceholderText("输入功能模块名后点添加")
        sl.addWidget(self.scope_input)
        layout.addWidget(scope_box)

        # 数据源导入
        ds_box = QGroupBox("数据源导入")
        dl = QVBoxLayout(ds_box)
        for st, label in [(SOURCE_TEST_PLAN, "导入测试计划"), (SOURCE_DEFECT, "导入缺陷数据")]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, s=st: self._import_data(s))
            dl.addWidget(btn)
        self.ds_status = QLabel("未导入数据源")
        self.ds_status.setStyleSheet("color: #888;")
        dl.addWidget(self.ds_status)
        layout.addWidget(ds_box)

        # 生成按钮
        self.generate_btn = QPushButton("生成")
        self.generate_btn.setStyleSheet("font-size: 16px; font-weight: bold; padding: 8px;")
        self.generate_btn.clicked.connect(self._on_generate)
        layout.addWidget(self.generate_btn)
        layout.addStretch()

    # ---------- 模板 ----------

    def refresh_templates(self) -> None:
        self.template_combo.clear()
        for t in self._template_service.list_templates():
            self.template_combo.addItem(f"{t.name} (v{t.version})", t.id)

    def current_template_id(self) -> int | None:
        return self.template_combo.currentData()

    # ---------- 环境 ----------

    def _set_env_all(self, checked: bool) -> None:
        for cb in self.env_checks:
            cb.setChecked(checked)

    def selected_environments(self) -> list[str]:
        result = []
        for i, cb in enumerate(self.env_checks):
            if cb.isChecked():
                result.append(ENVIRONMENT_OPTIONS[i][0])
        return result

    # ---------- 测试范围 ----------

    def _add_scope(self) -> None:
        text = self.scope_input.text().strip()
        if text:
            self.scope_list.addItem(QListWidgetItem(text))
            self.scope_input.clear()

    def _del_scope(self) -> None:
        for item in self.scope_list.selectedItems():
            self.scope_list.takeItem(self.scope_list.row(item))

    def get_test_scope(self) -> list[dict]:
        """获取测试范围（每项含 name, is_block_verified）。"""
        scope = []
        for i in range(self.scope_list.count()):
            text = self.scope_list.item(i).text()
            if text.startswith("（导入") or not text.strip():
                continue
            scope.append({"name": text.strip(), "is_block_verified": False})
        return scope

    def set_test_scope(self, modules: list[str]) -> None:
        """从测试计划填充测试范围。"""
        self.scope_list.clear()
        for m in modules:
            self.scope_list.addItem(QListWidgetItem(m))

    # ---------- 数据源导入 ----------

    def _import_data(self, source_type: str) -> None:
        dlg = ImportDialog(self)
        # 预选当前类型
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
        # 若是测试计划，自动填充时间/环境/范围默认值
        if source_type == SOURCE_TEST_PLAN:
            self._apply_test_plan_defaults(ds_id)

    def _update_ds_status(self) -> None:
        if not self._data_source_ids:
            self.ds_status.setText("未导入数据源")
            return
        parts = [SOURCE_TYPE_LABELS.get(k, k) for k in self._data_source_ids]
        self.ds_status.setText("已导入: " + "、".join(parts))
        self.ds_status.setStyleSheet("color: #00AA00;")

    def _apply_test_plan_defaults(self, ds_id: int) -> None:
        """从测试计划提取默认时间/环境/范围。"""
        try:
            records = ImportService.get_cached_records(ds_id)
            if not records:
                return
            plan = records[0]
            # 时间
            from utils.date_parser import parse_date
            sd = parse_date(plan.get("start_date"))
            ed = parse_date(plan.get("end_date"))
            if sd:
                self.start_date.setDate(__import__("datetime").datetime.strptime(sd[:10].replace("年","-").replace("月","-").replace("日",""), "%Y-%m-%d"))
            if ed:
                self.end_date.setDate(__import__("datetime").datetime.strptime(ed[:10].replace("年","-").replace("月","-").replace("日",""), "%Y-%m-%d"))
            # 环境
            env_raw = plan.get("environments")
            if env_raw:
                envs = [e.strip() for e in str(env_raw).replace(";", ",").split(",") if e.strip()]
                for i, (key, _) in enumerate(ENVIRONMENT_OPTIONS):
                    if key in envs:
                        self.env_checks[i].setChecked(True)
            # 范围
            mod_raw = plan.get("modules")
            if mod_raw:
                mods = [m.strip() for m in str(mod_raw).replace(";", ",").split(",") if m.strip()]
                self.set_test_scope(mods)
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, "提示", f"应用测试计划默认值失败: {e}")

    # ---------- 生成 ----------

    def _on_generate(self) -> None:
        template_id = self.current_template_id()
        if template_id is None:
            QMessageBox.warning(self, "提示", "请先选择模板")
            return
        result = self.result_combo.currentData()
        if not result:
            QMessageBox.warning(self, "提示", "请手动选择测试结果（系统不自动判定）")
            return

        start = f"{self.start_date.date().toString('yyyy-MM-dd')} {self.start_time.time().toString('HH:mm')}"
        end = f"{self.end_date.date().toString('yyyy-MM-dd')} {self.end_time.time().toString('HH:mm')}"

        manual = GenerationInput(
            template_id=template_id,
            result=result,
            start_date=start,
            end_date=end,
            environments=self.selected_environments(),
            test_scope=self.get_test_scope(),
            data_source_ids=dict(self._data_source_ids),
        )
        self.generate_requested.emit(manual)
