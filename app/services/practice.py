import json
import re
from openai import OpenAI
from ..config import MODEL_API_KEY, MODEL_API_BASE, CHAT_MODEL

client = OpenAI(api_key=MODEL_API_KEY, base_url=MODEL_API_BASE)

def parse_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text.strip(), re.S)
    if not match:
        raise ValueError(f"模型未返回 JSON：{text[:200]}")
    return json.loads(match.group(0))

def generate_similar(question_content: str, answer: str, knowledge_point: str) -> dict:
    """根据原错题出一道同知识点、不同数字/情境的新题"""
    prompt = f"""你是出题老师。根据下面的原错题，出一道考查相同知识点的新题。
【原题】{question_content}
【原题答案】{answer}
【知识点】{knowledge_point or "未标注"}
要求：换数字或情境，难度相当，不能只是换个说法。
只输出 JSON：{{"question": "新题题干（含选项，如果有）", "answer": "新题答案", "analysis": "新题解析"}}"""
    resp = client.chat.completions.create(
        model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.7)
    return parse_json(resp.choices[0].message.content)

def grade(original_content: str, practice_question: str, standard_answer: str, user_answer: str) -> dict:
    """判卷：给分 + 点评 + 指出薄弱点"""
    prompt = f"""你是严格的判卷老师。
【学生原本做错的题】{original_content}
【本次练习的新题】{practice_question}
【新题标准答案】{standard_answer}
【学生的作答】{user_answer}
请判分并点评。只输出 JSON：
{{"score": 0到100的阿拉伯数字, "feedback": "200字以内点评：哪里对哪里错", "weak_point": "一句话指出薄弱知识点"}}"""
    resp = client.chat.completions.create(
        model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}], temperature=0)
    return parse_json(resp.choices[0].message.content)

def new_mastery(old: float, score: float) -> float:
    """掌握度更新规则：简单、可解释、面试能讲清"""
    delta = 20 if score >= 80 else (10 if score >= 60 else -10)
    return max(0, min(100, old + delta))
