from pydantic import BaseModel

class ActionCreate(BaseModel):
    username: str
    action: str
