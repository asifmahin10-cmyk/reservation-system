import os
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, Request, status
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from database import init_db
from rooms_create_list import router as create_list_router
from rooms_search import router as search_router
from rooms_update import router as update_router
from rooms_delete import router as delete_router

app = FastAPI()

@app.on_event("startup")
def startup():
    init_db()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": {"code": "INVALID_INPUT", "message": "Invalid or missing request fields."}},
    )

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"status": "ok"}

app.include_router(create_list_router)
app.include_router(search_router)
app.include_router(update_router)
app.include_router(delete_router)