"""
校园信息查询 Agent — FastAPI 入口
===================================
v0.4 — RAG + ReAct 后端，新增网页聊天入口；运行时模型为智谱 GLM-4-flash。

运行方式（在项目根目录下）：
    python -m uvicorn main:app --host 127.0.0.1 --port 8000
"""

from __future__ import annotations
from db import get_stats, add_schedule
from agent import agent_query
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os

app = FastAPI(title="校园信息查询 Agent", version="0.4.0")

# 静态资源目录（视频教程等），如 /static/tutorial.mp4
_STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(_STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def home():
    """网页聊天入口（同一套 FastAPI 服务，无需额外前端进程）。"""
    return FileResponse(os.path.join(_STATIC_DIR, "chat.html"))


@app.on_event("startup")
async def startup():
    """应用启动时确保知识库已加载"""
    s = get_stats()
    print(f"[startup] 知识库状态: {s['doc_count']} 文档, {s['vocab_size']} 词")


# ---------- 请求体 ----------
class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str] = []


# ---------- 端点 ----------
@app.get("/api/health")
async def health():
    s = get_stats()
    return {
        "status": "ok", "version": "0.4.0",
        "kb_docs": s["doc_count"],
        "kb_tokens": s["vocab_size"],
    }


@app.post("/api/query", response_model=QueryResponse)
def query(req: QueryRequest):
    # 注意：这里用普通 def（非 async def），FastAPI 会把它放进线程池执行，
    # 避免 agent_query 的同步阻塞调用卡住事件循环导致并发请求排队。
    # Step 0: 输入校验
    question = req.question.strip()
    if not question:
        return QueryResponse(answer="请输入有效的问题。", sources=[])
    if len(question) > 500:
        return QueryResponse(answer="问题太长了，请简化后再问。", sources=[])

    # Step 1: 交给 ReAct Agent 处理（自主多轮检索 + 生成）
    try:
        answer, sources = agent_query(question)
    except RuntimeError as e:
        # 最典型的情况是部署者还没有配置 GLM_API_KEY
        return QueryResponse(answer=str(e), sources=[])

    # Step 2: 返回回答 + 来源
    return QueryResponse(
        answer=answer,
        sources=sources,
    )


@app.post("/api/upload-schedule")
async def upload_schedule(file: UploadFile = File(...)):
    """接收学生课表 docx，解析并按班级去重入库"""
    import tempfile
    import shutil

    if not file.filename.endswith(".docx"):
        return {"success": False, "message": "请上传 .docx 格式的课表文件。"}

    # 保存临时文件
    tmp_path = os.path.join(tempfile.gettempdir(), f"schedule_{file.filename}")
    with open(tmp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # 解析
    try:
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "scripts"))
        from parse_schedule import parse_schedule_file
        data = parse_schedule_file(tmp_path)
    except Exception as e:
        return {"success": False, "message": f"课表解析失败：{str(e)[:100]}"}
    finally:
        os.remove(tmp_path)

    if not data["courses"]:
        return {"success": False, "message": "未从课表中解析出课程信息，请确认文件是标准的学生课表。"}

    # 入库（按班级去重）
    message = add_schedule(data["student"], data["courses"])
    privacy_note = "说明：仅提取课程与任课老师信息用于查询，不存储个人姓名。"
    return {
        "success": True,
        "message": message + " " + privacy_note,
        "student": data["student"],
        "course_count": len(data["courses"]),
        "teachers": data["teachers"],
    }
