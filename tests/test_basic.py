import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app
from app.services.practice import new_mastery

client = TestClient(app)

def test_health():
    assert client.get("/api/health").status_code == 200

def test_question_crud():
    resp = client.post("/api/questions", json={
        "subject": "高等数学", "content": "测试题：lim x→0 sinx/x = ?",
        "answer": "1", "knowledge_point": "重要极限"})
    assert resp.status_code == 200
    qid = resp.json()["id"]
    assert client.get(f"/api/questions/{qid}").json()["answer"] == "1"
    assert any(q["id"] == qid for q in client.get("/api/questions").json())

def test_mastery_rules():
    assert new_mastery(50, 90) == 70   # 高分 +20
    assert new_mastery(50, 65) == 60   # 中等 +10
    assert new_mastery(50, 30) == 40   # 低分 -10
    assert new_mastery(95, 100) == 100 # 不超过 100
    assert new_mastery(5, 0) == 0      # 不低于 0