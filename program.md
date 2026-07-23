# 开发日志（PROGRAM LOG）

> 本文件记录「测试结果反馈内容自动生成系统」每日开发日志。
> 格式：每个任务/每日一条记录，包含「做了什么 / 遇到什么问题 / 明天要做什么」三段。
> 任务编号对齐 [task.md](task.md)，规范遵守 [must.md](must.md)。

---

## 2025-03-27 · 阶段 0 准备

### T-0-1 初始化 Git 仓库与 .gitignore ✅

**做了什么**
- 在项目根目录执行 `git init`，初始化 Git 仓库并设置主分支为 `main`。
- 完善 `.gitignore`：在原有 Python/IDE/配置文件忽略项基础上，补充项目特定忽略项：
  - 运行时本地数据：`data/database.db`、`data/*.db`、`data/logs/`、`data/downloaded_templates/`
  - PyInstaller 打包产物：`build/`、`dist/`、`*.spec`
  - 测试产物：`.pytest_cache/`、`.coverage`、`htmlcov/`、`.env`

**遇到什么问题**
- 原项目根目录已有 `.gitignore`，但仅覆盖通用 Python 项，缺少本项目 `data/` 运行时目录与 PyInstaller 打包产物的忽略规则，若不补全会导致数据库文件和打包产物被误提交。已补全。
- 发现环境中的 `pip` 指向 `E:\mqtttest\.venv`（另一个项目的虚拟环境），说明当前 shell 的 Python 环境并非本项目独占，后续 T-0-4 需为本项目创建独立虚拟环境以隔离依赖。

**明天要做什么**
- T-0-2：按技术方案第 5 章创建项目目录结构（`ui/core/models/interfaces/utils/tests/data`）及各层 `__init__.py`。

### T-0-2 创建项目目录结构 ✅

**做了什么**
- 按技术方案第 5 章创建分层目录：
  - `ui/`（含 `resources/icons`、`resources/styles`）
  - `core/`、`models/`、`interfaces/`、`utils/`、`tests/`
  - `data/`（含 `downloaded_templates/`、`logs/`，运行时数据目录）
- 为 6 个 Python 包创建 `__init__.py`，并写入模块说明 docstring，对齐技术方案分层职责（UI 层禁止直接访问数据库、业务层实现 9 条规则、模型层对应 5 张表、接口层定义三大扩展接口）。

**遇到什么问题**
- 无。目录结构与 must.md 第 3.3 节、技术方案第 5 章完全一致，`data/` 子目录已按 `.gitignore` 规则排除数据库与日志文件提交。

**明天要做什么**
- T-0-3：按 must.md 第 2 章技术栈规范编写 `requirements.txt`，补全核心 9 依赖 + 可选 2 依赖（当前文件仅有 `requests>=2.31.0`，需替换为项目实际依赖）。

### T-0-3 编写 requirements.txt ✅

**做了什么**
- 按 must.md 第 2 章技术栈规范重写 `requirements.txt`：
  - 核心 9 依赖：PyQt5、SQLAlchemy、python-docx、reportlab、markdown、openpyxl、jinja2、dateparser、pyinstaller（均带最低版本号）。
  - 可选 2 依赖：jieba、scikit-learn（注释掉，标注"不进入核心依赖链"）。
  - 替换原文件中无关的 `requests>=2.31.0`（本项目无网络请求需求，对齐 must.md"禁止向外部网络发送数据"）。

**遇到什么问题**
- 原有 `requirements.txt` 仅含 `requests>=2.31.0`，与本项目技术栈完全无关（疑似其他项目残留）。已按 must.md 规范替换为正确依赖清单，确保版本约束与技术方案第 6 章一致。

**明天要做什么**
- T-0-4：为本项目创建独立虚拟环境（隔离当前 shell 指向的 `E:\mqtttest\.venv`），安装并验证 9 个核心依赖可正常导入。

### T-0-4 搭建虚拟环境并验证依赖安装 ✅

**做了什么**
- 在项目根目录创建独立虚拟环境 `.venv`（Python 3.12.12），隔离当前 shell 默认指向的 `E:\mqtttest\.venv`。
- 升级 pip 至 26.1.2，安装 9 个核心依赖，实际安装版本：
  - PyQt5 5.15.11（含 Qt5 5.15.2、sip 12.18.0）
  - SQLAlchemy 2.0.51、python-docx 1.2.0、reportlab 5.0.0、markdown 3.10.2
  - openpyxl 3.1.5、jinja2 3.1.6、dateparser 1.4.1、pyinstaller 6.21.0
- 编写导入校验脚本，逐一验证 9 个依赖（含 PyQt5 的 QtWidgets/Gui 子模块）均可正常 import，全部通过。

**遇到什么问题**
- 安装耗时较长（约 3 分钟），reportlab/python-docx 依赖 Pillow、lxml 等较大二进制包，已自动解决。
- 无导入失败。所有版本均满足 must.md 第 2 章最低版本约束。

