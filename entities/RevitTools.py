# Pydantic models
from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class DailyUsage(BaseModel):
    date: str  # "YYYY-MM-DD"
    clicks: int = 1

class UserClick(BaseModel):
    username: str
    daily_usage: List[DailyUsage]

class ToolUsage(BaseModel):
    tool: str
    usage: List[UserClick]