"""程序入口。

启动 PyQt5 应用并显示主窗口。
运行：python main.py
"""

import sys

from PyQt5.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    """应用入口函数。"""
    app = QApplication(sys.argv)
    app.setApplicationName("测试结果反馈内容自动生成系统")

    window = MainWindow()
    window.show()

    # exec_ 为 Qt 事件循环入口（Qt5 兼容写法）
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