**明天要做什么**
- T-0-5：编写 `main.py` 程序入口与空主窗口（`ui/main_window.py`），验证 PyQt5 能正常弹出空白主窗口，完成阶段 0 验收。

### T-0-5 编写 main.py 入口与空主窗口 ✅

**做了什么**
- 实现 `ui/main_window.py`：`MainWindow(QMainWindow)` 骨架，设置窗口标题"测试结果反馈内容自动生成系统"、初始尺寸 1200×800、状态栏占位文案。预留菜单栏与左右分割布局接口（后续 T-1-19 补全）。
- 实现 `main.py` 程序入口：创建 `QApplication`、实例化并显示主窗口、启动事件循环。
- 编写自动化验证脚本：创建窗口 → show → 用 `QTimer.singleShot(1500ms, app.quit)` 自动退出事件循环，确认无异常。验证结果：窗口创建成功（1200×800）、事件循环正常退出（exit code=0），PyQt5 骨架可用。

**遇到什么问题**
- 控制台输出中文显示为乱码（如"测试结果反馈内容自动生成系统"显示为乱码）。原因：Windows 终端默认 GBK 编码，而 Python 字符串为 UTF-8。**此问题仅影响控制台打印，不影响真实 GUI 窗口中的中文显示**（Qt 内部使用 Unicode，窗口标题与状态栏在界面上会正常渲染）。后续若需在控制台调试中文，可设置 `PYTHONIOENCODING=utf-8` 或在脚本中 reconfigure stdout 编码，但不属于必须修复项。

**明天要做什么**
- 阶段 0 全部完成（5/5 任务 ✅），验收通过：`python main.py` 能弹出空白 PyQt5 主窗口，依赖全部就绪。
- 进入阶段 1（M1 MVP）：从 T-1-1 开始，实现 `models/base.py`（SQLAlchemy 引擎与 Session 管理），搭建数据层基础。

---

## 阶段 0 完成总结（2025-03-27）

| 任务 | 状态 | 交付物 |
|------|------|--------|
| T-0-1 初始化 Git 仓库与 .gitignore | ✅ | git 仓库 + 完善的 .gitignore |
| T-0-2 创建项目目录结构 | ✅ | 6 层目录 + 6 个 `__init__.py`（含 docstring） |
| T-0-3 编写 requirements.txt | ✅ | 核心 9 依赖 + 可选 2 依赖 |
| T-0-4 搭建虚拟环境并验证依赖 | ✅ | .venv（Python 3.12.12）+ 9 依赖导入通过 |
| T-0-5 编写 main.py 与空主窗口 | ✅ | main.py + ui/main_window.py，启动验证通过 |

**阶段 0 验收结论**：`python main.py` 可正常弹出空白 PyQt5 主窗口（1200×800），9 个核心依赖全部就绪且导入通过，项目骨架完成，具备进入阶段 1（M1 MVP）开发条件。

---

## 2025-03-27 · Git 管理与远程推送

### Git 仓库初始化与首次推送 ✅

**做了什么**
- 本地提交：`git add -A` 暂存 17 个文件（文档 + 阶段0骨架源码），创建首次提交 `fc425b2`，提交信息含文档体系与阶段0完成说明，附 `Co-Authored-By`。
- 远程仓库：用户在 GitHub 手动创建空仓库 `TraceTest-StarMap`（归属 zch381x），提供 SSH 地址 `git@github.com:zch381x/TraceTest-StarMap.git`。
- 配置远程 `origin` 并执行 `git push -u origin main`，推送成功，`main` 分支已跟踪 `origin/main`，本地与远程同步。

**遇到什么问题**
1. **SSH host key 未信任**：首次 SSH 推送报 `Host key verification failed`。已用 `ssh-keyscan github.com` 将 GitHub host key 写入 `~/.ssh/known_hosts`，并启动 ssh-agent 加载 key。
2. **SSH key 是 Gitee 专用**：`ssh-add` 输出显示本机 `id_ed25519` 注释为 "Gitee SSH Key"，未添加到 GitHub 账号，GitHub 返回 `Permission denied (publickey)`。
3. **改用 HTTPS 推送解决**：将 remote 改为 `https://github.com/zch381x/TraceTest-StarMap.git`，Windows 凭据管理器中已存有 GitHub 凭证，`GIT_TERMINAL_PROMPT=0 git push` 自动认证成功，无需额外输入 PAT。
- **结论**：当前项目 remote 使用 HTTPS。后续如需切换回 SSH，需把本机公钥（或新生成的 GitHub 专用 key）添加到 GitHub 账号 Settings → SSH and GPG keys。

**明天要做什么**
- 进入阶段 1（M1 MVP）：从 T-1-1 开始实现 `models/base.py`（SQLAlchemy 引擎与 Session 管理），搭建数据层基础。
- 后续每次完成任务后，除更新 program.md 日志外，按需提交并推送至远程，保持本地与 origin/main 同步。





