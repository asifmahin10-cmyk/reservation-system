from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from database import get_db_connection

router = APIRouter(prefix="/rooms", tags=["Rooms - Delete"])

@router.delete("/{room_id}")
def delete_room(room_id: int):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM rooms WHERE id = %s RETURNING id;", (room_id,))
        deleted = cur.fetchone()

        if not deleted:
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

        conn.commit()
        cur.close()
        return {"deleted_id": deleted["id"], "status": "deleted"}
    finally:
        conn.close()