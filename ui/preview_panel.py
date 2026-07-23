"""内容预览与编辑面板（右侧）。

对齐 PRD 6.1/6.2 节：
- 富文本显示生成结果（支持颜色标记）
- 编辑模式：可直接修改文字、调整颜色
- 操作按钮：生成 / 编辑 / 导出 / 保存为案例
"""

from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QTextEdit,
    QVBoxLayout, QWidget,
)

from core.export_service import ExportService


class PreviewPanel(QWidget):
    """右侧内容预览与编辑面板。"""

    # 保存为案例信号：携带 (template_id, input_snapshot, output_content)
    save_case_requested = pyqtSignal(int, dict, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._export_service = ExportService()
        self._current_template_id: int | None = None
        self._current_input: dict = {}
        self._current_html: str = ""
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 标题
        header = QHBoxLayout()
        header.addWidget(QLabel("生成内容预览（富文本，支持颜色标记）"))
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #888;")
        header.addStretch()
        header.addWidget(self.status_label)
        layout.addLayout(header)

        # 富文本编辑器
        self.editor = QTextEdit()
        self.editor.setPlaceholderText("点击左侧「生成」按钮后，结果将显示在此处，可直接编辑。")
        layout.addWidget(self.editor, 1)

        # 操作按钮
        btn_row = QHBoxLayout()
        self.btn_copy_rich = QPushButton("复制（富文本）")
        self.btn_copy_plain = QPushButton("复制（纯文本）")
        self.btn_export = QPushButton("导出 Word")
        self.btn_save_case = QPushButton("保存为案例")
        self.btn_copy_rich.clicked.connect(self._copy_rich)
        self.btn_copy_plain.clicked.connect(self._copy_plain)
        self.btn_export.clicked.connect(self._export_word)
        self.btn_save_case.clicked.connect(self._save_case)
        for b in (self.btn_copy_rich, self.btn_copy_plain, self.btn_export, self.btn_save_case):
            btn_row.addWidget(b)
        btn_row.addStretch()
        layout.addLayout(btn_row)

    def show_result(self, html: str, plain_text: str, template_id: int,
                    manual_input: dict, duration_ms: float) -> None:
        """显示生成结果。"""
        self._current_template_id = template_id
        self._current_input = manual_input
        self._current_html = html
        self.editor.setHtml(html)
        self.status_label.setText(f"生成耗时 {duration_ms:.0f} ms")

    # ---------- 复制 ----------

    def _copy_rich(self) -> None:
        if not self._current_html:
            QMessageBox.warning(self, "提示", "请先生成内容")
            return
        from PyQt5.QtGui import QGuiApplication
        clipboard = QGuiApplication.clipboard()
        # 复制富文本（保留颜色）
        from PyQt5.QtCore import QMimeData
        mime = QMimeData()
        mime.setHtml(self._current_html)
        # 同时设置纯文本，兼容不支持 HTML 的目标
        import re
        plain = re.sub(r"<[^>]+>", "", self._current_html)
        mime.setText(plain)
        clipboard.setMimeData(mime)
        self.status_label.setText("已复制富文本到剪贴板")

    def _copy_plain(self) -> None:
        text = self.editor.toPlainText()
        if not text.strip():
            QMessageBox.warning(self, "提示", "请先生成内容")
            return
        from PyQt5.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(text)
        self.status_label.setText("已复制纯文本到剪贴板")

    # ---------- 导出 ----------

    def _export_word(self) -> None:
        if not self._current_html:
            QMessageBox.warning(self, "提示", "请先生成内容")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出 Word", "测试结果反馈报告.docx", "Word 文档 (*.docx)"
        )
        if not path:
            return
        try:
            self._export_service.export_word(self._current_html, path)
            QMessageBox.information(self, "成功", f"已导出: {path}")
            self.status_label.setText(f"已导出 Word: {path}")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "导出失败", str(e))

    # ---------- 保存为案例 ----------

    def _save_case(self) -> None:
        if self._current_template_id is None or not self._current_html:
            QMessageBox.warning(self, "提示", "请先生成内容")
            return
        # 获取当前编辑后的内容
        current_html = self.editor.toHtml()
        self.save_case_requested.emit(
            self._current_template_id, self._current_input, current_html
        )
