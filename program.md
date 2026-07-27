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

---

## 2025-03-27 · 阶段 1 M1 MVP（核心生成闭环）

### T-1-1 ~ T-1-3：数据层与预置数据 ✅

**做了什么**
- T-1-1：实现 `models/base.py`（SQLAlchemy 引擎、Session 工厂、`session_scope` 上下文管理器、`init_db` 建表入口）与 `models/base_model.py`（DeclarativeBase）。数据库存于 `data/database.db`，`check_same_thread=False` 适配 PyQt 信号槽跨线程。
- T-1-2：实现 5 张表 ORM 模型（template/case/generation_log/data_source/system_config），字段、类型、约束、索引严格对齐技术方案第 3 章。建表验证：5 表齐全，索引齐全（templates 2 个、cases 1 个、generation_logs 2 个、data_source 1 个、system_config 1 个）。
- T-1-3：实现 `core/config_seed.py` 预置 7 项系统配置（缺陷阈值、概述阈值、占比阈值、Block 原因、环境列表、颜色方案、风险模板），幂等写入。配套实现 `utils/color_scheme.py`（颜色 Hex 固定值）与 `utils/template_variables.py`（10 个预设变量 + 10 个固定环境）。

**遇到什么问题**
- SQLAlchemy 2.0 中 `Real` 类型应写为 `REAL`（`from sqlalchemy import REAL`），首版用 `Real` 导入失败，已修正。
- `default=datetime.now` 在导入时即被求值，改为 `default=_now` 工厂函数避免此问题。

**明天要做什么**
- T-1-4 ~ T-1-7：实现 ImportService 数据导入（Excel/CSV/JSON 解析 + 字段校验 + 缓存）与 ImportDialog 导入对话框。

### T-1-4 ~ T-1-7：数据输入模块 ✅

**做了什么**
- T-1-4/5/6：实现 `core/import_service.py`（ImportService）+ `core/data_source_types.py`（4 类数据源枚举与字段映射规范）。支持 Excel/CSV/JSON 三格式解析为统一 records，字段别名映射、必填字段级校验、解析结果缓存入 `data_source_configs.data_cache`。测试计划与缺陷两类数据源适配完成。
- T-1-7：实现 `ui/import_dialog.py`（ImportDialog），支持拖拽文件 + 按钮选择 + 导入后预览表格。
- 创建测试 fixtures（defects.xlsx 6 条、test_plan.csv、defects.json），验证 Excel/CSV/JSON 导入、缓存读取、预览、必填校验、类型校验全部通过。

**遇到什么问题**
- CSV 编码兼容：Windows 导出的 CSV 常为 GBK，解析器按 utf-8-sig/utf-8/gbk/gb18030 顺序回退，避免乱码。

**明天要做什么**
- T-1-8 ~ T-1-10：实现 TemplateService（CRUD/版本/变量提取）+ Excel 模板导入 + 模板编辑器对话框。

### T-1-8 ~ T-1-10：模板管理模块 ✅

**做了什么**
- T-1-8/9：实现 `core/template_service.py`（TemplateService）：模板 CRUD、分类、版本管理（更新时版本号+1 并保存历史快照、回滚、发布）、变量提取（识别 `{var}`/`{% for %}`/`{% if %}`/`{{loop.index}}`/`{{var.attr}}`）、Excel 模板导入（三列规范：标题/变量/展示规则 → 内部 Jinja2 格式）。
- 实现 `core/template_seed.py` 预置标准版 V3.0 模板（对齐 PRD 附录 10.1）。
- T-1-10：实现 `ui/template_editor_dialog.py`（TemplateEditorDialog）：代码编辑器（等宽字体）+ 实时变量提取展示 + 保存。
- 验证：Excel 模板导入、标准模板预置（幂等）、变量提取（simple_vars 5/loop_vars 7/if_vars 6/double_vars 7/uses_loop_index）、更新版本递增、发布全部通过。

**遇到什么问题**
- 无重大问题。模板语法混用单括号 `{result}` 与双括号 `{{item.name}}`，在生成引擎预处理阶段统一转换（见 T-1-17）。

**明天要做什么**
- T-1-11 ~ T-1-18：实现核心生成引擎（规则 1~8）+ 缺陷分析器 + 覆盖分析器 + Jinja2 渲染 + HtmlRenderer 颜色标记。

### T-1-11 ~ T-1-18：核心生成引擎与颜色标记 ✅

