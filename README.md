# AI 备考搭子

一个集错题管理、错题识别、RAG 讲解、相似题练习、自动判卷和复习规划于一体的 AI 学习项目。

项目采用 FastAPI 提供后端接口，Streamlit 提供交互页面，PostgreSQL + pgvector 保存业务数据与知识向量，并接入 OpenAI 兼容接口完成错题识别、内容生成和工具调用。

## 核心功能

- **错题录入**：支持手动录入，以及上传错题图片后通过视觉模型识别。
- **错题管理**：按照科目筛选、关键词搜索，记录答案、解析、知识点和掌握度。
- **RAG 错题讲解**：检索相关知识点，结合检索结果回答用户对错题的追问，并展示参考资料。
- **举一反三**：根据原错题生成相似题，提交答案后自动判卷并给出反馈。
- **掌握度更新**：根据练习得分，按照确定性规则更新错题掌握度。
- **复习规划**：根据遗忘曲线创建复习计划，并通过 APScheduler 定时生成复习提醒。
- **学习报告**：展示错题数量、平均掌握度、练习次数、成绩趋势和知识点正确率。
- **只读学习助手**：通过 Tool Calling 查询错题数量、今日复习任务和薄弱知识点，不执行写入操作。

## 技术栈

| 类型 | 技术 |
|---|---|
| 开发语言 | Python 3.12 |
| 后端框架 | FastAPI、Uvicorn |
| 前端页面 | Streamlit |
| 数据库 | PostgreSQL 16、SQLAlchemy |
| 向量检索 | pgvector |
| 模型接口 | OpenAI 兼容接口 |
| 定时任务 | APScheduler |
| 容器化 | Docker Compose |
| 测试 | pytest |

## 项目结构

```text
ai_study_buddy/
├── app/
│   ├── main.py                 # FastAPI 接口与定时任务
│   ├── config.py               # 环境变量读取
│   ├── db.py                   # 数据库连接与初始化
│   ├── models.py               # 数据表定义
│   └── services/
│       ├── ocr.py              # 错题图片识别
│       ├── rag.py              # 知识切片、向量检索与讲解
│       ├── practice.py         # 相似题生成、判卷与掌握度规则
│       ├── review.py           # 复习计划
│       └── assistant.py        # 只读 Tool Calling 学习助手
├── frontend/
│   └── app.py                  # Streamlit 七个功能页面
├── scripts/
│   └── load_knowledge.py       # 知识文档切块、向量化与入库
├── data/
│   ├── knowledge/              # 高数、英语、计算机网络知识文档
│   └── test_images/            # 错题识别测试图片
├── tests/
│   └── test_basic.py           # 健康检查、错题接口与掌握度规则测试
├── .env.example                # 环境变量模板，不含真实密钥
├── .gitignore
├── docker-compose.yml
├── requirements.txt
└── README.md
