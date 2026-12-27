from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from backend.app.db.database import engine
from backend.app.core import firebase
from fastapi.middleware.cors import CORSMiddleware
from backend.app.api.routes.users import router as auth_router

from backend.app.api.routes.conversations import router as conversation_router
from backend.app.api.routes.messages import router as messages_router
from backend.app.api.routes.voice import router as voice_router
from backend.app.api.routes.stats import router as stats_router

from agents.app.rag.rag import warm_up


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Load the doctors' reference books in the background, so the first
    # patient of the day does not wait for them.
    warm_up()
    yield


app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router) 
app.include_router(conversation_router)
app.include_router(messages_router)
app.include_router(voice_router)
app.include_router(stats_router)