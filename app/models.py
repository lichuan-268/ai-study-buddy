from datetime import datetime, date
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, Date, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from .db import Base
from .config import EMBEDDING_DIM

class Question(Base):
    """错题表：一道错题一行"""
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(50))          # 科目：高数/英语/计算机...
    content: Mapped[str] = mapped_column(Text)                # 题干
    options: Mapped[dict | None] = mapped_column(JSON)        # 选项 {"A":"...","B":"..."}，可为空
    answer: Mapped[str] = mapped_column(Text)                 # 正确答案
    analysis: Mapped[str] = mapped_column(Text, default="")   # 解析
    knowledge_point: Mapped[str] = mapped_column(String(100), default="")  # 知识点
    source: Mapped[str] = mapped_column(String(20), default="manual")      # manual/image
    mastery: Mapped[float] = mapped_column(Float, default=0)  # 掌握度 0~100
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

class PracticeRecord(Base):
    """练习记录表：每做一次举一反三练习记一行，question_id 关联错题"""
    __tablename__ = "practice_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    practice_question: Mapped[str] = mapped_column(Text)  # AI 出的相似题
    user_answer: Mapped[str] = mapped_column(Text)        # 你的作答
    score: Mapped[float] = mapped_column(Float)           # 得分 0~100
    feedback: Mapped[str] = mapped_column(Text)           # AI 点评
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

class ReviewPlan(Base):
    """复习计划表：到哪天该复习哪道题"""
    __tablename__ = "review_plans"
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"))
    due_date: Mapped[date] = mapped_column(Date)          # 该复习的日期
    stage: Mapped[int] = mapped_column(Integer)           # 第几轮（0~3）
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    done_at: Mapped[datetime | None] = mapped_column(DateTime)

class Chunk(Base):
    """知识点切片表：RAG 用，阶段 3 才会用到，先建好"""
    __tablename__ = "chunks"
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list] = mapped_column(Vector(EMBEDDING_DIM))