**做了什么**
- T-1-12：实现 `core/defect_analyzer.py`（DefectAnalyzer）：缺陷分布统计（总数/P0/P1 数量与占比、模块缺陷计数、缺陷过多模块）+ 主要问题筛选（P0 全列 + P1 主流程关键字筛选 + 平台分组 + 组内按严重等级与创建时间排序）。
- T-1-13：实现 `core/coverage_analyzer.py`（CoverageAnalyzer）：规则 5 不充分识别（缺陷数超阈值/P0P1 阻塞/环境问题）+ 规则 6 未覆盖识别（方法一：计划 vs 范围；方法二：未执行用例 Block/NA 标记）。
- T-1-11/14/15/16/17：实现 `core/generation_engine.py`（GenerationEngine）：规则 1（结果手动选择，不自动判定）、规则 2（时间半天粒度）、规则 3（环境逗号分隔）、规则 4（不夸大原则）、规则 7（概述段落填空）、规则 8（主要问题），Jinja2 渲染 + 空值章节自动隐藏（`{% if %}`）。配套 `utils/date_parser.py` 日期解析。
- T-1-18：实现 `utils/html_renderer.py`（HtmlRenderer）：纯文本 → 富文本 HTML，应用 5 条颜色标记规则（通过绿色/不通过红色/占比超阈值红色/P0 红色加粗/主要风险橙色）。
- 端到端验证：规则 1 未选结果正确报错；规则 2~8 全部正确填充；颜色标记含 #DD0000 与 P0 加粗；空值章节隐藏；耗时 246ms（≤3s）。

**遇到什么问题**
- **Jinja2 渲染报 `TemplateSyntaxError: expected token ':', got '}'`**：根因是同时做了"预处理 `{var}`→`{{var}}`"和"设置 Jinja2 单括号分隔符 `variable_start_string='{'`"，两者冲突导致 `{{result}}` 被解析为变量名 `{result`。修正：移除自定义分隔符，只用默认 `{{ }}` + 预处理。修正后渲染正常。

**明天要做什么**
- T-1-19 ~ T-1-23：实现主窗口、数据面板、预览面板、导出服务、生成记录写入，完成 GUI 闭环。

### T-1-19 ~ T-1-23：界面、导出与记录 ✅

**做了什么**
- T-1-20：实现 `ui/data_panel.py`（DataPanel）：模板下拉、测试结果下拉（必选）、时间选择器（半天颗粒度）、环境复选框（10 个固定值 + 全选/取消全选）、测试范围可编辑列表、数据源导入按钮、生成按钮。导入测试计划后自动填充时间/环境/范围默认值。
- T-1-21：实现 `ui/preview_panel.py`（PreviewPanel）：富文本预览编辑器 + 复制（富文本/纯文本双模式）+ 导出 Word + 保存为案例按钮。
- T-1-22：实现 `core/export_service.py`（ExportService）：Word 导出（解析 HTML 颜色/加粗标记转 docx 段落格式）+ HTML/Markdown/纯文本导出 + 富文本复制。
- T-1-23：实现 `core/generation_log_service.py`（GenerationLogService）：生成记录写入 generation_logs（耗时/过滤条件/手动输入/输出快照）+ 案例保存（关联模板+输入快照+输出内容）。
- T-1-19：重写 `ui/main_window.py`（MainWindow）：菜单栏（文件/模板/数据源/帮助）+ 左右分割布局（DataPanel | PreviewPanel）+ 信号槽连接（生成/保存案例）。更新 `main.py` 加入启动初始化（建表+预置数据+标准模板）。

**遇到什么问题**
- **`QAction` 导入位置**：PyQt5 中 `QAction` 在 `PyQt5.QtWidgets`（非 QtGui，那是 PyQt6），首版从 QtGui 导入失败，已修正。
- **中文引号嵌套**：preview_panel.py 占位文本中 `"生成"` 中文引号导致字符串语法错误，改为「生成」书名号。

**明天要做什么**
- T-1-24 ~ T-1-26：端到端联调、单元测试、must.md 验收核对。

### T-1-24 ~ T-1-26：联调、测试与验收 ✅

**做了什么**
- T-1-24：端到端联调通过——启动应用 → 导入缺陷+测试计划 → 自动填充默认值 → 选模板 → 选测试结果 → 生成 → 预览 → 导出 Word（37289 bytes）→ 保存案例。生成记录与案例均正确入库。
- T-1-25：编写 `tests/test_m1.py` 17 个单元测试，覆盖规则 1~8、颜色标记（通过/不通过）、导入（Excel/CSV/校验失败）、导出（Word/HTML）、性能（≤3s）。**17/17 全部通过**。
- T-1-26：must.md 规范核对 27 项（技术栈/三层架构/5表/4类数据源/10预设变量/10环境/颜色Hex/规则1不自动判定/空值隐藏/不夸大/性能/4种导出/无网络依赖），**27/27 全部通过**。

