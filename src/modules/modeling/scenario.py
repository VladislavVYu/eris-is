from datetime import date
from src.db.models import RiskType, RiskFactor, RiskAssessment

THRESHOLD = 0.6
GAMMA = 0.25
K_SYN_MAX = 1.5


def _factor_value(code, params):
    if code == "social_negativity":
        return max(0.0, -float(params.get("avg_sentiment", 0.0)))
    if code == "affected_population_share":
        return min(1.0, float(params.get("affected_population_share", 0.0)) / 0.2)
    if code == "hr_negativity":
        return max(0.0, -float(params.get("hr_sentiment", 0.0)))
    if code == "affected_stations_share":
        return min(1.0, float(params.get("affected_stations_share", 0.0)))
    if code == "kpi_pressure":
        return min(1.0, float(params.get("kpi_pressure", 0.0)))
    if code == "kpi_anomaly_share":
        return min(1.0, float(params.get("kpi_anomaly_share", 0.0)) / 100.0)
    if code == "js_imbalance":
        k_js = float(params.get("K_js", 1.0))
        return max(0.0, 1.0 - min(1.0, k_js))
    if code == "ai_automation_share":
        return min(1.0, float(params.get("ai_automation_share", 0.0)))
    return 0.0


def run_scenario(session, decision, params, assessor_id=None):
    results = []
    for rt in session.query(RiskType).all():
        factors = session.query(RiskFactor).filter(RiskFactor.risk_type_id == rt.id).all()
        if not factors:
            continue
        factor_scores = {}
        B_r = 0.0
        q_r = 0
        for f in factors:
            x = _factor_value(f.code, params)
            factor_scores[f.code] = round(x, 3)
            B_r += float(f.weight) * x
            if x >= THRESHOLD:
                q_r += 1
        K_syn = min(K_SYN_MAX, 1.0 + GAMMA * max(0, q_r - 1))
        R_r = 10.0 * min(1.0, B_r * K_syn)
        if R_r < 4.0:
            level, rec = "green", "Принять решение; вести плановый мониторинг."
        elif R_r < 7.0:
            level, rec = "yellow", "Доработать решение; усилить мониторинг факторов."
        else:
            level, rec = "red", "Пересмотреть решение; ввести компенсирующие меры."

        ra = RiskAssessment(
            decision_id=decision.id, risk_type_id=rt.id,
            scenario_params=params, factor_scores=factor_scores,
            synergy_coeff=round(K_syn, 3), risk_score=round(R_r, 3),
            risk_level=level, recommendation=rec,
            assessed_at=date.today(), assessor_id=assessor_id,
        )
        session.add(ra)
        results.append({
            "risk_type": rt.name, "risk_type_code": rt.code,
            "B_r": round(B_r, 3), "q_r": q_r,
            "synergy_coeff": round(K_syn, 3),
            "risk_score": round(R_r, 3), "risk_level": level,
            "recommendation": rec, "factor_scores": factor_scores,
        })
    session.commit()
    return results
