import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field

app = FastAPI()

def get_db_connection():
    db_url = os.environ.get("DATABASE_URL")
    return psycopg2.connect(db_url, cursor_factory=RealDictCursor)

def init_db():
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS rooms (
                id SERIAL PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                capacity INTEGER NOT NULL CHECK (capacity > 0)
            );
        """)
        conn.commit()
        cur.close()
    finally:
        conn.close()

@app.on_event("startup")
def startup():
    init_db()

# Override FastAPI's default 422 error so invalid JSON returns 400 in a custom shape
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "code": "INVALID_INPUT",
                "message": "Invalid or missing request fields."
            }
        },
    )

class RoomCreate(BaseModel):
    name: str = Field(..., min_length=1)
    capacity: int = Field(..., gt=0)

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"status": "ok"}

@app.post("/rooms", status_code=status.HTTP_201_CREATED)
def create_room(room: RoomCreate):
    conn = get_db_connection()
    try:
        cur = conn.cursor()

        # 1. Check if the room name already exists BEFORE inserting
        cur.execute("SELECT id FROM rooms WHERE name = %s;", (room.name,))
        if cur.fetchone():
            cur.close()
            return JSONResponse(
                status_code=status.HTTP_409_CONFLICT,
                content={
                    "error": {
                        "code": "DUPLICATE_ROOM",
                        "message": f"Room '{room.name}' already exists."
                    }
                },
            )

        # 2. Only insert (and increase id) if the name is not a duplicate
        cur.execute(
            "INSERT INTO rooms (name, capacity) VALUES (%s, %s) RETURNING id, name, capacity;",
            (room.name, room.capacity),
        )
        new_room = cur.fetchone()
        conn.commit()
        cur.close()
        return new_room
    except psycopg2.errors.UniqueViolation:
        # Safety net if two identical requests arrive at the exact same millisecond
        conn.rollback()
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": {
                    "code": "DUPLICATE_ROOM",
                    "message": f"Room '{room.name}' already exists."
                }
            },
        )
    finally:
        conn.close()

@app.get("/rooms")
def list_rooms():
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, name, capacity FROM rooms ORDER BY id ASC;")
        rooms = cur.fetchall()
        cur.close()
        return {"rooms": rooms}
    finally:
        conn.close()