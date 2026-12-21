from datetime import date, timedelta
from src.db import engine, SessionLocal
from src.db.models import (
    Base, Department, Employee, DecisionType, Decision,
    RiskType, RiskFactor, MetricValue
)


def init_db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        if session.query(RiskType).count() > 0:
            return
        d1 = Department(name="Департамент ИТ", description="ИТ-подразделение")
        d2 = Department(name="Отдел управления рисками", description="Риск-менеджмент")
        d3 = Department(name="Технический департамент", description="Эксплуатация сети")
        session.add_all([d1, d2, d3])
        session.flush()

        emps = [
            Employee(department_id=d3.id, full_name="Иванов И.И.", position="Инженер", grade="junior", is_active=True),
            Employee(department_id=d3.id, full_name="Петров П.П.", position="Инженер", grade="senior", is_active=True),
            Employee(department_id=d3.id, full_name="Сидоров С.С.", position="Менеджер", grade="middle", is_active=False),
            Employee(department_id=d1.id, full_name="Кузнецов К.К.", position="Разработчик", grade="junior", is_active=True),
            Employee(department_id=d1.id, full_name="Смирнов С.С.", position="Разработчик", grade="senior", is_active=True),
        ]
        session.add_all(emps)
        session.flush()

        dt1 = DecisionType(name="Демонтаж базовой станции", description="Отключение убыточной БС")
        dt2 = DecisionType(name="Изменение KPI", description="Пересмотр системы мотивации")
        dt3 = DecisionType(name="Автоматизация процесса", description="Внедрение ИИ-инструментов")
        session.add_all([dt1, dt2, dt3])
        session.flush()

        rt_opp = RiskType(code="opportunism", name="Оппортунистическое поведение сотрудников")
        rt_rep = RiskType(code="labor_reputation", name="Репутационный риск на рынке труда")
        rt_soc = RiskType(code="social_license", name="Потеря социальной лицензии")
        rt_hc = RiskType(code="human_capital", name="Деградация человеческого капитала")
        session.add_all([rt_opp, rt_rep, rt_soc, rt_hc])
        session.flush()

        rf = [
            RiskFactor(risk_type_id=rt_opp.id, code="kpi_pressure", name="Давление KPI", weight=0.5),
            RiskFactor(risk_type_id=rt_opp.id, code="kpi_anomaly_share", name="Доля аномалий KPI", weight=0.5),
            RiskFactor(risk_type_id=rt_rep.id, code="hr_negativity", name="Негатив в отзывах соискателей", weight=0.5),
            RiskFactor(risk_type_id=rt_rep.id, code="affected_stations_share", name="Доля затронутых БС", weight=0.5),
            RiskFactor(risk_type_id=rt_soc.id, code="social_negativity", name="Негатив в СМИ", weight=0.5),
            RiskFactor(risk_type_id=rt_soc.id, code="affected_population_share", name="Доля затронутого населения", weight=0.5),
            RiskFactor(risk_type_id=rt_hc.id, code="js_imbalance", name="Дисбаланс junior/senior", weight=0.5),
            RiskFactor(risk_type_id=rt_hc.id, code="ai_automation_share", name="Доля автоматизации", weight=0.5),
        ]
        session.add_all(rf)

        dec = Decision(
            decision_type_id=dt1.id, department_id=d3.id,
            title="Демонтаж 12 убыточных БС в удалённых районах",
            description="Планируется демонтаж 12 базовых станций в малых населённых пунктах.",
            decision_date=date.today(),
            planned_effect="Экономия 3.5 млн руб./квартал", status="draft",
        )
        session.add(dec)
        session.flush()

        today = date.today()
        for i in range(30):
            dt = today - timedelta(days=i)
            session.add(MetricValue(
                employee_id=emps[0].id, department_id=d3.id,
                metric_code="kpi_anomaly", metric_date=dt,
                value=1.0 if i % 5 == 0 else 0.0, unit="flag", source_type="seed",
            ))
            session.add(MetricValue(
                employee_id=emps[1].id, department_id=d3.id,
                metric_code="kpi", metric_date=dt,
                value=float(70 + (i % 15)), unit="score", source_type="seed",
            ))

        session.commit()
    finally:
        session.close()
