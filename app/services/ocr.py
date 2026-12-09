import base64
import json
import re
from openai import OpenAI
from ..config import MODEL_API_KEY, MODEL_API_BASE, VISION_MODEL

client = OpenAI(api_key=MODEL_API_KEY, base_url=MODEL_API_BASE)

PROMPT = """你是一道错题的录入员。请识别图片中的题目，只输出 JSON，不要输出任何其他文字：
{
  "subject": "科目（高等数学/英语/计算机网络/政治/其他 之一）",
  "content": "完整题干",
  "options": {"A": "选项内容", "B": "..."},
  "answer": "正确答案（如果图片里有）；没有就填空字符串",
  "analysis": "图片里的解析，没有就填空字符串",
  "knowledge_point": "你判断的知识点，不超过15字"
}
如果是非选择题，options 输出 null。数学公式用 LaTeX 原样保留。"""

def parse_json(text: str) -> dict:
    """从模型输出里提取 JSON（容忍它多说话、加代码块）"""
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError(f"模型没有返回 JSON：{text[:200]}")
    return json.loads(match.group(0))

def recognize_question(image_bytes: bytes, filename: str) -> dict:
    b64 = base64.b64encode(image_bytes).decode()
    suffix = filename.rsplit(".", 1)[-1].lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(suffix, "image/jpeg")
    resp = client.chat.completions.create(
        model=VISION_MODEL,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
            ],
        }],
        temperature=0,
    )
    data = parse_json(resp.choices[0].message.content)
    data["source"] = "image"
    return data