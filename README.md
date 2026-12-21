# 校园信息问答 Agent（郑州大学北校区）

基于 RAG + ReAct 的校园信息问答系统：用自然语言询问校历、校医院、图书馆、食堂、快递点等信息，系统检索校内文档、按需调用工具并返回带来源的回答。

**实现说明**：代码由 DeepSeek 编程助手生成；我负责需求、方案、测试与迭代。运行时大模型为智谱 GLM-4-flash（免费额度），不是 DeepSeek。API Key 优先读取 `GLM_API_KEY`，同时兼容早期遗留命名 `DEEPSEEK_API_KEY`；两者填的都是智谱 Key。

## 当前状态

- 后端：FastAPI，本地知识库检索 + ReAct 工具调用
- Web 聊天入口：后端启动后访问 `http://localhost:8000/`
- 客户端：Android 内测版（Kivy），支持上传课表
- 原线上演示实例已于 2026-11-07 下线
- Android 内测包：[GitHub Releases](https://github.com/matcha-ice-cream/campus-agent/releases/latest)
- 内测包需要配合运行中的后端使用；本地启动方法见下文

## 功能

- 校园信息问答：校历、校医院、图书馆、快递点、食堂等
- 时间感知：涉及“现在/今天/假期”的问题先获取当前日期，再检索对应当前适用的文档
- 课表上传：解析学生课表，提取课程与任课教师，按班级去重入库
- 回答溯源：附带来源文档和信息更新时间
- 降级：知识库没有结果时提示未收录，再按规则转网络搜索

## 技术栈

| 组件 | 用途 |
|---|---|
| Python / FastAPI | 后端服务与接口 |
| 智谱 GLM-4-flash | ReAct 循环中的大模型推理（OpenAI 兼容接口） |
| 中文分词 + TF-IDF | 项目内置的检索引擎，不依赖外部向量数据库 |
| python-docx | 解析课表 docx |
| Kivy | Android 客户端 |
| Docker / Docker Compose | 自部署运行环境 |
| GitHub Actions | 手动触发构建 APK（workflow_dispatch） |

## 目录

```text
campus_agent/
├── main.py              # FastAPI 入口：/api/query、/api/health、/api/upload-schedule
├── agent.py             # ReAct 核心：TIME / SEARCH / WEB_SEARCH
├── db.py                # 知识库检索、课表入库（按班级去重）
├── static/chat.html     # 网页聊天入口
├── android/chat_app.py  # Android 客户端
├── data/                # 知识库文档
└── scripts/
    ├── import_docs.py   # 导入文档并生成索引
    └── parse_schedule.py # 解析课表 docx
```

## Docker 运行（推荐自部署）

需要安装 Docker Desktop 或 Docker Engine。

```bash
cp .env.example .env
# 编辑 .env，把 GLM_API_KEY 换成自己的智谱开放平台 Key
docker compose up --build
```

启动后打开 <http://localhost:8000/> 即可使用网页聊天入口。首次构建会自动导入 `data/` 知识库。

停止服务：

```bash
docker compose down
```

## 不用 Docker 的本地运行

```bash
pip install -r requirements.txt
export GLM_API_KEY="你的智谱 GLM API Key"   # Linux/macOS；Windows 使用 setx
# 旧变量名 DEEPSEEK_API_KEY 仍兼容，建议新部署使用 GLM_API_KEY
python scripts/import_docs.py
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

启动后访问 <http://localhost:8000/>。也可以直接看 API 文档：<http://localhost:8000/docs>。

测试：

```bash
curl -X POST http://127.0.0.1:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "校医院口腔科什么时候开放？"}'
```

返回包含 `answer` 与 `sources`。学生课表通过 `/api/upload-schedule` 上传。

## 隐私说明

课表上传只提取班级、课程与任课教师信息，不保存原始 docx，不保留学生姓名等个人字段。上传成功后会在响应中提示。

## 已知限制

- 原线上演示服务已下线；仓库中的 Android 内测包是历史构建，不能直接连接已释放的服务器。要实际使用客户端，需要先部署后端，并把客户端中的服务地址指向新地址后重新打包。
- 尚未实现查询缓存、多轮对话记忆和本地 Ollama 模型。
- API Key 只能通过环境变量配置，不能写进代码仓库。

## 开发记录

- 代码实现：DeepSeek 编程助手
- 运行时模型：智谱 GLM-4-flash（免费额度）
- 需求、方案、测试与迭代：吴冠辉

## 许可

本项目采用 [PolyForm Noncommercial License 1.0.0](LICENSE)。

允许个人、学习、研究、公益等非商业用途的使用、修改和自部署；商业用途不在授权范围内，须另行取得书面授权。商业授权请联系：1304821679@qq.com。
