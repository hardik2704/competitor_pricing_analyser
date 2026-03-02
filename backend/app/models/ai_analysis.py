"""AI Analysis model — GPT-4 analysis results."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, JSON, Text
from app.database import Base


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(Integer, primary_key=True, index=True)
    analysis_date = Column(DateTime, default=datetime.utcnow, index=True)
    competitors_analysed = Column(JSON, default=[])
    immediate_action = Column(String(50), nullable=True)  # raise, lower, hold, investigate
    action_text = Column(Text, nullable=True)
    checkout_gap_report = Column(Text, nullable=True)
    duration_analysis = Column(Text, nullable=True)
    hidden_fee_report = Column(Text, nullable=True)
    market_insights = Column(Text, nullable=True)
    market_phase = Column(String(50), nullable=True)  # aggressive, stable, seasonal
    seasonal_flag = Column(String(50), nullable=True)
    qdrant_context_ids = Column(JSON, nullable=True)  # IDs of Qdrant vectors used for RAG

    def __repr__(self):
        return f"<AIAnalysis {self.analysis_date} — {self.immediate_action}>"
