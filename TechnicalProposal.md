# 测试结果反馈内容自动生成系统 · 技术方案

## 文档信息

| 项目 | 内容 |
|------|------|
| 文档名称 | 测试结果反馈内容自动生成系统 技术方案 |
| 文档版本 | V1.0 |
| 制定日期 | 2025-03-27 |
| 文档状态 | 评审稿 |
| 起草人 | 技术专家（AI） |
| 关联文档 | 《测试结果反馈内容自动生成系统 产品需求文档（PRD）V3.0》 |

## 修订记录

| 版本 | 日期 | 修订人 | 修订内容 |
|------|------|--------|----------|
| V1.0 | 2025-03-27 | 技术专家（AI） | 初稿，完成技术选型、架构设计、数据库 Schema、API 设计、目录结构与依赖清单 |

---

## 1. 技术选型

### 1.1 前端框架（GUI 框架）

| 方案 | 优势 | 劣势 | 上手难度 | 适合非程序员程度 | AI 编程支持度 |
|------|------|------|----------|------------------|----------------|
| **PyQt5（推荐）** | 1. 组件丰富，所见即所得；2. 支持富文本、表格、树形控件；3. 中文资料多，AI 训练数据充足 | 1. 安装包稍大（约 50MB）；2. 商业应用需注意 LGPL 协议 | ★★☆☆☆（中等） | ★★★★☆（有 Qt Designer 拖拽工具） | ★★★★★（Claude/GPT 对 PyQt5 非常熟悉） |
| Tkinter（内置） | 1. 无需额外安装；2. 轻量级，打包小 | 1. 控件简陋，美观度差；2. 富文本支持弱；3. 缺乏现代化 UI 组件 | ★☆☆☆☆（最简单） | ★★★★★（但功能受限） | ★★★★☆（但生成质量不如 PyQt5） |
| Kivy | 1. 支持多点触控；2. 跨平台（可发布移动端） | 1. 学习曲线陡峭；2. 对 Windows 桌面原生体验不佳；3. 打包后体积大 | ★★★★☆（较难） | ★★☆☆☆ | ★★★☆☆ |

**选型结论**：选用 **PyQt5 + Qt Designer** 拖拽设计界面，AI 编程能力最强，富文本与颜色标记支持完善。

### 1.2 后端/服务端

桌面应用架构通常为单进程，因此"后端"指业务逻辑层。可选方案：

| 方案 | 优势 | 劣势 | 上手难度 | 适合非程序员程度 | AI 编程支持度 |
|------|------|------|----------|------------------|----------------|
| **纯 Python 单进程（推荐）** | 1. 无网络通信，简单可靠；2. 直接用 Python 函数调用，调试方便；3. 无部署成本 | 1. 无法做多进程并发（非必需） | ★★☆☆☆ | ★★★★★ | ★★★★★ |
| Python + Flask 本地 API | 1. 前后端分离，可扩展 Web 版；2. 易于单元测试 | 1. 需启动本地 HTTP 服务；2. 增加复杂度 | ★★★☆☆ | ★★★☆☆ | ★★★★☆ |
| Python + Celery（任务队列） | 1. 支持异步生成大报告 | 1. 需安装 RabbitMQ/Redis；2. 过度工程化 | ★★★★★ | ★☆☆☆☆ | ★★★☆☆ |

**选型结论**：采用 **纯 Python 单进程 + 三层架构**（视图层 → 业务层 → 数据层），不使用独立后端服务。

### 1.3 数据库

| 方案 | 优势 | 劣势 | 免费额度 | 上手难度 |
|------|------|------|----------|----------|
| **SQLite（推荐）** | 1. 零配置，文件即数据库；2. 原生 Python 支持（sqlite3 模块）；3. 单机场景性能足够（百万级数据） | 1. 不支持并发写入（单用户无影响）；2. 无用户管理功能（不需要） | 完全免费 | ★☆☆☆☆ |
| DuckDB | 1. 针对分析型查询优化；2. 可直接查询 CSV/Excel 文件 | 1. 社区较新，中文资料少；2. 不适合频繁写入 | 完全免费 | ★★☆☆☆ |
| JSON 文件存储 | 1. 无需数据库引擎；2. 可在 Git 中版本控制 | 1. 查询效率低；2. 缺乏完整性约束 | 完全免费 | ★☆☆☆☆ |

