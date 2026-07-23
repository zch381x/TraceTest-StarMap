"""主窗口模块。

阶段 0（T-0-5）：仅实现空主窗口骨架，验证 PyQt5 可正常启动。
后续阶段 1（T-1-19）将补全菜单栏与左右分割布局（数据配置区 / 内容生成区）。
"""

from PyQt5.QtWidgets import (
    QMainWindow,
    QStatusBar,
)


class MainWindow(QMainWindow):
    """应用主窗口。

    当前为最小骨架：设置窗口标题、初始尺寸、状态栏。
    对齐技术方案 2.1 节用户界面层布局（后续在 data_panel / preview_panel 中填充）。
    """

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("测试结果反馈内容自动生成系统")
        self.resize(1200, 800)

        # 状态栏：阶段 0 占位，后续显示生成耗时等状态信息
        self.statusBar().showMessage("就绪 — 阶段 0 骨架")
