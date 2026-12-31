
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class APIResponse(BaseModel):
    status: Literal["success"]
    data: Any

    model_config = ConfigDict(
        extra="allow"
    )
