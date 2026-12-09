from openai import OpenAI
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..config import MODEL_API_KEY, MODEL_API_BASE, CHAT_MODEL, EMBEDDING_MODEL
from ..models import Chunk

client = OpenAI(api_key=MODEL_API_KEY, base_url=MODEL_API_BASE)

def embed(texts: list[str]) -> list[list[float]]:
    resp = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in resp.data]

def split_text(text: str) -> list[str]:
    """按标题/空行切块，每块尽量是一个完整知识点"""
    blocks = []
    current = ""
    for line in text.splitlines():
        if line.startswith("#") and current.strip():
            blocks.append(current.strip())
            current = ""
        current += line + "\n"
    if current.strip():
        blocks.append(current.strip())
    return [b for b in blocks if len(b) > 10]

def search(db: Session, query: str, top_k: int = 3) -> list[str]:
    """语义检索：找和 query 最像的 top_k 个知识点切片"""
    query_vec = embed([query])[0]
    stmt = select(Chunk).order_by(Chunk.embedding.cosine_distance(query_vec)).limit(top_k)
    return [c.content for c in db.scalars(stmt).all()]

def explain(question_content: str, knowledge_chunks: list[str], user_message: str) -> str:
    """结合错题+检索到的知识点，生成讲解"""
    knowledge = "\n\n".join(knowledge_chunks) if knowledge_chunks else "（未检索到相关资料）"
    prompt = f"""你是一位耐心的备考辅导老师。
【错题】{question_content}
【教材相关知识点】{knowledge}
【学生的问题】{user_message}
要求：先直接回答学生的问题，再结合上面的知识点讲透原理，最后给一个记忆技巧。不要编造知识点里没有的公式。"""
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return resp.choices[0].message.content