from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
import psycopg2
from database import get_db_connection
from schemas import RoomUpdate

router = APIRouter(prefix="/rooms", tags=["Rooms - Update"])

@router.put("/{room_id}")
def update_room(room_id: int, room: RoomUpdate):
    conn = get_db_connection()
    try:
        cur = conn.cursor()

        cur.execute("SELECT id FROM rooms WHERE id = %s;", (room_id,))
        if not cur.fetchone():
            cur.close()
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "error": {
                        "code": "ROOM_NOT_FOUND",
                        "message": f"Room {room_id} does not exist."
                    }
                },
            )

        cur.execute("SELECT id FROM rooms WHERE name = %s AND id != %s;", (room.name, room_id))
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
            "UPDATE rooms SET name = %s, capacity = %s WHERE id = %s RETURNING id, name, capacity;",
            (room.name, room.capacity, room_id),
        )
        updated_room = cur.fetchone()
        conn.commit()
        cur.close()
        return updated_room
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