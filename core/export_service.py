"""导出服务。

对齐 must.md 第 9 章：导出格式 Word/PDF/HTML/Markdown/纯文本。
M1 实现 Word（.docx）导出（保留颜色/加粗）与富文本复制。
M2 补充 PDF/HTML/Markdown/TXT。
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

from docx import Document
from docx.enum.text import WD_COLOR
from docx.shared import RGBColor, Pt


class ExportService:
    """导出服务：将富文本 HTML 转换为各格式文件。"""

    def export_word(self, html: str, output_path: str) -> None:
        """导出为 Word（.docx），保留颜色与加粗。

        解析 HTML 中的 <span style="color:..."> 与 <b> 标记，转换为 docx 段落格式。
        """
        doc = Document()
        # 设置默认中文字体
        style = doc.styles["Normal"]
        style.font.name = "Microsoft YaHei"
        style.font.size = Pt(11)

        parser = _DocxHtmlParser(doc)
        parser.feed(html)
        parser.flush()
        doc.save(output_path)

    def export_html(self, html: str, output_path: str) -> None:
        """导出为 HTML 文件。"""
        full = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="UTF-8"><title>测试结果反馈报告</title></head>
<body>
{html}
</body>
</html>"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(full)

    def export_markdown(self, plain_text: str, output_path: str) -> None:
        """导出为 Markdown（基于纯文本，章节标题用 ## 标记）。"""
        lines = plain_text.splitlines()
        md_lines = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("【") and stripped.endswith("】"):
                md_lines.append(f"## {stripped}")
            elif stripped in ("Android端：", "iOS端：", "Web端：", "Android端", "iOS端", "Web端"):
                md_lines.append(f"### {stripped}")
            elif stripped in ("主要风险：", "次要风险："):
                md_lines.append(f"### {stripped}")
            else:
                md_lines.append(line)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))

    def export_text(self, plain_text: str, output_path: str) -> None:
        """导出为纯文本（移除颜色标记）。"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(plain_text)

    def html_to_plain_text(self, html: str) -> str:
        """HTML 转纯文本（移除所有标签）。"""
        text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", "", text)
        # HTML 实体反转义
        text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        return text.strip()


def _hex_to_rgbcolor(hex_color: str) -> RGBColor | None:
    """#RRGGBB -> RGBColor。"""
    h = hex_color.lstrip("#")
    if len(h) == 6:
        try:
            return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            return None
    return None


class _DocxHtmlParser(HTMLParser):
    """解析 HTML，将带颜色/加粗的文本写入 docx 段落。"""

    def __init__(self, doc: Document) -> None:
        super().__init__()
        self.doc = doc
        self.paragraph = doc.add_paragraph()
        self.current_color: RGBColor | None = None
        self.current_bold = False

    def flush(self) -> None:
        if self.paragraph.text == "" and len(self.doc.paragraphs) > 1:
            # 移除末尾空段落
            p = self.paragraph._element
            p.getparent().remove(p)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "br":
            self.paragraph = self.doc.add_paragraph()
        elif tag == "b":
            self.current_bold = True
        elif tag == "span":
            for attr, value in attrs:
                if attr == "style" and "color:" in value:
                    m = re.search(r"color:\s*(#[0-9A-Fa-f]{6})", value)
                    if m:
                        self.current_color = _hex_to_rgbcolor(m.group(1))
                if attr == "style" and "font-weight:bold" in value.replace(" ", ""):
                    self.current_bold = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "b":
            self.current_bold = False
        elif tag == "span":
            self.current_color = None
            self.current_bold = False

    def handle_data(self, data: str) -> None:
        if not data:
            return
        run = self.paragraph.add_run(data)
        if self.current_color is not None:
            run.font.color.rgb = self.current_color
        if self.current_bold:
            run.bold = True