**选型结论**：使用 **SQLite + SQLAlchemy ORM**（提供更高层抽象，方便 AI 生成代码）。

### 1.4 关键库选型

| 用途 | 选型 | 说明 |
|------|------|------|
| 模板渲染 | Jinja2 | 支持 `{% for %}` / `{% if %}` 循环条件语法，与需求模板语法一致 |
| Excel 读写 | openpyxl | 解析 .xlsx 模板与数据导入 |
| Word 导出 | python-docx | 生成 .docx，支持富文本与颜色 |
| PDF 导出 | reportlab | 轻量 PDF 生成（备选 weasyprint） |
| Markdown 导出 | markdown | HTML ↔ Markdown 转换 |
| 日期解析 | dateparser | 灵活解析半天粒度日期 |
| 打包 | PyInstaller | 打包为 Windows exe |

---

## 2. 架构设计

### 2.1 整体架构图

系统采用三层架构，层间通过信号/槽（事件驱动）与 ORM 解耦：

```
┌─────────────────────────────────────────────────────┐
│                     用户界面层 (PyQt5)                │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐ │
│  │ 数据配置面板 │  │ 内容预览编辑器│  │  菜单/工具栏 │ │
│  │ (选择模板、  │  │ (富文本显示、 │  │ (文件、模板、│ │
│  │  导入数据、  │  │  编辑、染色)  │  │  配置、帮助) │ │
│  │  下拉选择)   │  │              │  │             │ │
│  └─────────────┘  └──────────────┘  └─────────────┘ │
└───────────────────────┬─────────────────────────────┘
                        │ 信号/槽 (事件驱动)
                        ▼
┌─────────────────────────────────────────────────────┐
│                 应用服务层 (Python)                   │
│  ┌─────────────────┐  ┌───────────────────────────┐  │
│  │  模板服务        │  │  数据导入服务              │  │
│  │ (TemplateService)│  │ (ImportService)           │  │
│  │ 解析Excel模板,   │  │ 解析Excel/CSV,API对接     │  │
│  │ 管理版本         │  │                          │  │
│  └─────────────────┘  └───────────────────────────┘  │
│  ┌─────────────────────────────────────────────────┐ │
│  │        核心生成引擎 (GenerationEngine)            │ │
│  │  - 测试结果 (手动选择)                           │ │
│  │  - 测试时间解析                                 │ │
│  │  - 测试不充分识别 (缺陷阻塞分析)                 │ │
│  │  - 测试未覆盖识别 (Block/NA分析)                │ │
│  │  - 测试概述生成 (缺陷分布统计)                   │ │
│  │  - 主要问题筛选 (P0全部 + 部分P1)               │ │
│  │  - 项目风险总结 (规则引擎)                       │ │
│  └─────────────────────────────────────────────────┘ │
│  ┌─────────────────┐  ┌───────────────────────────┐  │
│  │ 案例学习服务    │  │ 导出服务                  │  │
│  │(CaseLearning    │  │(ExportService)            │  │
│  │ Service)        │  │ Word/PDF/HTML/Markdown    │  │
│  │ 高频句式提取润色│  │                          │  │
│  └─────────────────┘  └───────────────────────────┘  │
└───────────────────────┬─────────────────────────────┘
                        │ ORM (SQLAlchemy)
                        ▼
┌─────────────────────────────────────────────────────┐
│                  数据层 (SQLite)                      │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌────────┐  │
│  │模板表│ │案例表│ │生成记│ │数据源│ │系统配置│  │
│  │      │ │      │ │录表  │ │配置表│ │表      │  │
│  └──────┘ └──────┘ └──────┘ └──────┘ └────────┘  │
└─────────────────────────────────────────────────────┘
```

### 2.2 分层职责

