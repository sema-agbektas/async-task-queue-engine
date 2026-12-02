from typing import Any

from pydantic import BaseModel


class CreateTaskRequest(BaseModel):
    title: str 
    payload:dict[str,Any] 