"""程序入口。

启动 PyQt5 应用并显示主窗口。
启动时初始化数据库与预置数据（模板、系统配置）。
运行：python main.py
"""

import sys

from PyQt5.QtWidgets import QApplication


def bootstrap() -> None:
    """启动时初始化数据库与预置数据。"""
    from models.base import init_db
    init_db()
    from core.config_seed import seed_system_configs
    seed_system_configs()
    from core.template_seed import seed_standard_template
    seed_standard_template()


def main() -> int:
    """应用入口函数。"""
    bootstrap()

    app = QApplication(sys.argv)
    app.setApplicationName("测试结果反馈内容自动生成系统")

    from ui.main_window import MainWindow
    window = MainWindow()
    window.show()

    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
