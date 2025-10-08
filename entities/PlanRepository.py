from pydantic import BaseModel, conlist
from typing import List, Tuple, Union

class PlanRepository(BaseModel):
    id: Union[str, int]
    width: str  # e.g., "24'-0\"", can be converted later
    depth: str  # e.g., "27'-6\""
    br_count: str  # e.g., "1BR"
    bathroom_count: float
    area: float
    perimeter: str  # e.g., "102'-0\""
    state: str
    city: str
    unit_type: str
    project: str
    cd_completion: int  # e.g., 2022
    rating: float
    rating_count: float
    building_code: str
    tags: List[str]  # Allow empty list
    outline: List[Tuple[float, float]]
    door: List[Tuple[float, float]]
    enclosure: List[Tuple[float, float]]