| 层 | 职责 | 关键模块 |
|----|------|----------|
| 用户界面层（UI） | 交互、数据配置、富文本预览编辑、颜色渲染 | main_window、data_panel、preview_panel |
| 应用服务层（Service） | 业务逻辑、智能填充规则、模板渲染、导出 | GenerationEngine、TemplateService、ImportService、ExportService |
| 数据层（Model） | 持久化、ORM 映射、数据缓存 | SQLAlchemy ORM 模型、SQLite 文件 |

### 2.3 数据流向（一次完整生成流程）

```
1. 用户点击"生成"按钮
2. 视图层发出信号，携带用户选择的参数（模板ID、手动选择的测试结果、时间、环境等）
3. 应用服务层接收请求：
   a. 模板服务加载模板内容并解析变量
   b. 数据导入服务获取已导入的数据（缺陷、测试计划等）
   c. 生成引擎按规则填充：
      - 读取用户手动输入（测试结果、时间、环境、范围）
      - 从数据库查询缺陷数据，执行不充分/未覆盖识别
      - 统计缺陷分布，生成概述
      - 筛选主要问题
      - 总结项目风险
4. 生成引擎返回填充后的完整文本（含颜色标记的富文本）
5. 视图层将结果渲染到预览区域
6. 用户可手动编辑，编辑后点击"保存为案例" → 数据层存储生成记录
```

### 2.4 扩展接口设计

遵循开放-封闭原则，核心生成引擎与数据源、模板引擎、案例学习通过接口解耦，便于后续替换实现：

| 接口 | 方法 | 用途 |
|------|------|------|
| `IDataSourceProvider` | `GetData(filter)` | 接入新数据源（如性能测试报告） |
| `ITemplateEngine` | `Render(template, context)` | 支持新模板语言（如 Jinja2、FreeMarker） |
| `ICaseLearner` | `GenerateOverview(data)` | 案例学习模型替换（规则引擎 → NLP 模型） |

---

## 3. 数据库 Schema

基于需求 V3.0 的数据模型，设计以下核心表。

### 3.1 模板表（templates）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 模板 ID |
| name | VARCHAR(100) | NOT NULL | 模板名称 |
| category | VARCHAR(50) | DEFAULT '通用' | 分类（功能测试/回归测试等） |
| format_type | VARCHAR(20) | NOT NULL | 原始格式（Excel/Word/HTML/Markdown/纯文本） |
| content | TEXT | NOT NULL | 模板内容（含变量和循环语法） |
| version | INTEGER | DEFAULT 1 | 版本号 |
| status | VARCHAR(20) | DEFAULT 'published' | 状态（draft/published） |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | 创建时间 |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | 更新时间 |

**索引**：`idx_templates_name (name)`、`idx_templates_category (category)`

### 3.2 案例表（cases）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 案例 ID |
| template_id | INTEGER | FOREIGN KEY → templates.id | 关联模板 |
| input_snapshot | TEXT | NOT NULL | 输入数据快照（JSON 字符串） |
| output_content | TEXT | NOT NULL | 最终输出内容（含颜色标记的 HTML） |
| rating | INTEGER | DEFAULT 3 | 用户评分（1-5） |
| use_count | INTEGER | DEFAULT 0 | 被引用次数 |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**索引**：`idx_cases_template (template_id)`

### 3.3 生成记录表（generation_logs）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 记录 ID |
| template_id | INTEGER | FOREIGN KEY → templates.id | 使用的模板 |
| filter_conditions | TEXT | JSON 格式 | 数据过滤条件 |
| manual_inputs | TEXT | JSON 格式 | 用户手动输入（测试结果、时间修改等） |
| generation_duration | REAL | 毫秒 | 生成耗时 |
| output_preview | TEXT | 生成结果的 HTML 快照 | 用于历史查看 |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | 生成时间 |

**索引**：`idx_logs_template (template_id)`、`idx_logs_created (created_at)`

### 3.4 数据源配置表（data_source_configs）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 配置 ID |
| source_type | VARCHAR(50) | NOT NULL | 类型（test_plan/defect/change_requirement/unexecuted_case） |
| display_name | VARCHAR(100) | | 可读名称，例如"2025-03-17 测试计划" |
| file_path | VARCHAR(500) | | 本地文件路径，导入的文件路径 |
| last_sync_time | DATETIME | | 最近同步时间，上次导入时间 |
| data_cache | TEXT | JSON 格式 | 缓存的数据（避免重复解析） |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**索引**：`idx_datasource_type (source_type)`

