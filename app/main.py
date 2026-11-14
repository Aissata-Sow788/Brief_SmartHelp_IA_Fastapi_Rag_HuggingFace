from fastapi import FastAPI
from app.routes import router
from fastapi.middleware.cors import CORSMiddleware


# Instance principale de l'application FastAPI (celle que uvicorn va faire tourner)
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
        "http://localhost:4201",
        "http://127.0.0.1:4201",
    ],
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1):[0-9]+$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Branche les routes définies dans routes.py à l'application
app.include_router(router)