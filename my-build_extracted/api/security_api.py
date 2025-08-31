from fastapi import APIRouter
from pydantic import BaseModel
from security.auth_core import generate_token

router = APIRouter()

class TokenPayload(BaseModel):
    token: str

@router.post("/security/init_token")
def init_token(payload: TokenPayload):
    path = generate_token(payload.token)
    return {"ok": True, "path": str(path)}
