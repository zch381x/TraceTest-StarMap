"""数据导入对话框。

对齐 PRD 6.2 节：支持拖拽文件到窗口或点击"导入"按钮选择文件。
导入后预览数据内容（字段 + 前 N 行）。
"""

from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.data_source_types import SOURCE_TYPE_LABELS, ALL_SOURCE_TYPES
from core.import_service import ImportError as ImportServiceError
from core.import_service import ImportService


class ImportDialog(QDialog):
    """数据导入对话框：选择类型 → 选择/拖拽文件 → 预览 → 确认导入。"""

    # 导入成功信号，携带 ImportSummary.to_dict()
    imported = pyqtSignal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("导入数据")
        self.resize(720, 480)
        self._service = ImportService()
        self._selected_file: str | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 数据源类型选择
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("数据源类型:"))
        self.type_combo = QComboBox()
        for st in ALL_SOURCE_TYPES:
            self.type_combo.addItem(SOURCE_TYPE_LABELS[st], st)
        type_row.addWidget(self.type_combo, 1)
        layout.addLayout(type_row)

        # 文件选择 + 拖拽区
        file_row = QHBoxLayout()
        self.file_label = QLabel("未选择文件（可拖拽文件到此）")
        self.file_label.setMinimumHeight(40)
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setStyleSheet(
            "QLabel { border: 2px dashed #aaa; border-radius: 6px; color: #888; }"
        )
        self.file_label.setAcceptDrops(True)
        self.file_label.dragEnterEvent = self._drag_enter
        self.file_label.dropEvent = self._drop
        file_row.addWidget(self.file_label, 1)
        browse_btn = QPushButton("选择文件...")
        browse_btn.clicked.connect(self._browse)
        file_row.addWidget(browse_btn)
        layout.addLayout(file_row)

        # 预览表格
        self.preview_label = QLabel("预览（导入后显示）")
        layout.addWidget(self.preview_label)
        self.table = QTableWidget(0, 0)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        layout.addWidget(self.table, 1)

        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("导入")
        buttons.accepted.connect(self._do_import)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    # ---------- 拖拽 ----------

    def _drag_enter(self, event) -> None:  # noqa: ANN001
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def _drop(self, event) -> None:  # noqa: ANN001
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path:
                self._set_file(path)

    # ---------- 文件选择 ----------

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择数据文件",
            "",
            "数据文件 (*.xlsx *.xls *.csv *.json);;所有文件 (*.*)",
        )
        if path:
            self._set_file(path)

    def _set_file(self, path: str) -> None:
        self._selected_file = path
        self.file_label.setText(path)

    # ---------- 导入 ----------

    def _do_import(self) -> None:
        if not self._selected_file:
            QMessageBox.warning(self, "提示", "请先选择或拖拽一个数据文件")
            return
        source_type = self.type_combo.currentData()
        try:
            summary = self._service.import_file(self._selected_file, source_type)
        except ImportServiceError as e:
            QMessageBox.critical(self, "导入失败", str(e))
            return
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "导入异常", f"{type(e).__name__}: {e}")
            return

        # 预览
        self._render_preview(summary.data_source_id)
        msg = (
            f"导入成功：{summary.display_name}\n"
            f"共 {summary.record_count} 条记录"
        )
        if summary.warnings:
            msg += "\n警告:\n" + "\n".join(summary.warnings)
        self.preview_label.setText(msg)
        self.imported.emit(summary.to_dict())
        QMessageBox.information(self, "成功", msg)
        self.accept()

    def _render_preview(self, data_source_id: int) -> None:
        preview = self._service.preview_data_source(data_source_id)
        fields = preview["fields"]
        rows = preview["rows"]
        self.table.setColumnCount(len(fields))
        self.table.setHorizontalHeaderLabels(fields)
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, field in enumerate(fields):
                self.table.setItem(r, c, QTableWidgetItem(str(row.get(field, ""))))
