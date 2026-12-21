from src.db.models import Employee, MetricValue


def compute_hr_metrics(session, department_id=None, date_from=None, date_to=None):
    q = session.query(Employee)
    if department_id:
        q = q.filter(Employee.department_id == department_id)
    emps = q.all()
    total = len(emps)
    if total == 0:
        return {"K_turn": 0.0, "K_js": 1.0, "A_kpi": 0.0, "flags": [], "count": 0}

    dismissed = sum(1 for e in emps if not e.is_active)
    junior = sum(1 for e in emps if (e.grade or "").lower() == "junior")
    senior = sum(1 for e in emps if (e.grade or "").lower() == "senior")

    K_turn = round(dismissed / total * 100, 2)
    K_js = round(junior / senior, 3) if senior > 0 else 999.0

    mq = session.query(MetricValue).filter(MetricValue.metric_code == "kpi_anomaly")
    if department_id:
        mq = mq.filter(MetricValue.department_id == department_id)
    if date_from:
        mq = mq.filter(MetricValue.metric_date >= date_from)
    if date_to:
        mq = mq.filter(MetricValue.metric_date <= date_to)
    vals = mq.all()
    if vals:
        anomalies = sum(1 for v in vals if float(v.value) >= 1.0)
        A_kpi = round(anomalies / len(vals) * 100, 2)
    else:
        A_kpi = 0.0

    flags = []
    if K_turn > 20:
        flags.append("текучесть > 20%")
    if K_js < 0.5 or K_js > 1.5:
        flags.append("дисбаланс junior/senior")
    if A_kpi > 15:
        flags.append("аномалии KPI > 15%")

    return {"K_turn": K_turn, "K_js": K_js, "A_kpi": A_kpi, "flags": flags, "count": total}