**遇到什么问题**
- 验收脚本初版期望"9 个预设变量"，实际 PRD/must.md 列了 10 个（result/start_date/end_date/environments/test_scope/insufficient/uncovered/overview_text/main_issues/risks），修正期望值后 27/27 通过。这是验收脚本笔误，非实现问题。
- 测试 teardown 时 Windows 下 SQLite 文件占用 `PermissionError`，已加 `close_all_sessions` + 容错忽略。

**明天要做什么**
- 阶段 1（M1 MVP）全部完成（26/26 任务 ✅），验收通过：单机可完成"导入 → 选模板 → 手动选结果 → 生成 → Word 导出/复制"闭环，17 单元测试通过，must.md 规范核对 27/27 通过。
- 进入阶段 2（M2 智能增强）：从 T-2-1 开始，实现需求变更/未执行用例数据源 + 规则 9 项目风险 + 案例学习润色 + 多格式导出。

---

## 阶段 1 完成总结（2025-03-27）

| 模块 | 任务 | 状态 |
|------|------|------|
| 数据层（ORM） | T-1-1 ~ T-1-3 | ✅ |
| 数据输入模块 | T-1-4 ~ T-1-7 | ✅ |
| 模板管理模块 | T-1-8 ~ T-1-10 | ✅ |
| 核心生成引擎（规则 1~8） | T-1-11 ~ T-1-18 | ✅ |
| 界面与导出 | T-1-19 ~ T-1-23 | ✅ |
| M1 集成与验收 | T-1-24 ~ T-1-26 | ✅ |

**M1 验收结论**：26 个任务全部完成，17 个单元测试通过，must.md 规范核对 27/27 通过。单机可完成"导入 → 选模板 → 手动选结果 → 生成 → Word 导出/复制"完整闭环，生成耗时 246ms（≤3s），颜色标记在预览/导出/复制三场景一致保留。具备进入阶段 2（M2 智能增强）开发条件。

---

## 2026-07-24 · M1 验收后缺陷修复（BUG-001 ~ BUG-007）

### 缺陷登记与修复 ✅

**做了什么**
- 创建 `defects.md` 登记 7 个用户反馈缺陷，逐个修复并标记状态。
- **BUG-001**（移除模板选择）：移除 DataPanel 模板下拉与 MainWindow 模板菜单，生成直接用预置标准模板。
- **BUG-002**（时间改上午/下午）：DataPanel 用 QDateEdit + 上午/下午下拉替换 QTimeEdit；重构 `date_parser.parse_date` 优先识别上午/下午，纯日期默认上午，兼容旧 HH:MM。
- **BUG-003**（环境两类下拉）：DataPanel 用 IM 测试环境（2 项）+ 服务测试环境（8 项）两个下拉替换 10 个复选框；新增 `IM_ENVIRONMENT_OPTIONS`/`SERVICE_ENVIRONMENT_OPTIONS`，合计仍为 10 个固定环境。
- **BUG-004**（测试计划改粘贴）：DataPanel 新增 `plan_edit` 文本框，粘贴计划测试的功能模块（每行一个）。
- **BUG-005**（.xls 导入）：ImportService 新增 `_parse_xls()`（xlrd），按扩展名分流 .xls/.xlsx；安装 xlrd + xlwt，加入 requirements.txt。
- **BUG-006**（计划与执行分开）：GenerationInput 新增 `test_plan_modules`；DataPanel 分设 `plan_edit`（测试计划）与 `scope_edit`（执行数据）；GenerationEngine 规则 6 用 test_plan_modules 对比测试范围识别未覆盖。
- **BUG-007**（需求变更改文本）：DataPanel 新增 `req_edit` 单行文本；GenerationInput 新增 `requirement_change` 字段。
- 新增 5 个 BUG 修复测试，端到端验证全部通过。

**遇到什么问题**
- `parse_date("2025-03-10")` 初版返回 `00:00`（dateparser 把纯日期解析为带时分），重构为先提取年月日再判断上午/下午/时分，修正后纯日期默认上午。
- xlwt 需用 venv 的 pip 安装（系统 pip 装到了别处）。
- 数据库被占用导致测试用临时数据库验证。

**修改结果**
- 7 个缺陷全部 ✅ 已修复，详见 defects.md。
- 单元测试 22/22 通过（17 原有 + 5 新增），无回归。
- 端到端验证：计划 5 模块/执行 4 模块正确识别"会员积分系统"未覆盖；时间显示上午/下午；.xls 导入 2 条；环境两类下拉。

