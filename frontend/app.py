import streamlit as st
import requests
from pathlib import Path
import json as json_lib

API = "http://localhost:8001"
st.set_page_config(page_title="AI 备考搭子", page_icon="📚", layout="wide")
st.title("📚 AI 备考搭子")

tab_input, tab_list, tab_chat, tab_practice, tab_review, tab_report, tab_assistant = st.tabs(["📥 录入错题", "📚 错题本", "💬 错题讲解", "✍️ 举一反三", "⏰ 今日复习", "📊 学习报告", "🤖 学习助手"])

with tab_input:
    st.subheader("方式一：上传错题照片自动识别")
    uploaded = st.file_uploader("选择错题图片", type=["png", "jpg", "jpeg", "webp"])
    if uploaded and st.button("开始识别"):
        with st.spinner("识别中，约 10~30 秒..."):
            resp = requests.post(f"{API}/api/ocr", files={"file": (uploaded.name, uploaded.getvalue())})
        if resp.status_code == 200:
            st.session_state["ocr_result"] = resp.json()
            st.success("识别完成，请核对下方内容后保存")
        else:
            st.error(resp.text)

    if "ocr_result" in st.session_state:
        r = st.session_state["ocr_result"]
        st.json(r)
        st.write("识别有误？直接在下方手动表单里修改后保存即可。")
        if st.button("识别无误，直接入库"):
            resp = requests.post(f"{API}/api/questions", json=r)
            if resp.status_code == 200:
                st.success(f"已入库，错题编号 {resp.json()['id']}")
                del st.session_state["ocr_result"]
            else:
                st.error(resp.text)
    st.divider()
    st.subheader("方式二：手动录入")
    with st.form("input_form"):
        subject = st.selectbox("科目", ["高等数学", "英语", "计算机网络", "政治", "其他"])
        content = st.text_area("题干*", height=120)
        options_text = st.text_area("选项（每行一个，格式 A.内容，可留空）", height=100)
        answer = st.text_input("正确答案*")
        analysis = st.text_area("解析（可留空）", height=80)
        kp = st.text_input("知识点，如：极限的等价无穷小")
        submitted = st.form_submit_button("保存错题")
    if submitted:
        if not content or not answer:
            st.error("题干和正确答案必填")
        else:
            options = {}
            for line in options_text.splitlines():
                if "." in line:
                    k, v = line.split(".", 1)
                    options[k.strip()] = v.strip()
            resp = requests.post(f"{API}/api/questions", json={
                "subject": subject, "content": content,
                "options": options or None, "answer": answer,
                "analysis": analysis, "knowledge_point": kp,
            })
            if resp.status_code == 200:
                st.success(f"保存成功，错题编号 {resp.json()['id']}")
            else:
                st.error(resp.text)

with tab_list:
    st.subheader("我的错题本")
    col1, col2 = st.columns(2)
    f_subject = col1.selectbox("按科目筛选", ["", "高等数学", "英语", "计算机网络", "政治", "其他"])
    f_keyword = col2.text_input("关键词搜索")
    if st.button("查询"):
        st.session_state["refresh"] = True
    resp = requests.get(f"{API}/api/questions", params={"subject": f_subject, "keyword": f_keyword})
    questions = resp.json()
    st.write(f"共 {len(questions)} 道错题")
    for q in questions:
        with st.expander(f"#{q['id']} 【{q['subject']}】{q['content'][:40]}..."):
            st.write("**题干**：", q["content"])
            if q["options"]:
                for k, v in q["options"].items():
                    st.write(f"{k}. {v}")
            st.write("**答案**：", q["answer"])
            if q["analysis"]:
                st.write("**解析**：", q["analysis"])
            st.write(f"**知识点**：{q['knowledge_point']}　**掌握度**：{q['mastery']:.0f}%")
with tab_chat:
    st.subheader("对错题追问，AI 结合教材讲解")
    questions = requests.get(f"{API}/api/questions").json()
    if not questions:
        st.info("先去录入几道错题吧")
    else:
        options = {f"#{q['id']} {q['content'][:30]}...": q["id"] for q in questions}
        selected = st.selectbox("选择错题", list(options))
        qid = options[selected]
        if "chat_history" not in st.session_state:
            st.session_state["chat_history"] = []
        for msg in st.session_state["chat_history"]:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
        user_msg = st.chat_input("例如：这题为什么选 B？等价无穷小为什么不能直接换？")
        if user_msg:
            st.session_state["chat_history"].append({"role": "user", "content": user_msg})
            with st.spinner("思考中..."):
                resp = requests.post(f"{API}/api/chat", json={"question_id": qid, "message": user_msg})
            if resp.status_code == 200:
                data = resp.json()
                st.session_state["chat_history"].append({"role": "assistant", "content": data["answer"]})
                with st.expander("查看本次检索到的知识点（RAG 的证据）"):
                    for c in data["references"]:
                        st.write(c)
                        st.divider()
            else:
                st.error(resp.text)
            st.rerun() 