### 3.5 系统配置表（system_configs）

| 字段名 | 类型 | 约束 | 说明 |
|--------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | |
| config_key | VARCHAR(100) | UNIQUE NOT NULL | 配置键 |
| config_value | TEXT | NOT NULL | 配置值（JSON 格式） |
| description | VARCHAR(200) | | 说明，例如"不充分内容判断缺陷阈值" |

**索引**：`idx_config_key (config_key)`

**预置配置项示例**：

| config_key | config_value | 说明 |
|------------|--------------|------|
| `insufficient_defect_threshold` | `3` | 一个功能模块超过 3 个缺陷视为不充分 |
| `overview_defect_threshold` | `5` | 主要问题模块的缺陷数阈值 |
| `uncovered_block_reasons` | `["缺陷阻塞","环境阻塞","需求阻塞"]` | 未覆盖识别的 Block 原因 |
| `risk_templates` | 预置风险模板列表 | 项目风险自动匹配模板 |
| `color_scheme` | `{"pass":"#00AA00","fail":"#DD0000","p0_bold_red":"...","major_risk":"#FF8C00"}` | 颜色方案 |

### 3.6 关联关系

```
templates 1 ──── * cases
templates 1 ──── * generation_logs
data_source_configs   独立存储导入数据源信息
system_configs        独立存储全局配置
```

> **说明**：原始导入的 Excel 数据（缺陷、测试计划等）不单独建表，而是解析后缓存在 `data_source_configs.data_cache` 中，每次生成时从缓存读取。若数据量大可考虑升级为临时表，但 MVP 阶段用 JSON 缓存即可。

### 3.7 ER 关系示意

```
┌────────────┐       ┌────────┐       ┌──────────────────┐
│ templates  │1─────*│ cases  │       │ data_source_configs│
│ (模板表)    │       │(案例表)│       │ (数据源配置表)    │
└─────┬──────┘       └────────┘       └──────────────────┘
      │1
      │
      │*
┌──────────────────┐                   ┌────────────────┐
│ generation_logs  │                   │ system_configs │
│ (生成记录表)     │                   │ (系统配置表)    │
└──────────────────┘                   └────────────────┘
```

---

## 4. API 设计

由于是桌面应用，API 指内部服务层接口，按照 RESTful 风格设计函数签名，便于 AI 理解和后期扩展 Web 版。

### 4.1 模板管理接口

| 方法 | 路径 | 描述 | 请求参数 | 返回值 | 错误码 |
|------|------|------|----------|--------|--------|
| GET | `/api/templates` | 获取所有模板列表 | query: `category`（可选） | `{ "data": [ {id, name, category...} ] }` | 200 |
| GET | `/api/templates/{id}` | 获取单个模板详情 | path: `id` | `{ "data": { "content", "variables"... } }` | 200 / 404 |
| POST | `/api/templates` | 创建新模板 | body: `{ "name", "content", "format_type"... }` | `{ "data": { "id" } }` | 201 / 400 |
| PUT | `/api/templates/{id}` | 更新模板 | body: `{ "name", "content"... }` | `{ "data": { "id" } }` | 200 / 404 |
| DELETE | `/api/templates/{id}` | 删除模板 | path: `id` | `{ "message": "deleted" }` | 200 / 404 |
| POST | `/api/templates/import` | 导入 Excel 模板 | file: 文件流（xlsx） | `{ "data": { "template_id" } }` | 201 / 400 |

### 4.2 数据导入接口

| 方法 | 路径 | 描述 | 请求参数 | 返回值 | 错误码 |
|------|------|------|----------|--------|--------|
| POST | `/api/datasource/import` | 导入数据文件 | body: `{ "source_type", "file_path" }` | `{ "data": { "id", "summary" } }` | 201 / 400 |
| GET | `/api/datasource` | 获取所有导入的数据源 | - | `{ "data": [ {id, type, name...} ] }` | 200 |
| DELETE | `/api/datasource/{id}` | 删除数据源 | path: `id` | `{ "message": "deleted" }` | 200 / 404 |
| GET | `/api/datasource/{id}/preview` | 预览数据内容 | path: `id` | `{ "data": { "fields", "rows" } }` | 200 / 404 |

