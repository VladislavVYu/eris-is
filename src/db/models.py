from sqlalchemy import (
    Column, Integer, String, Text, Date, Boolean, Numeric,
    ForeignKey, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False, unique=True)
    description = Column(Text)


class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"))
    full_name = Column(String(200), nullable=False)
    position = Column(String(150))
    grade = Column(String(20))
    hire_date = Column(Date)
    is_active = Column(Boolean, default=True)
    __table_args__ = (
        CheckConstraint("grade IN ('junior','middle','senior')", name="ck_employee_grade"),
    )


class DecisionType(Base):
    __tablename__ = "decision_types"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False, unique=True)
    description = Column(Text)


class Decision(Base):
    __tablename__ = "decisions"
    id = Column(Integer, primary_key=True)
    decision_type_id = Column(Integer, ForeignKey("decision_types.id", ondelete="SET NULL"))
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"))
    title = Column(String(300), nullable=False)
    description = Column(Text)
    decision_date = Column(Date, nullable=False)
    planned_effect = Column(Text)
    status = Column(String(30), default="draft")
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft','approved','rejected','implemented')",
            name="ck_decision_status",
        ),
    )


class RiskType(Base):
    __tablename__ = "risk_types"
    id = Column(Integer, primary_key=True)
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)


class RiskFactor(Base):
    __tablename__ = "risk_factors"
    id = Column(Integer, primary_key=True)
    risk_type_id = Column(Integer, ForeignKey("risk_types.id", ondelete="CASCADE"))
    code = Column(String(50), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    weight = Column(Numeric(5, 3), nullable=False)
    scale_min = Column(Numeric(5, 2), default=0)
    scale_max = Column(Numeric(5, 2), default=10)
    __table_args__ = (
        CheckConstraint("weight >= 0 AND weight <= 1", name="ck_factor_weight"),
    )


class MetricValue(Base):
    __tablename__ = "metric_values"
    id = Column(Integer, primary_key=True)
    employee_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"))
    metric_code = Column(String(100), nullable=False)
    metric_date = Column(Date, nullable=False)
    value = Column(Numeric(12, 3), nullable=False)
    unit = Column(String(30))
    source_type = Column(String(50))
    __table_args__ = (
        Index("idx_metric_values_code_date", "metric_code", "metric_date"),
    )


class Mention(Base):
    __tablename__ = "mentions"
    id = Column(Integer, primary_key=True)
    source_type = Column(String(50), nullable=False)
    source_name = Column(String(200))
    url = Column(Text)
    published_at = Column(Date)
    text_content = Column(JSONB, nullable=False, default=dict)
    sentiment_score = Column(Numeric(5, 3))
    risk_type_id = Column(Integer, ForeignKey("risk_types.id", ondelete="SET NULL"))
    __table_args__ = (
        CheckConstraint(
            "sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)",
            name="ck_mention_sentiment",
        ),
        Index("idx_mentions_published_at", "published_at"),
    )


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id = Column(Integer, primary_key=True)
    decision_id = Column(Integer, ForeignKey("decisions.id", ondelete="CASCADE"), nullable=False)
    risk_type_id = Column(Integer, ForeignKey("risk_types.id"), nullable=False)
    scenario_params = Column(JSONB, nullable=False, default=dict)
    factor_scores = Column(JSONB, nullable=False, default=dict)
    synergy_coeff = Column(Numeric(6, 3), default=1.0)
    risk_score = Column(Numeric(6, 3), nullable=False)
    risk_level = Column(String(20), nullable=False)
    recommendation = Column(Text)
    assessed_at = Column(Date)
    assessor_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"))
    __table_args__ = (
        CheckConstraint("synergy_coeff >= 1", name="ck_assessment_synergy"),
        CheckConstraint(
            "risk_level IN ('green','yellow','red')",
            name="ck_assessment_level",
        ),
        Index("idx_risk_assessments_decision", "decision_id"),
        Index("idx_risk_assessments_level", "risk_level"),
    )


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    action_time = Column(DateTime, default=func.now())
    user_role = Column(String(50))
    action_type = Column(String(100))
    object_type = Column(String(100))
    object_id = Column(Integer)
    details = Column(Text)
