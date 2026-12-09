"""把 data/knowledge 下的 md 文件切块、算向量、入库。重复执行会清空旧数据重导。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import SessionLocal, init_db
from app.models import Chunk
from app.services.rag import split_text, embed

def main():
    init_db()
    db = SessionLocal()
    db.query(Chunk).delete()
    files = list(Path("data/knowledge").glob("*.md"))
    for f in files:
        blocks = split_text(f.read_text(encoding="utf-8"))
        vectors = embed(blocks)
        for block, vec in zip(blocks, vectors):
            db.add(Chunk(content=block, embedding=vec))
        print(f"{f.name}：导入 {len(blocks)} 个切片")
    db.commit()
    print(f"完成，共 {db.query(Chunk).count()} 个切片")

if __name__ == "__main__":
    main()