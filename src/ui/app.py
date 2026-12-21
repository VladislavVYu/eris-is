import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st

from src.db import SessionLocal
from src.db.models import (
    Decision, Department, RiskAssessment, Mention, AuditLog
)
from src.db.seed import init_db
from src.modules.modeling.scenario import run_scenario
from src.modules.analytics.hr_metrics import compute_hr_metrics
from src.modules.admin.audit import write_audit
from src.modules.collector.ria_parser import collect_ria_mentions

st.set_page_config(page_title="ИС «Эрис» — пилот", layout="wide")
st.title("ИС «Эрис» — пилотная версия")


@st.cache_resource
def bootstrap():
    init_db()
    return True


bootstrap()

tabs = st.tabs([
    "Решения/Сценарий", "Расчёт риска", "HR-метрики",
    "Дашборд", "Журнал действий", "Упоминания РИА",
])

# --- Tab 1: Решения/Сценарий
with tabs[0]:
    st.subheader("Управленческие решения")
    session = SessionLocal()
    try:
        decisions = session.query(Decision).order_by(Decision.decision_date.desc()).all()
        if decisions:
            df = pd.DataFrame([{
                "ID": d.id, "Название": d.title, "Дата": d.decision_date,
                "Статус": d.status, "Описание": d.description or "",
            } for d in decisions])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Решений пока нет.")
    finally:
        session.close()

    with st.form("new_decision"):
        st.markdown("**Создать новое решение**")
        title = st.text_input("Название")
        desc = st.text_area("Описание")
        effect = st.text_input("Ожидаемый эффект")
        if st.form_submit_button("Создать"):
            session = SessionLocal()
            try:
                d = Decision(
                    title=title or "Без названия", description=desc,
                    planned_effect=effect, decision_date=date.today(),
                )
                session.add(d)
                session.commit()
                session.refresh(d)
                write_audit(session, "аналитик", "create", "decision", d.id, title)
                st.success(f"Решение создано (ID {d.id}).")
            finally:
                session.close()

# --- Tab 2: Расчёт риска
with tabs[1]:
    st.subheader("Сценарный расчёт эмерджентного риска (Ф5)")
    session = SessionLocal()
    try:
        decisions = session.query(Decision).order_by(Decision.id).all()
        if not decisions:
            st.warning("Сначала создайте решение на вкладке «Решения/Сценарий».")
        else:
            dec_opts = {f"{d.id}: {d.title}": d.id for d in decisions}
            choice = st.selectbox("Решение", list(dec_opts.keys()))
            decision_id = dec_opts[choice]

            st.markdown("**Параметры сценария**")
            c1, c2 = st.columns(2)
            with c1:
                avg_sentiment = st.slider("Средняя тональность упоминаний [-1;1]", -1.0, 1.0, -0.3)
                affected_population_share = st.slider("Доля затронутого населения", 0.0, 1.0, 0.2)
                hr_sentiment = st.slider("Тональность отзывов соискателей [-1;1]", -1.0, 1.0, -0.2)
                affected_stations_share = st.slider("Доля затронутых БС", 0.0, 1.0, 0.3)
            with c2:
                kpi_pressure = st.slider("Давление KPI", 0.0, 1.0, 0.5)
                kpi_anomaly_share = st.slider("Доля аномалий KPI, %", 0.0, 100.0, 10.0)
                K_js = st.slider("Соотношение junior/senior", 0.0, 3.0, 1.0)
                ai_automation_share = st.slider("Доля автоматизации", 0.0, 1.0, 0.2)

            params = {
                "avg_sentiment": avg_sentiment,
                "affected_population_share": affected_population_share,
                "hr_sentiment": hr_sentiment,
                "affected_stations_share": affected_stations_share,
                "kpi_pressure": kpi_pressure,
                "kpi_anomaly_share": kpi_anomaly_share,
                "K_js": K_js,
                "ai_automation_share": ai_automation_share,
            }

            if st.button("Выполнить расчёт", type="primary"):
                dec = session.query(Decision).get(decision_id)
                results = run_scenario(session, dec, params)
                write_audit(session, "аналитик", "run_scenario", "decision", decision_id)
                st.success("Расчёт выполнен.")
                for r in results:
                    emoji = {"green": "🟢", "yellow": "🟡", "red": "🔴"}[r["risk_level"]]
                    st.markdown(
                        f"{emoji} **{r['risk_type']}** — {r['risk_score']} "
                        f"({r['risk_level']}) — {r['recommendation']}"
                    )
                st.dataframe(pd.DataFrame(results), use_container_width=True)
    finally:
        session.close()

