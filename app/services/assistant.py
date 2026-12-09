import json
from openai import OpenAI
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from datetime import date
from ..config import MODEL_API_KEY, MODEL_API_BASE, CHAT_MODEL
from ..models import Question, ReviewPlan

client = OpenAI(api_key=MODEL_API_KEY, base_url=MODEL_API_BASE)

# ---- 第一步：定义工具真正干活的函数（只读，安全） ----
def count_questions(db: Session, subject: str = "") -> str:
    stmt = select(func.count(Question.id))
    if subject:
        stmt = stmt.where(Question.subject == subject)
    return f"{'全部' if not subject else subject}错题共 {db.scalar(stmt)} 道"

def get_today_review(db: Session) -> str:
    stmt = select(ReviewPlan, Question).join(Question, ReviewPlan.question_id == Question.id).where(
        ReviewPlan.done == False, ReviewPlan.due_date <= date.today())
    rows = db.execute(stmt).all()
    if not rows:
        return "今天没有到期复习的题"
    return "今天该复习：\n" + "\n".join(f"- #{q.id}【{q.subject}】{q.content[:40]}" for _, q in rows)

def weakest_points(db: Session) -> str:
    qs = db.scalars(select(Question).order_by(Question.mastery).limit(3)).all()
    if not qs:
        return "错题本还是空的"
    return "掌握度最低的 3 道题：\n" + "\n".join(f"- #{q.id} {q.knowledge_point or '未标注'}（{q.mastery:.0f}%）" for q in qs)

# ---- 第二步：把工具描述给大模型看（JSON Schema 格式） ----
TOOLS = [
    {"type": "function", "function": {
        "name": "count_questions",
        "description": "统计错题数量，可按科目筛选",
        "parameters": {"type": "object", "properties": {
            "subject": {"type": "string", "description": "科目名，留空统计全部"}}}}},
    {"type": "function", "function": {
        "name": "get_today_review",
        "description": "查询今天到期该复习的错题",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "weakest_points",
        "description": "找出掌握度最低、最薄弱的错题",
        "parameters": {"type": "object", "properties": {}}}},
]

def run(db: Session, user_message: str) -> str:
    """Agent 主循环：模型说要调工具→执行→把结果喂回去→再生成，最多 3 轮"""
    messages = [
        {"role": "system", "content": "你是备考学习助手，用工具查询真实数据后回答，不要编造数字。"},
        {"role": "user", "content": user_message},
    ]
    for _ in range(3):
        resp = client.chat.completions.create(
            model=CHAT_MODEL, messages=messages, tools=TOOLS, tool_choice="auto")
        msg = resp.choices[0].message
        if not msg.tool_calls:  # 模型决定不再调工具，直接回答
            return msg.content
        messages.append(msg)
        for call in msg.tool_calls:
            name = call.function.name
            args = json.loads(call.function.arguments or "{}")
            if name == "count_questions":
                result = count_questions(db, args.get("subject", ""))
            elif name == "get_today_review":
                result = get_today_review(db)
            else:
                result = weakest_points(db)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "（助手思考轮次过多，请换个问法）"