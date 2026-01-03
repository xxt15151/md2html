# 📊 数据库分析报告系统

一个自动化的数据库分析工具套件，包含数据库结构分析、数据摘要生成和AI驱动的PPT报告转换功能。

## 🌟 功能特性

### 1. **数据库摘要器**
- 自动连接和分析数据库结构
- 智能识别数据类型（数值、字符串、日期、布尔等）
- 生成详细的统计摘要和数据质量报告
- 支持SQLite、MySQL、PostgreSQL等多种数据库
- 生成易于阅读的文本格式报告

### 2. **AI报告转换器**
- 将技术报告转换为适合演示的PPT Markdown格式
- 支持多种AI模型（OpenAI、Azure OpenAI、本地模型）
- 自动识别数据库业务用途并提供专业分析建议
- 生成结构清晰的PPT页面布局

## 📁 项目结构

```
project/
├── database_summarizer/      # 数据库摘要器核心代码
│   ├── main.py              # 主程序入口
│   ├── db_connector.py      # 数据库连接抽象层
│   ├── database_summarizer.py  # 核心摘要器
│   ├── data_analyzers.py    # 数据分析器
│   ├── report_generator.py  # 报告生成器
│   ├── utils.py            # 工具函数
│   └── requirements.txt    # Python依赖
├── txt_to_md.py           # AI报告转换器
├── md_to_ppt.py           # md转html
└── README.md            # 本文档
```

## 🚀 快速开始

### 1. 安装依赖

```bash
# 进入项目目录
cd your-project-directory

# 安装依赖
pip install -r requirements.txt
```

### 2. 获取API密钥

如果你要使用AI转换功能，需要准备：

- **OpenAI API密钥**：从 https://platform.openai.com/api-keys 获取
- 或使用其他兼容OpenAI API的服务

## 📊 数据库摘要器使用

### 基本用法

```bash
# 进入数据库摘要器目录
cd database_summarizer

# 1. 创建示例数据库
python main.py --create-sample

# 2. 分析示例数据库
python main.py --db sqlite:///sample_data.db


```

### 支持的数据源

```bash
# SQLite数据库
python main.py --db sqlite:///path/to/database.db

# MySQL数据库
python main.py --db "mysql+pymysql://user:password@localhost:3306/database"

# PostgreSQL数据库
python main.py --db "postgresql://user:password@localhost:5432/database"
```

### 3. ai生成md

```bash
# 回到上级目录
cd ..

# 运行txt_to_md.py
python txt_to_md.py
```

### 4. 生成html

```bash
# 运行md_to_ppt.py
python md_to_ppt.py database_report.md
```