### 4.3 内容生成接口（核心）

| 方法 | 路径 | 描述 | 请求参数 | 返回值 | 错误码 |
|------|------|------|----------|--------|--------|
| POST | `/api/generate` | 执行一次内容生成 | body: `{ "template_id", "manual_inputs": {...}, "data_source_ids": [...] }` | `{ "data": { "output_html", "variables_used" } }` | 200 / 400 |
| POST | `/api/generate/dry-run` | 验证模板变量是否正确（不保存记录） | body: 同上 | 同上 | 200 |

**`manual_inputs` 结构示例**：

```json
{
    "result": "测试不通过",
    "start_date": "2025-03-10 09:00",
    "end_date": "2025-03-17 18:00",
    "environments": ["test1", "test3", "mixlink"],
    "test_scope": [
        {"name": "用户登录功能", "is_block_verified": false},
        {"name": "支付迭代功能（V2.3）", "is_block_verified": false},
        {"name": "分享功能", "is_block_verified": true}
    ],
    "insufficient_override": null,
    "uncovered_override": null
}
```

### 4.4 导出接口

| 方法 | 路径 | 描述 | 请求参数 | 返回值 | 错误码 |
|------|------|------|----------|--------|--------|
| POST | `/api/export` | 导出生成结果为文件 | body: `{ "format": "word\|pdf\|html\|markdown\|txt", "content_html": "...", "output_path": "..." }` | `{ "data": { "file_path" } }` | 200 / 400 |
| POST | `/api/export/copy` | 复制到剪贴板 | body: `{ "content_html": "...", "rich_text": true }` | `{ "message": "copied" }` | 200 |
| POST | `/api/export/save-case` | 将当前生成保存为案例 | body: `{ "template_id", "input_snapshot", "output_content" }` | `{ "data": { "case_id" } }` | 201 |

### 4.5 案例与配置管理接口

| 方法 | 路径 | 描述 | 请求参数 | 返回值 | 错误码 |
|------|------|------|----------|--------|--------|
| GET | `/api/cases` | 获取案例列表 | query: `template_id`（可选） | `{ "data": [ {id, template_id, rating...} ] }` | 200 |
| GET | `/api/config` | 获取所有系统配置 | - | `{ "data": {...} }` | 200 |
| PUT | `/api/config` | 更新系统配置 | body: `{ "config_key", "config_value" }` | `{ "data": { "config_key" } }` | 200 / 400 |
| POST | `/api/learn/analyze` | 触发案例学习分析 | body: `{ "template_id" }` | `{ "data": { "patterns_extracted" } }` | 200 |

### 4.6 错误码约定

| 错误码 | 含义 | 触发场景 |
|--------|------|----------|
| 200 | 成功 | 正常请求 |
| 201 | 创建成功 | POST 创建资源 |
| 400 | 请求参数错误 | 字段缺失、格式不合法、模板变量解析失败 |
| 404 | 资源不存在 | 模板/数据源/案例 ID 未找到 |
| 500 | 内部错误 | 生成引擎异常、导出失败 |

---

## 5. 项目目录结构

采用清晰的分层结构，便于 AI 生成和维护。