with tab_practice:
    st.subheader("AI 出相似题，做完自动判卷")
    questions = requests.get(f"{API}/api/questions").json()
    if not questions:
        st.info("先去录入几道错题吧")
    else:
        options = {f"#{q['id']} {q['content'][:30]}...": q["id"] for q in questions}
        selected = st.selectbox("选择要练习的错题", list(options), key="practice_select")
        qid = options[selected]
        if st.button("🎲 出相似题"):
            with st.spinner("出题中..."):
                resp = requests.post(f"{API}/api/practice", json={"question_id": qid})
            if resp.status_code == 200:
                st.session_state["practice"] = resp.json()
                st.session_state["practice_qid"] = qid
            else:
                st.error(resp.text)
        if "practice" in st.session_state and st.session_state.get("practice_qid") == qid:
            p = st.session_state["practice"]
            st.write("**新题**：", p["question"])
            user_answer = st.text_area("写下你的答案", height=120)
            if st.button("提交判卷"):
                if not user_answer.strip():
                    st.error("先写答案再提交")
                else:
                    with st.spinner("判卷中..."):
                        resp = requests.post(f"{API}/api/grade", json={
                            "question_id": qid, "practice_question": p["question"],
                            "standard_answer": p["answer"], "user_answer": user_answer,
                        })
                    if resp.status_code == 200:
                        r = resp.json()
                        st.metric("得分", f"{r['score']:.0f} 分")
                        st.write("**点评**：", r["feedback"])
                        st.write("**新掌握度**：", f"{r['new_mastery']:.0f}%")
                        with st.expander("查看标准答案与解析"):
                            st.write(p["answer"])
                            st.write(p["analysis"])
                        st.success("已生成该题的复习计划，明天起到点会出现在「今日复习」")
                        del st.session_state["practice"]
                    else:
                        st.error(resp.text)

with tab_review:
    st.subheader("⏰ 今日复习（按遗忘曲线自动安排）")
    digest_file = Path("data/review_digest.json")
    if digest_file.exists():
        st.info(json_lib.loads(digest_file.read_text(encoding="utf-8"))["message"])
    items = requests.get(f"{API}/api/review/today").json()
    if not items:
        st.success("今天没有到期复习的题，去练几道新题吧！")
    for item in items:
        with st.expander(f"第{item['stage']+1}轮复习 【{item['subject']}】{item['content'][:40]}...（掌握度 {item['mastery']:.0f}%）"):
            st.write("**题干**：", item["content"])
            if st.checkbox("显示答案", key=f"show_{item['plan_id']}"):
                st.write("**答案**：", item["answer"])
                st.write("**解析**：", item["analysis"])
            if st.button("✅ 我复习完了", key=f"done_{item['plan_id']}"):
                requests.post(f"{API}/api/review/{item['plan_id']}/done")
                st.rerun()

with tab_report:
    st.subheader("📊 学习报告")
    s = requests.get(f"{API}/api/stats/summary").json()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("错题总数", s["total_questions"])
    c2.metric("平均掌握度", f"{s['avg_mastery']}%")
    c3.metric("练习次数", s["practice_count"])
    c4.metric("练习平均分", s["avg_score"])
    if s["score_trend"]:
        import pandas as pd
        st.write("**练习得分趋势**")
        st.line_chart(pd.DataFrame(s["score_trend"]).set_index("index"))
        st.write("**各知识点平均得分（越低越薄弱，排在越上面）**")
        import altair as alt
        kp_df = pd.DataFrame(s["kp_accuracy"])
        bars = alt.Chart(kp_df).mark_bar(color="#4C78A8").encode(
            x=alt.X("avg:Q", title="平均得分", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("kp:N", title=None, sort="x", axis=alt.Axis(labelLimit=0)),
        )
        labels = bars.mark_text(align="left", dx=4, color="#333333").encode(text="avg:Q")
        st.altair_chart(bars + labels, use_container_width=True)
    else:
        st.info("还没有练习记录，先去「举一反三」练几题")

with tab_assistant:
    st.subheader("🤖 学习助手（它自己决定调用什么工具）")
    st.caption("试试问：我有几道高数错题？/ 今天该复习什么？/ 我最薄弱的是哪些题？")
    msg = st.chat_input("问点什么...", key="assistant_input")
    if msg:
        with st.spinner("助手思考中..."):
            resp = requests.post(f"{API}/api/assistant", json={"message": msg})
        if resp.status_code == 200:
            st.write(resp.json()["answer"])
        else:
            st.error(resp.text)