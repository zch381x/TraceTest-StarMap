# 缺陷登记与修复记录（DEFECTS）

> 记录项目开发与验收过程中发现的缺陷、修复方案与结果。
> 状态：⬜ 待修复 / 🔄 修复中 / ✅ 已修复

## 文档信息

| 项目 | 内容 |
|------|------|
| 文档名称 | 缺陷登记与修复记录 |
| 创建日期 | 2026-07-24 |
| 来源 | M1 MVP 验收后用户反馈 |

---

## 缺陷列表

### BUG-001 选择模板功能暂时不需要
- **状态**：✅ 已修复
- **描述**：当前左侧数据配置区有"选择模板"下拉，用户反馈暂时不需要模板选择功能。
- **修复方案**：移除模板下拉，生成时直接使用预置的标准版 V3.0 模板。
- **修改结果**：移除 DataPanel 的 template_combo 与模板相关菜单动作；DataPanel 启动时通过 `seed_standard_template()` 确保标准模板存在，`current_template_id()` 直接返回标准模板 ID；MainWindow 移除"模板"菜单。验证：DataPanel 无 template_combo 属性，生成直接用标准模板 id=1。

### BUG-002 测试时间无需精确到时分，改为上午/下午
- **状态**：✅ 已修复
- **描述**：当前测试时间精确到 HH:MM（如 09:00），用户反馈无需精确到时分，只需上午/下午粒度。
- **修复方案**：时间选择改为"日期 + 上午/下午"下拉，格式从 `XXXX年XX月XX日 XX:XX` 改为 `XXXX年XX月XX日 上午/下午`。
- **修改结果**：DataPanel 用 QDateEdit + 上午/下午 QComboBox 替换原 QTimeEdit；`utils/date_parser.py` 的 `parse_date` 重构为优先识别上午/下午，纯日期默认上午，兼容旧 HH:MM 格式；新增 `HALFDAY_OPTIONS`。验证：生成结果含"上午/下午"，无"09:00"时分。

### BUG-003 测试环境改为下拉选择，分 IM 测试环境与服务测试环境两类
- **状态**：✅ 已修复
- **描述**：当前测试环境为 10 个复选框平铺，用户反馈改为下拉选择，并按 IM 测试环境、服务测试环境两类区分。
- **修复方案**：改为两个下拉框（IM 测试环境、服务测试环境），各自从对应环境列表中选择。
- **修改结果**：DataPanel 用两个 QComboBox（im_env_combo 2 项、svc_env_combo 8 项）替换原 10 个复选框；`template_variables.py` 新增 `IM_ENVIRONMENT_OPTIONS`（2）与 `SERVICE_ENVIRONMENT_OPTIONS`（8），合计仍为 10 个固定环境（must.md 第 8 章不变）。验证：IM 环境 2 个、服务环境 8 个，两类合计=10。

### BUG-004 导入测试计划改为复制粘贴，无需上传文件
- **状态**：✅ 已修复
- **描述**：当前测试计划通过上传文件导入，用户反馈测试计划内容直接复制粘贴即可。
- **修复方案**：测试计划改为多行文本框，用户直接粘贴功能模块列表。
- **修改结果**：DataPanel 新增 `plan_edit`（QPlainTextEdit），用户粘贴计划测试的功能模块（每行一个）；`get_test_plan_modules()` 解析为列表。测试计划不再走文件导入。验证：粘贴 5 个模块正确解析。

### BUG-005 缺陷数据 .xls 文件导入失败
- **状态**：✅ 已修复
- **描述**：缺陷数据文件为 .xls（旧格式）时导入失败，当前 openpyxl 仅支持 .xlsx。
- **修复方案**：引入 xlrd 支持 .xls 格式解析，按扩展名分流（.xls→xlrd，.xlsx→openpyxl）。
- **修改结果**：`import_service.py` 新增 `_parse_xls()` 方法（用 xlrd），`import_file` 按扩展名分流 .xls/.xlsx；安装 xlrd 2.0.2 + xlwt（测试用），加入 requirements.txt。验证：defects.xls 导入 2 条记录，字段映射正确。

### BUG-006 测试计划与执行数据分开
- **状态**：✅ 已修复
- **描述**：当前测试计划与执行数据混在一起，用户反馈两者应分开：测试计划=计划测试的模块，执行数据=实际执行的模块（测试范围）。
- **修复方案**：测试计划（计划模块）与测试范围（执行数据）分开输入，测试计划用于规则 6 方法一对比。
- **修改结果**：GenerationInput 新增 `test_plan_modules` 字段；DataPanel 分设 `plan_edit`（测试计划）与 `scope_edit`（执行数据/测试范围）两个文本框；GenerationEngine 规则 6 优先用 `manual_input.test_plan_modules` 对比测试范围识别未覆盖。验证：计划 5 个模块、执行 4 个模块，正确识别"会员积分系统"为未覆盖。

