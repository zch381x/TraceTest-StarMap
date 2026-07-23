"""主窗口模块。

对齐 PRD 6.1 节主界面布局：
- 菜单栏：文件 | 模板 | 数据源 | 配置 | 帮助
- 左侧面板（数据配置区）| 右侧面板（内容生成区）
- 信号/槽连接：DataPanel.generate_requested -> MainWindow._on_generate
"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QAction, QHBoxLayout, QMainWindow, QMessageBox, QSplitter, QStatusBar, QWidget,
)

from core.generation_engine import GenerationEngine
from core.generation_log_service import GenerationLogService
from ui.data_panel import DataPanel
from ui.preview_panel import PreviewPanel
from ui.template_editor_dialog import TemplateEditorDialog


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("测试结果反馈内容自动生成系统")
        self.resize(1280, 820)

        self._engine = GenerationEngine()
        self._log_service = GenerationLogService()

        self._build_menu()
        self._build_central()
        self.statusBar().showMessage("就绪")

    def _build_menu(self) -> None:
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件")
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 模板菜单
        tpl_menu = menubar.addMenu("模板")
        new_tpl = QAction("新建模板", self)
        new_tpl.triggered.connect(self._new_template)
        tpl_menu.addAction(new_tpl)
        edit_tpl = QAction("编辑模板", self)
        edit_tpl.triggered.connect(self._edit_template)
        tpl_menu.addAction(edit_tpl)
        refresh_tpl = QAction("刷新模板列表", self)
        refresh_tpl.triggered.connect(self._refresh_templates)
        tpl_menu.addAction(refresh_tpl)

        # 数据源菜单
        ds_menu = menubar.addMenu("数据源")
        import_action = QAction("导入数据...", self)
        import_action.triggered.connect(self._open_import)
        ds_menu.addAction(import_action)

        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        about = QAction("关于", self)
        about.triggered.connect(self._about)
        help_menu.addAction(about)

    def _build_central(self) -> None:
        splitter = QSplitter(Qt.Horizontal)

        self.data_panel = DataPanel()
        self.preview_panel = PreviewPanel()

        splitter.addWidget(self.data_panel)
        splitter.addWidget(self.preview_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        self.setCentralWidget(splitter)

        # 连接信号
        self.data_panel.generate_requested.connect(self._on_generate)
        self.preview_panel.save_case_requested.connect(self._on_save_case)

    # ---------- 生成 ----------

    def _on_generate(self, manual_input) -> None:  # noqa: ANN001
        """生成内容并显示到预览区。"""
        self.statusBar().showMessage("正在生成...")
        try:
            output = self._engine.generate(manual_input)
        except ValueError as e:
            QMessageBox.warning(self, "生成失败", str(e))
            self.statusBar().showMessage("生成失败")
            return
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "生成异常", f"{type(e).__name__}: {e}")
            self.statusBar().showMessage("生成异常")
            return

        self.preview_panel.show_result(
            html=output.html,
            plain_text=output.plain_text,
            template_id=manual_input.template_id,
            manual_input=manual_input.to_dict(),
            duration_ms=output.duration_ms,
        )
        # 写入生成记录
        try:
            self._log_service.log_generation(
                template_id=manual_input.template_id,
                filter_conditions=manual_input.data_source_ids,
                manual_inputs=manual_input.to_dict(),
                generation_duration_ms=output.duration_ms,
                output_preview=output.html,
            )
        except Exception:  # noqa: BLE001
            pass  # 日志写入失败不影响主流程
        self.statusBar().showMessage(f"生成完成，耗时 {output.duration_ms:.0f} ms")

    def _on_save_case(self, template_id: int, input_snapshot: dict, output_content: str) -> None:
        """保存为案例。"""
        try:
            case_id = self._log_service.save_case(template_id, input_snapshot, output_content)
            QMessageBox.information(self, "成功", f"已保存为案例（ID: {case_id}）")
            self.statusBar().showMessage(f"已保存案例 {case_id}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "保存失败", str(e))

    # ---------- 菜单动作 ----------

    def _new_template(self) -> None:
        dlg = TemplateEditorDialog(parent=self)
        if dlg.exec_():
            self._refresh_templates()

    def _edit_template(self) -> None:
        tid = self.data_panel.current_template_id()
        if tid is None:
            QMessageBox.warning(self, "提示", "请先在左侧选择一个模板")
            return
        dlg = TemplateEditorDialog(template_id=tid, parent=self)
        if dlg.exec_():
            self._refresh_templates()

    def _refresh_templates(self) -> None:
        self.data_panel.refresh_templates()
        self.statusBar().showMessage("模板列表已刷新")

    def _open_import(self) -> None:
        from ui.import_dialog import ImportDialog
        dlg = ImportDialog(self)
        dlg.imported.connect(self._on_data_source_imported)
        dlg.exec_()

    def _on_data_source_imported(self, summary: dict) -> None:
        source_type = summary["source_type"]
        ds_id = summary["data_source_id"]
        self.data_panel._data_source_ids[source_type] = ds_id
        self.data_panel._update_ds_status()
        if source_type == "test_plan":
            self.data_panel._apply_test_plan_defaults(ds_id)
        self.statusBar().showMessage(f"已导入: {summary['display_name']}")

    def _about(self) -> None:
        QMessageBox.about(
            self,
            "关于",
            "测试结果反馈内容自动生成系统\n"
            "M1 MVP 版本\n"
            "基于模板与历史案例自动生成测试结果反馈内容",
        )
