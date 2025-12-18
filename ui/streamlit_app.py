from __future__ import annotations
import os
import requests
import pandas as pd
import streamlit as st

API_URL = os.getenv("API_URL", "http://api:8000")

st.set_page_config(page_title="MailLens", layout="wide")

st.title("MailLens — интеллектуальная категоризация писем (MVP)")

with st.sidebar:
    st.header("Настройки")
    top_n = st.number_input("Top-N", min_value=1, max_value=20, value=5, step=1)
    threshold = st.slider("Порог для «Не определена»", min_value=0.0, max_value=1.0, value=0.30, step=0.01)
    st.caption("Если max similarity < порога → категория = «Не определена».")

st.subheader("1) Загрузите письмо (.eml / .msg)")
uploaded = st.file_uploader("Файл письма", type=["eml", "msg", "txt"])

st.subheader("2) Введите категории (1 строка = 1 категория)")
categories = st.text_area(
    "Категории",
    value="Финансы\nТехподдержка\nHR\nЮридические вопросы\nСпам/фишинг",
    height=140,
)

colA, colB = st.columns([1, 2], vertical_alignment="top")
with colA:
    classify_btn = st.button("Classify", type="primary", use_container_width=True)

with colB:
    st.caption(f"API: {API_URL}")

if classify_btn:
    if uploaded is None:
        st.error("Загрузите файл письма.")
    elif not categories.strip():
        st.error("Введите хотя бы одну категорию.")
    else:
        with st.spinner("Классифицируем…"):
            files = {"file": (uploaded.name, uploaded.getvalue(), "application/octet-stream")}
            data = {"categories": categories, "top_n": int(top_n), "threshold": float(threshold)}
            r = requests.post(f"{API_URL}/classify", files=files, data=data, timeout=180)
        if r.status_code != 200:
            st.error(f"Ошибка API: {r.status_code} — {r.text}")
        else:
            payload = r.json()
            res = payload["result"]
            parsed = payload["parsed_email"]
            sec = payload.get("security", {})

            st.success(f"Готово. request_id = {payload['request_id']}")
            st.subheader("Результат")
            st.write({
                "predicted": res["predicted"],
                "is_undefined": res["is_undefined"],
                "max_similarity": res["max_similarity"],
                "threshold": res["threshold"],
                "prompt_injection_flag": sec.get("prompt_injection_flag"),
                "phishing_risk_score": sec.get("phishing_risk_score"),
            })

            st.subheader("Top-N")
            df = pd.DataFrame(res["top_n"])
            st.dataframe(df, use_container_width=True)

            c1, c2 = st.columns(2)
            with c1:
                st.subheader("Разбор письма")
                st.write({
                    "subject": parsed.get("subject"),
                    "from": parsed.get("from"),
                    "to": parsed.get("to"),
                    "date": parsed.get("date"),
                    "urls_count": len(parsed.get("urls", [])),
                    "attachments_count": len(parsed.get("attachments", [])),
                    "parse_errors": parsed.get("errors", []),
                })
                st.text_area("Body (snippet)", value=parsed.get("body_text", ""), height=220)

            with c2:
                st.subheader("Вложения")
                atts = parsed.get("attachments", [])
                if not atts:
                    st.info("Вложений не найдено.")
                else:
                    att_df = pd.DataFrame([{
                        "filename": a.get("filename"),
                        "content_type": a.get("content_type"),
                        "size_bytes": a.get("size_bytes"),
                        "extraction": a.get("extraction"),
                        "extracted_text_snippet": (a.get("extracted_text") or "")[:300],
                    } for a in atts])
                    st.dataframe(att_df, use_container_width=True)

            st.subheader("Экспорт")
            exp1, exp2 = st.columns(2)
            with exp1:
                if st.button("Скачать results.csv (из API)"):
                    rr = requests.get(f"{API_URL}/export/results.csv", timeout=30)
                    if rr.status_code == 200:
                        st.download_button("Download results.csv", rr.content, file_name="results.csv", mime="text/csv")
                    else:
                        st.warning("results.csv пока не найден (возможно, ещё не создавался).")
            with exp2:
                if st.button("Скачать results.jsonl (из API)"):
                    rr = requests.get(f"{API_URL}/export/results.jsonl", timeout=30)
                    if rr.status_code == 200:
                        st.download_button("Download results.jsonl", rr.content, file_name="results.jsonl", mime="application/json")
                    else:
                        st.warning("results.jsonl пока не найден.")
