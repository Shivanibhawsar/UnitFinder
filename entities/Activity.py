from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional


class Model:
    def __init__(self, user_id, exports, runs):
        self.user_id = user_id
        self.exports = exports
        self.runs = runs

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "exports": self.exports,
            "runs": self.runs
        }


class RunClick(BaseModel):
    date: datetime = Field(default_factory=datetime.utcnow)
    clicks: int = 1
    project: Optional[str] = None
    state: Optional[str] = None
    br_number: Optional[int] = None


class DailyRunStats(BaseModel):
    date: str  # YYYY-MM-DD for easy grouping
    clicks: int = 0
    project_stats: List[dict]
    state_stats: List[dict]
    bedroom_stats: List[dict]
    type_stats: List[dict]
    bathroom_stats: List[dict]
    rating_stats: List[dict]
    tag_stats: List[dict]
    area_stats: List[dict]