### BUG-007 需求变更改为文本输入，无需上传文件
- **状态**：✅ 已修复
- **描述**：当前需求变更通过上传文件导入，用户反馈需求变更一般是一句话，无需上传文件。
- **修复方案**：需求变更改为单行文本框输入。
- **修改结果**：DataPanel 新增 `req_edit`（QLineEdit）单行文本输入；GenerationInput 新增 `requirement_change` 字段。需求变更不再走文件导入。验证：文本输入"新增会员积分需求"正确传入 GenerationInput。

---

## 第二轮缺陷（2026-07-24，M1 缺陷修复后再次验收）

### BUG-008 环境分类错误：api.ys7 与 mixlink 应为 IM 线上环境
- **状态**：✅ 已修复
- **描述**：BUG-003 将环境分为 IM 测试环境与服务测试环境两类，但 api.ys7（萤石API环境）实际是 IM 线上环境，mixlink（混合链路环境）是线上版本，应归入 IM 类，而非服务测试环境。
- **修复方案**：将 api.ys7、mixlink 从 SERVICE_ENVIRONMENT_OPTIONS 移到 IM_ENVIRONMENT_OPTIONS，重新划分两类。
- **修改结果**：`template_variables.py` 重新分类：IM 类 4 个（IM：test12、IM：test13、api.ys7、mixlink），服务类 6 个（test1~5、rtcvcsin.ezv-test），合计仍 10 个固定环境。验证：api.ys7、mixlink 在 IM 类，两类合计=10 去重后 10。

### BUG-009 测试环境必填
- **状态**：✅ 已修复
- **描述**：测试环境当前可不填，用户反馈测试环境应为必填项。
- **修复方案**：生成时校验 IM 测试环境与服务测试环境至少选一个，否则提示。
- **修改结果**：DataPanel `_on_generate` 新增环境必填校验，IM/服务均未选时弹提示并阻止生成；环境框标题标注 `*（必填，IM/服务至少选一个）`，下拉首项改为"（请选择）"。验证：未选环境时预览为空（被拦截）。

### BUG-010 需求变更可能多个，交互需更友好
- **状态**：✅ 已修复
- **描述**：BUG-007 将需求变更改为单行文本，但需求变更可能有多个，单行文本框不够友好。
- **修复方案**：需求变更改为多行文本框（每行一条），支持多条需求变更输入。
- **修改结果**：DataPanel `req_edit` 从 QLineEdit 改为 QPlainTextEdit（多行，每行一条）；新增 `get_requirement_changes()` 返回列表；GenerationInput.requirement_change 类型改为 `list[str]`。验证：输入 2 条需求变更正确解析为列表。

### BUG-011 导入 .xls 报 ModuleNotFoundError: No module named 'xlrd'
- **状态**：✅ 已修复
- **描述**：导入 .xls 文件时提示"导入异常 ModuleNotFoundError: No module named 'xlrd'"。根因：用户用系统 python 启动（未装 xlrd），而非 .venv。
- **修复方案**：① 在 _parse_xls 缺 xlrd 时给出明确提示（需用 .venv 或安装 xlrd）；② 在 README/启动说明强调用 .venv 启动；③ 可选：尝试自动安装 xlrd。
- **修改结果**：`import_service._parse_xls` 缺 xlrd 时抛友好提示"解析 .xls 文件需要 xlrd 库...请使用项目虚拟环境启动 .venv/Scripts/python.exe main.py 或 pip install xlrd"；ImportDialog 已捕获并显示。验证：`except ImportError` 能捕获 `ModuleNotFoundError`（其子类），真实缺失场景会显示友好提示。**注意：用户需用 `.venv/Scripts/python.exe main.py` 启动，而非系统 `python`**。

### BUG-012 暂无能力从测试计划中提取关键内容
- **状态**：✅ 已修复
- **描述**：BUG-004 将测试计划改为纯文本粘贴，但用户反馈暂时无法从测试计划中提取相关关键内容（如时间、环境等结构化字段），目前测试计划仅作为功能模块列表。
- **修复方案**：测试计划文本框支持解析结构化内容（如粘贴含时间/环境/模块的文本），尝试提取关键字段填充到对应输入框；若无法提取则仅作为模块列表。
- **修改结果**：新增 `utils/test_plan_parser.py`，启发式解析测试计划文本提取起止时间（含上午/下午）、环境（匹配预定义关键字）、功能模块；DataPanel 新增"智能解析"按钮，解析后自动填充日期/时段/环境/执行范围。验证：粘贴含时间/环境/模块的文本，正确提取起始时间(2025-03-10 上午)、环境(2个)、模块(2个)并填入对应输入框。