**明天要做什么**
- 缺陷修复完成，可重新判定可用性。
- 进入阶段 2（M2 智能增强）：规则 9 项目风险 + 案例学习润色 + 多格式导出 + 人工微调。

---

## 2026-07-24 · 第二轮缺陷修复（BUG-008 ~ BUG-012）

### 缺陷登记与修复 ✅

**做了什么**
- 在 defects.md 登记 5 个二轮缺陷，逐个修复。
- **BUG-008**（环境重新分类）：api.ys7、mixlink 从服务类移到 IM 类（均为 IM 线上/线上版本），重新划分为 IM 类 4 个 + 服务类 6 个，合计仍 10 个固定环境。
- **BUG-009**（环境必填）：DataPanel `_on_generate` 新增环境必填校验，IM/服务均未选时弹提示阻止生成；环境框标题标注必填，下拉首项改"（请选择）"。
- **BUG-010**（需求变更多条）：req_edit 从单行 QLineEdit 改为多行 QPlainTextEdit，每行一条；新增 `get_requirement_changes()` 返回列表；GenerationInput.requirement_change 改为 `list[str]`。
- **BUG-011**（.xls xlrd 缺失友好提示）：_parse_xls 缺 xlrd 时抛友好提示"请用 .venv 启动或 pip install xlrd"；ImportDialog 捕获显示。根因是用户用系统 python 启动（无 xlrd）。
- **BUG-012**（测试计划提取关键字段）：新增 `utils/test_plan_parser.py` 启发式解析测试计划文本（提取起止时间含上午/下午、环境关键字、功能模块）；DataPanel 新增"智能解析"按钮，解析后自动填充日期/时段/环境/执行范围。

**遇到什么问题**
- BUG-011 验证时模拟 xlrd 缺失的 hack 方式（sys.modules 注入 None、fake_import）干扰了 Python import 机制，导致异常未被 try 捕获；改用最小脚本确认 `except ImportError` 能捕获 `ModuleNotFoundError`（其子类），代码逻辑正确，真实缺失场景会显示友好提示。
- test_bug003 期望 IM=2/服务=8，BUG-008 改为 IM=4/服务=6 后需更新测试期望值。

**修改结果**
- 5 个缺陷全部 ✅ 已修复，详见 defects.md。
- 单元测试 24/24 通过（22 原有 + 2 新增 BUG-009/012，BUG-003 测试更新），无回归。
- GUI 端到端验证：未选环境被必填拦截；需求变更多行解析 2 条；智能解析提取时间/环境/模块并自动填充。

**明天要做什么**
- 二轮缺陷修复完成，可重新判定可用性。
- 进入阶段 2（M2 智能增强）：规则 9 项目风险 + 案例学习润色 + 多格式导出 + 人工微调。

---

## 2026-07-27 · 第三轮缺陷修复（BUG-013 ~ BUG-014）

### 缺陷登记与修复 ✅

**做了什么**
- 在 defects.md 登记 2 个三轮缺陷，逐个修复。
- **BUG-013**（序号堆叠+标题行混入）：新增 `utils/test_scope_parser.py`，清洗测试范围文本：去除行首序号前缀（`1.` `2.` `1、` 等）、过滤【】标题行与"测试人员/测试设备/需求变更"等标签行、保留真实功能模块（含子项）。DataPanel 的 `get_test_scope`/`get_test_plan_modules` 与智能解析模块提取均接入清洗器。
- **BUG-014**（服务单元影响范围不应显示）：`test_scope_parser.py` 新增 `_STOP_KEYWORDS`（含"服务单元影响范围"），清洗时遇到即截断后续内容。

**遇到什么问题**
- 用户真实测试计划含多层结构（标题行 + 带序号条目 + 无序号子项 + 标签行 + 非范围结尾），需综合处理：序号剥离用正则 `^\d+[.、）)]`，标题行用 `【】` 识别，标签行用关键字前缀匹配，截断用停止关键字。子项（如"会前：智能预约会议"）作为独立模块保留。

**修改结果**
- 2 个缺陷全部 ✅ 已修复，详见 defects.md。
- 单元测试 26/26 通过（24 原有 + 2 新增 BUG-013/014），无回归。
- GUI 端到端验证：用户真实示例粘贴后解析 15 条干净模块，生成结果【测试范围】章节序号 1~15 连续，无"1. 1."堆叠、无【测试人员】/【测试设备】标题行、无"需求变更："标签行、无"服务单元影响范围"。

**明天要做什么**
- 三轮缺陷修复完成，可重新判定可用性。
- 进入阶段 2（M2 智能增强）：规则 9 项目风险 + 案例学习润色 + 多格式导出 + 人工微调。





