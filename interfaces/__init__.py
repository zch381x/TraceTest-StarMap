"""扩展接口层（开放-封闭原则）。

三大扩展接口（must.md 第 3.2 节）：
- IDataSourceProvider: GetData(filter)  接入新数据源
- ITemplateEngine: Render(template, context)  替换模板引擎
- ICaseLearner: GenerateOverview(data)  案例学习模型替换
主程序不得对具体实现硬编码，插件通过约定目录加载。
"""