```
test-report-generator/
├── main.py                          # 程序入口，启动 PyQt 应用
├── requirements.txt                 # Python 依赖列表
├── setup.py                         # 打包配置（PyInstaller）
├── README.md                        # 项目说明
│
├── ui/                              # 视图层（PyQt5 界面）
│   ├── __init__.py
│   ├── main_window.py               # 主窗口（菜单栏、左右分割布局）
│   ├── data_panel.py                # 左侧数据配置面板（数据导入、选择模板、手动输入）
│   ├── preview_panel.py             # 右侧内容预览与编辑面板（富文本编辑器）
│   ├── template_editor_dialog.py    # 模板编辑对话框（代码编辑器）
│   ├── import_dialog.py             # 数据导入对话框（支持拖拽）
│   ├── config_dialog.py             # 系统配置对话框
│   └── resources/                   # UI 资源
│       ├── icons/                   # 图标文件
│       └── styles/                  # QSS 样式表
│
├── core/                            # 业务逻辑层
│   ├── __init__.py
│   ├── generation_engine.py         # 核心生成引擎（实现 9 条智能填充规则）
│   ├── template_service.py          # 模板管理（解析、变量提取、Excel 导入）
│   ├── import_service.py            # 数据导入服务（解析 Excel/CSV/API）
│   ├── defect_analyzer.py           # 缺陷分析（分布统计、阈值判断）
│   ├── coverage_analyzer.py         # 覆盖分析（不充分/未覆盖识别）
│   ├── risk_engine.py               # 风险总结引擎（匹配预置模板）
│   ├── case_learning.py             # 案例学习服务（高频句式提取）
│   └── export_service.py            # 导出服务（Word/PDF/HTML 等）
│
├── models/                          # 数据模型层（SQLAlchemy ORM）
│   ├── __init__.py
│   ├── base.py                      # 数据库引擎和会话管理
│   ├── template.py                  # 模板表模型
│   ├── case.py                      # 案例表模型
│   ├── generation_log.py            # 生成记录表模型
│   ├── data_source.py               # 数据源配置表模型
│   └── system_config.py             # 系统配置表模型
│
├── interfaces/                      # 扩展接口（开放-封闭原则）
│   ├── __init__.py
│   ├── data_source_provider.py      # IDataSourceProvider
│   ├── template_engine.py           # ITemplateEngine
│   └── case_learner.py              # ICaseLearner
│
├── utils/                           # 工具模块
│   ├── __init__.py
│   ├── html_renderer.py             # 富文本渲染（颜色标记转换）
│   ├── date_parser.py               # 日期解析（半天粒度）
│   ├── template_variables.py        # 固定变量定义列表
│   └── color_scheme.py              # 颜色方案配置
│
├── tests/                           # 单元测试
│   ├── __init__.py
│   ├── test_generation_engine.py
│   ├── test_import_service.py
│   └── test_export_service.py
│
└── data/                            # 本地数据存储目录（运行时自动创建）
    ├── database.db                  # SQLite 数据库文件
    ├── downloaded_templates/        # 导入的原始模板文件备份
    └── logs/                        # 运行日志
```

---

## 6. 关键依赖清单

### 6.1 核心依赖（requirements.txt）

```text
PyQt5>=5.15.9          # 桌面 GUI 框架
SQLAlchemy>=2.0.23     # ORM 数据库操作
python-docx>=1.1.0     # Word 导出
reportlab>=4.0         # PDF 导出（或使用 weasyprint，但 reportlab 更轻量）
markdown>=3.5.1        # Markdown 导出
openpyxl>=3.1.2        # Excel 读写（导入模板和数据）
jinja2>=3.1.2          # 模板渲染引擎（循环/条件语法支持）
dateparser>=1.2.0      # 灵活日期解析
pyinstaller>=6.4.0     # 打包为 exe
```

### 6.2 可选增强依赖

| 依赖 | 版本 | 用途 |
|------|------|------|
| jieba | >=0.42.1 | 中文分词，用于案例学习（高频句式提取） |
| scikit-learn | >=1.4.0 | 简单 NLP 模型（可选，后期扩展） |

---

## 7. 非功能设计

### 7.1 性能设计

| 指标 | 目标 | 实现策略 |
|------|------|----------|
| 单次生成耗时 | ≤ 3 秒（≤ 100 条缺陷/50 个功能模块） | 数据从 `data_cache` 读取，避免重复解析；规则引擎内存计算 |
| 程序启动时间 | ≤ 5 秒 | 懒加载非首屏模块；数据库连接延迟初始化 |
| 内存占用 | ≤ 500MB（标准场景） | 生成完成后释放中间数据；导出按流式处理 |

### 7.2 可用性设计

- 支持 Windows 10/11（64 位），通过 PyInstaller 打包为单 exe。
- 离线运行：除 API 数据源同步外不依赖网络。
- 中文本地化：界面文案与日期格式均为中文。
- 高 DPI 支持：PyQt5 设置 `AA_EnableHighDpiScaling`，支持 ≥ 150% 缩放。

