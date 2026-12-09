from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..models import ReviewPlan

INTERVALS = [1, 3, 7, 15]  # 遗忘曲线：第 1/3/7/15 天各复习一次

def create_review_plans(db: Session, question_id: int):
    """一次练习后，重置该题的复习计划（未完成的旧计划作废）"""
    old = db.scalars(select(ReviewPlan).where(
        ReviewPlan.question_id == question_id, ReviewPlan.done == False)).all()
    for plan in old:
        db.delete(plan)
    today = date.today()
    for stage, days in enumerate(INTERVALS):
        db.add(ReviewPlan(question_id=question_id, due_date=today + timedelta(days=days), stage=stage))
    db.commit()