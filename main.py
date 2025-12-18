from fastapi import FastAPI, Depends, Request, HTTPException
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager

from database import SessionLocal, engine, Base
from models import Action
from schemas import ActionCreate
from redis_client import redis_client, rate_limit


# ---------------- CREATE TABLES ----------------
Base.metadata.create_all(bind=engine)


# ---------------- DB DEPENDENCY ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- APP LIFESPAN ----------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=================================")
    print("FastAPI App Started")
    print("Name : Krishna")
    print("ID   : 101")
    print("=================================")
    yield
    print("FastAPI App Stopped")


app = FastAPI(lifespan=lifespan)


# =====================================================
# CREATE ACTION
# =====================================================
@app.post("/action")
def create_action(
    data: ActionCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    # 🔐 Rate limit: 2 requests / 5 minutes per username
    rate_limit(key=data.username, limit=1, window=10)

    action = Action(
        username=data.username,
        action=data.action
    )

    db.add(action)
    db.commit()
    db.refresh(action)

    # Cache last action
    redis_client.setex(
        f"last_action:{data.username}",
        300,
        data.action
    )

    return {
        "message": "Action created",
        "id": action.id
    }


# =====================================================
# READ ALL ACTIONS
# =====================================================
@app.get("/actions")
def get_all_actions(
    request: Request,
    db: Session = Depends(get_db)
):
    # 🔐 Rate limit: 3 requests / minute per IP
    rate_limit(key=request.client.host, limit=3, window=60)

    return db.query(Action).all()


# =====================================================
# READ ACTION BY ID
# =====================================================
@app.get("/action/{action_id}")
def get_action_by_id(
    action_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    rate_limit(key=request.client.host, limit=5, window=60)

    action = db.query(Action).filter(Action.id == action_id).first()

    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    return action


# =====================================================
# GET LAST ACTION (REDIS)
# =====================================================
@app.get("/last-action/{username}")
def get_last_action(username: str, request: Request):
    rate_limit(key=request.client.host, limit=2, window=60)

    action = redis_client.get(f"last_action:{username}")

    if not action:
        return {"message": "No recent action"}

    return {
        "username": username,
        "last_action": action
    }


# =====================================================
# UPDATE ACTION
# =====================================================
@app.put("/action/{action_id}")
def update_action(
    action_id: int,
    data: ActionCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    rate_limit(key=request.client.host, limit=2, window=60)

    action = db.query(Action).filter(Action.id == action_id).first()

    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    action.username = data.username
    action.action = data.action

    db.commit()

    # Update cache
    redis_client.setex(
        f"last_action:{data.username}",
        300,
        data.action
    )

    return {"message": "Action updated"}


# =====================================================
# DELETE ACTION
# =====================================================
@app.delete("/action/{action_id}")
def delete_action(
    action_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    rate_limit(key=request.client.host, limit=2, window=60)

    action = db.query(Action).filter(Action.id == action_id).first()

    if not action:
        raise HTTPException(status_code=404, detail="Action not found")

    db.delete(action)
    db.commit()

    # Remove cache
    redis_client.delete(f"last_action:{action.username}")

    return {"message": "Action deleted"}
