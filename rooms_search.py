from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from database import get_db_connection

router = APIRouter(prefix="/rooms", tags=["Rooms - Search"])

@router.get("/{room_id}")
def get_room_by_id(room_id: int):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, name, capacity FROM rooms WHERE id = %s;", (room_id,))
        room = cur.fetchone()
        cur.close()

        if not room:
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={
                    "error": {
                        "code": "ROOM_NOT_FOUND",
                        "message": f"Room {room_id} does not exist."
                    }
                },
            )
        return room
    finally:
        conn.close()