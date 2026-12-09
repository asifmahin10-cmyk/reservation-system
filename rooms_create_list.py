from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
import psycopg2
from database import get_db_connection
from schemas import RoomCreate

router = APIRouter(prefix="/rooms", tags=["Rooms - Create & List"])

@router.post("", status_code=status.HTTP_201_CREATED)
def create_room(room: RoomCreate):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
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

        cur.execute(
            "INSERT INTO rooms (name, capacity) VALUES (%s, %s) RETURNING id, name, capacity;",
            (room.name, room.capacity),
        )
        new_room = cur.fetchone()
        conn.commit()
        cur.close()
        return new_room
    except psycopg2.errors.UniqueViolation:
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

@router.get("")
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