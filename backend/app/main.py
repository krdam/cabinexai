from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.api.context import mutation_source
from app.api.routes import router


class SourceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        token = mutation_source.set(request.headers.get("x-source", "USER"))
        try:
            return await call_next(request)
        finally:
            mutation_source.reset(token)


app = FastAPI(title="AI Furniture Editor", version="1.0.0")
app.add_middleware(SourceMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
