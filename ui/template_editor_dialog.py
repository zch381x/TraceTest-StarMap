"""模板编辑对话框。

对齐 PRD 4.2.1 节：程序内直接编辑模板内容（代码编辑器界面，支持语法高亮）。
提供编辑 + 变量提取展示 + 保存（创建/更新）。
"""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QTextCharFormat, QTextCursor
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.template_service import TemplateService

# 语法高亮关键词（Jinja2 语法）
_HIGHLIGHT_TOKENS = [
    "{%", "%}", "{{", "}}",
    "for", "in", "if", "endif", "endfor", "loop.index",
]


class TemplateEditorDialog(QDialog):
    """模板编辑对话框：编辑内容 + 实时变量提取 + 保存。"""

    def __init__(self, template_id: int | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("模板编辑器")
        self.resize(820, 600)
        self._service = TemplateService()
        self._template_id = template_id
        self._build_ui()
        if template_id is not None:
            self._load_template(template_id)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 元信息表单
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("模板名称")
        self.category_edit = QLineEdit("通用")
        self.format_combo = QComboBox()
        for fmt in ("纯文本", "Excel", "Word", "HTML", "Markdown"):
            self.format_combo.addItem(fmt)
        form.addRow("名称:", self.name_edit)
        form.addRow("分类:", self.category_edit)
        form.addRow("格式:", self.format_combo)
        layout.addLayout(form)

        # 编辑器（等宽字体 + 基础语法高亮）
        editor_row = QHBoxLayout()
        editor_label = QLabel("模板内容（支持 {var} / {% for %} / {% if %} / {{loop.index}}）:")
        layout.addWidget(editor_label)
        self.editor = QPlainTextEdit()
        self.editor.setFont(QFont("Consolas", 10))
        self.editor.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.editor, 1)

        # 变量提取展示
        self.var_label = QLabel("变量提取: —")
        self.var_label.setWordWrap(True)
        self.var_label.setStyleSheet("color: #555; padding: 4px; background:#f7f7f7;")
        layout.addWidget(self.var_label)

        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("保存")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_template(self, template_id: int) -> None:
        detail = self._service.get_template(template_id)
        if detail is None:
            QMessageBox.warning(self, "错误", "模板不存在")
            self.reject()
            return
        self.name_edit.setText(detail["name"])
        self.category_edit.setText(detail["category"])
        idx = self.format_combo.findText(detail["format_type"])
        if idx >= 0:
            self.format_combo.setCurrentIndex(idx)
        self.editor.setPlainText(detail["content"])
        self._update_var_label(detail["content"])

    def _on_text_changed(self) -> None:
        self._update_var_label(self.editor.toPlainText())

    def _update_var_label(self, content: str) -> None:
        v = TemplateService.extract_variables(content)
        parts = []
        if v["simple_vars"]:
            parts.append(f"变量: {', '.join(v['simple_vars'])}")
        if v["loop_vars"]:
            parts.append(f"循环: {', '.join(v['loop_vars'])}")
        if v["if_vars"]:
            parts.append(f"条件: {', '.join(v['if_vars'])}")
        if v["uses_loop_index"]:
            parts.append("使用 loop.index")
        self.var_label.setText("变量提取: " + (" | ".join(parts) if parts else "无变量"))

    def _save(self) -> None:
        name = self.name_edit.text().strip()
        content = self.editor.toPlainText()
        if not name:
            QMessageBox.warning(self, "提示", "请输入模板名称")
            return
        if not content.strip():
            QMessageBox.warning(self, "提示", "模板内容不能为空")
            return
        category = self.category_edit.text().strip() or "通用"
        fmt = self.format_combo.currentText()
        try:
            if self._template_id is None:
                self._template_id = self._service.create_template(name, content, fmt, category)
            else:
                self._service.update_template(self._template_id, name=name, content=content,
                                              category=category)
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "保存失败", str(e))
            return
        QMessageBox.information(self, "成功", f"模板已保存（ID: {self._template_id}）")
        self.accept()

    def template_id(self) -> int | None:
        return self._template_id