### 7.3 安全性设计

- 本地数据存储于用户指定目录（`data/`），可选 AES 加密。
- 不向外部网络发送数据（除用户主动配置 API 同步）。
- 普通用户权限运行，无需管理员权限。

### 7.4 可扩展性设计

- 新增数据源：实现 `IDataSourceProvider`，放入插件目录自动加载，工作量 ≤ 2 人天。
- 新增模板格式：实现 `ITemplateEngine`，工作量 ≤ 1 人天。
- 案例学习模型替换：实现 `ICaseLearner`，规则引擎与 NLP 模型可平滑切换。

---

## 8. 部署与打包

### 8.1 打包流程

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. PyInstaller 打包
pyinstaller --noconsole --onefile \
  --name "测试结果反馈生成系统" \
  --add-data "ui/resources;ui/resources" \
  --add-data "data;data" \
  main.py

# 3. 生成 dist/测试结果反馈生成系统.exe
```

### 8.2 安装包制作

- 使用 **NSIS** 或 **Inno Setup** 制作标准 Windows 安装包。
- 安装包大小 ≤ 100MB。
- 支持静默安装参数（供企业批量部署）：`setup.exe /S`。
- 可选自动更新检查（联网时调用更新接口）。

### 8.3 目录与权限

- 默认安装目录：`%LOCALAPPDATA%\TestReportGenerator\`。
- 数据目录：`%LOCALAPPDATA%\TestReportGenerator\data\`（用户可配置）。
- 无需写入系统注册表（除关联文件类型外），普通用户权限即可。

---

## 9. 测试策略

| 测试类型 | 范围 | 工具 |
|----------|------|------|
| 单元测试 | 生成引擎 9 条规则、导入解析、导出转换 | pytest |
| 集成测试 | 完整生成流程（导入 → 生成 → 导出） | pytest + 临时 SQLite |
| 界面测试 | 主窗口交互、拖拽导入、富文本编辑 | PyQt 自带 QTest |
| 兼容性测试 | Windows 10/11、高 DPI、离线场景 | 手动 + 自动化脚本 |

**关键测试用例**：
- 规则 5/6 空值隐藏：无不充分/未覆盖内容时章节不输出。
- 颜色标记一致性：预览、导出 Word、复制富文本三种场景颜色一致。
- 阈值边界：缺陷数 = 阈值 - 1 / 阈值 / 阈值 + 1 的识别结果。
- 模板变量缺失：dry-run 接口返回未填充变量列表。

---

## 10. 开发计划

| 阶段 | 内容 | 对应 PRD 里程碑 |
|------|------|-----------------|
| Sprint 1 | 项目骨架 + 数据库 Schema + 数据导入（测试计划/缺陷）+ 模板 Excel 导入 | M1 MVP |
| Sprint 2 | 生成引擎规则 1~8 + 颜色标记 + Word 导出 + 复制 | M1 MVP |
| Sprint 3 | 需求变更/未执行用例数据源 + 规则 9 项目风险 + 案例学习润色 + 人工微调保存 | M2 智能增强 |
| Sprint 4 | PDF/HTML/Markdown 导出 + 打印/邮件 + 富文本编辑器完善 | M2 智能增强 |
| Sprint 5 | 扩展接口 + 插件加载 + 静默安装 + 自动更新 + 数据加密 | M3 扩展与部署 |

---

## 11. 风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| PyQt5 打包体积偏大（约 50MB） | 安装包接近 100MB 上限 | 使用 `--exclude-module` 排除未用模块；评估 PySide6 替代 |
| LGPL 协议商业使用限制 | 商业分发需注意动态链接 | PyQt5 动态链接满足 LGPL；或改用 PySide6（LGPL 友好） |
| Excel 模板格式不规范 | 导入解析失败 | 提供模板规范文档与样例；导入阶段字段级校验与提示 |
| Jinja2 模板语法错误 | 生成失败 | dry-run 接口预校验；捕获异常并定位变量/语法位置 |
| 案例 JSON 缓存数据量大 | 内存占用上升 | 大数据量升级为临时表；按需加载而非全量缓存 |
