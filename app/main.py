from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from .db import init_db, get_db
from .models import Question, Chunk, PracticeRecord, ReviewPlan
from fastapi import UploadFile, File
from .services.ocr import recognize_question
from .services.rag import search, explain
from .services.practice import generate_similar, grade, new_mastery
from .services.review import create_review_plans
from datetime import date, datetime
from apscheduler.schedulers.background import BackgroundScheduler
import json as json_lib
from pathlib import Path
from .db import SessionLocal
from sqlalchemy import func

app = FastAPI(title="AI 备考搭子")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/api/health")
def health():
    return {"status": "ok"}

class QuestionIn(BaseModel):
    subject: str
    content: str
    options: dict | None = None
    answer: str
    analysis: str = ""
    knowledge_point: str = ""
    source: str = "manual"

def question_dict(q: Question) -> dict:
    return {
        "id": q.id, "subject": q.subject, "content": q.content,
        "options": q.options, "answer": q.answer, "analysis": q.analysis,
        "knowledge_point": q.knowledge_point, "mastery": q.mastery,
        "created_at": str(q.created_at),
    }

@app.post("/api/questions")
def create_question(data: QuestionIn, db: Session = Depends(get_db)):
    q = Question(**data.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return question_dict(q)

@app.get("/api/questions")
def list_questions(subject: str = "", keyword: str = "", db: Session = Depends(get_db)):
    stmt = select(Question).order_by(Question.id.desc())
    if subject:
        stmt = stmt.where(Question.subject == subject)
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(or_(Question.content.like(like), Question.knowledge_point.like(like)))
    return [question_dict(q) for q in db.scalars(stmt).all()]

@app.get("/api/questions/{qid}")
def get_question(qid: int, db: Session = Depends(get_db)):
    q = db.get(Question, qid)
    if not q:
        raise HTTPException(404, "错题不存在")
    return question_dict(q)

@app.post("/api/ocr")
async def ocr(file: UploadFile = File(...)):
    image_bytes = await file.read()
    if len(image_bytes) > 10 * 1024 * 1024:
        raise HTTPException(400, "图片不能超过 10MB")
    try:
        return recognize_question(image_bytes, file.filename)
    except Exception as e:
        raise HTTPException(500, f"识别失败：{e}")

class ChatIn(BaseModel):
    question_id: int
    message: str

@app.post("/api/chat")
def chat(data: ChatIn, db: Session = Depends(get_db)):
    q = db.get(Question, data.question_id)
    if not q:
        raise HTTPException(404, "错题不存在")
    chunks = search(db, q.content + " " + data.message)
    answer = explain(q.content, chunks, data.message)
    return {"answer": answer, "references": chunks}

class PracticeIn(BaseModel):
    question_id: int

@app.post("/api/practice")
def make_practice(data: PracticeIn, db: Session = Depends(get_db)):
    q = db.get(Question, data.question_id)
    if not q:
        raise HTTPException(404, "错题不存在")
    try:
        result = generate_similar(q.content, q.answer, q.knowledge_point)
    except Exception as e:
        raise HTTPException(500, f"出题失败：{e}")
    return result

class GradeIn(BaseModel):
    question_id: int
    practice_question: str
    standard_answer: str
    user_answer: str

@app.post("/api/grade")
def grade_practice(data: GradeIn, db: Session = Depends(get_db)):
    q = db.get(Question, data.question_id)
    if not q:
        raise HTTPException(404, "错题不存在")
    try:
        result = grade(q.content, data.practice_question, data.standard_answer, data.user_answer)
    except Exception as e:
        raise HTTPException(500, f"判卷失败：{e}")
    score = float(result["score"])
    # 1. 保存练习记录
    record = PracticeRecord(
        question_id=q.id, practice_question=data.practice_question,
        user_answer=data.user_answer, score=score,
        feedback=result["feedback"] + "｜薄弱点：" + result.get("weak_point", ""),
    )
    db.add(record)
    # 2. 更新掌握度
    q.mastery = new_mastery(q.mastery, score)
    db.commit()
    # 3. 生成复习计划
    create_review_plans(db, q.id)
    result["new_mastery"] = q.mastery
    return result

@app.get("/api/review/today")
def review_today(db: Session = Depends(get_db)):
    stmt = select(ReviewPlan, Question).join(Question, ReviewPlan.question_id == Question.id).where(
        ReviewPlan.done == False, ReviewPlan.due_date <= date.today()
    ).order_by(ReviewPlan.due_date)
    rows = db.execute(stmt).all()
    return [{
        "plan_id": plan.id, "question_id": q.id, "stage": plan.stage,
        "due_date": str(plan.due_date), "subject": q.subject,
        "content": q.content, "answer": q.answer, "analysis": q.analysis,
        "mastery": q.mastery,
    } for plan, q in rows]

@app.post("/api/review/{plan_id}/done")
def review_done(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(ReviewPlan, plan_id)
    if not plan:
        raise HTTPException(404, "计划不存在")
    plan.done = True
    plan.done_at = datetime.now()
    db.commit()
    return {"status": "ok"}

def daily_review_digest():
    """每天 8:00 自动执行：统计今日该复习的题，写成摘要文件"""
    db = SessionLocal()
    try:
        count = db.query(ReviewPlan).filter(
            ReviewPlan.done == False, ReviewPlan.due_date <= date.today()).count()
        digest = {"date": str(date.today()), "due_count": count,
                  "message": f"小助手提醒：今天有 {count} 道错题到期复习"}
        Path("data").mkdir(exist_ok=True)
        Path("data/review_digest.json").write_text(
            json_lib.dumps(digest, ensure_ascii=False), encoding="utf-8")
        print(f"[定时任务] {digest['message']}")
    finally:
        db.close()

scheduler = BackgroundScheduler()
scheduler.add_job(daily_review_digest, "cron", hour=8, minute=0)
scheduler.start()

@app.get("/api/stats/summary")
def stats(db: Session = Depends(get_db)):
    total = db.query(Question).count()
    avg_mastery = db.query(func.avg(Question.mastery)).scalar() or 0
    records = db.query(PracticeRecord).order_by(PracticeRecord.id).all()
    # 按知识点统计正确率
    kp_stats = {}
    for r in records:
        q = db.get(Question, r.question_id)
        kp = q.knowledge_point or "未标注"
        kp_stats.setdefault(kp, []).append(r.score)
    return {
        "total_questions": total,
        "avg_mastery": round(avg_mastery, 1),
        "practice_count": len(records),
        "avg_score": round(sum(r.score for r in records) / len(records), 1) if records else 0,
        "score_trend": [{"index": i + 1, "score": r.score} for i, r in enumerate(records)],
        "kp_accuracy": [{"kp": k, "avg": round(sum(v) / len(v), 1)} for k, v in kp_stats.items()],
    }
from .services.assistant import run as assistant_run

class AssistantIn(BaseModel):
    message: str

@app.post("/api/assistant")
def assistant(data: AssistantIn, db: Session = Depends(get_db)):
    try:
        return {"answer": assistant_run(db, data.message)}
    except Exception as e:
        raise HTTPException(500, f"助手出错：{e}")