# --- Tab 3: HR-метрики
with tabs[2]:
    st.subheader("HR-метрики (Ф4)")
    session = SessionLocal()
    try:
        deps = session.query(Department).all()
        dep_opts = {d.name: d.id for d in deps}
        choice = st.selectbox("Подразделение", list(dep_opts.keys()))
        dep_id = dep_opts[choice]
        if st.button("Рассчитать HR-метрики"):
            m = compute_hr_metrics(session, department_id=dep_id)
            write_audit(session, "HR", "compute_hr", "department", dep_id)
            st.json(m)
            if m["flags"]:
                for f in m["flags"]:
                    st.warning(f)
            else:
                st.success("Пороговых нарушений не выявлено.")
    finally:
        session.close()

# --- Tab 4: Дашборд
with tabs[3]:
    st.subheader("Дашборд")
    session = SessionLocal()
    try:
        assessments = session.query(RiskAssessment).all()
        if assessments:
            df = pd.DataFrame([{
                "decision_id": a.decision_id, "risk_level": a.risk_level,
                "risk_score": float(a.risk_score), "assessed_at": a.assessed_at,
            } for a in assessments])
            fig = px.histogram(df, x="risk_level", color="risk_level",
                               title="Распределение оценок по уровням риска")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Пока нет оценок риска.")

        mentions = session.query(Mention).filter(Mention.source_type == "ria").all()
        if mentions:
            mdf = pd.DataFrame([{
                "published_at": m.published_at,
                "sentiment": float(m.sentiment_score) if m.sentiment_score is not None else 0.0,
                "url": m.url,
            } for m in mentions])
            mdf["month"] = pd.to_datetime(mdf["published_at"], errors="coerce").dt.to_period("M").astype(str)
            agg = mdf.groupby("month").agg(
                avg_sentiment=("sentiment", "mean"), count=("sentiment", "size")
            ).reset_index()
            fig3 = px.bar(agg, x="month", y="avg_sentiment",
                          title="Средняя тональность упоминаний РИА по месяцам")
            st.plotly_chart(fig3, use_container_width=True)
    finally:
        session.close()

# --- Tab 5: Журнал действий
with tabs[4]:
    st.subheader("Журнал действий")
    session = SessionLocal()
    try:
        logs = session.query(AuditLog).order_by(AuditLog.action_time.desc()).limit(200).all()
        if logs:
            df = pd.DataFrame([{
                "Время": l.action_time, "Роль": l.user_role,
                "Действие": l.action_type,
                "Объект": f"{l.object_type}#{l.object_id}",
                "Детали": l.details or "",
            } for l in logs])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Журнал пуст.")
    finally:
        session.close()

# --- Tab 6: Упоминания РИА
with tabs[5]:
    st.subheader("Упоминания РИА «Новости» (парсер Ф2)")
    st.caption("Парсинг публичной RSS-ленты РИА «Новости» с фильтрацией по ключевым словам. Fallback — CSV.")
    if st.button("Загрузить упоминания РИА", type="primary"):
        res = collect_ria_mentions(limit=50, fallback_to_csv=True)
        st.success(f"Загружено: {res['loaded']} (источник: {res['source']})")

    session = SessionLocal()
    try:
        mentions = session.query(Mention).filter(Mention.source_type == "ria")\
            .order_by(Mention.published_at.desc()).limit(100).all()
        if mentions:
            df = pd.DataFrame([{
                "Дата": m.published_at,
                "Заголовок": (m.text_content or {}).get("title", ""),
                "Тональность": float(m.sentiment_score) if m.sentiment_score is not None else None,
                "URL": m.url,
            } for m in mentions])
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Упоминаний пока нет. Нажмите кнопку выше.")
    finally:
        session.close()
