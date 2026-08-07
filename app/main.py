from fastapi import FastAPI
from app.routes import router
from fastapi.middleware.cors import CORSMiddleware


# Instance principale de l'application FastAPI (celle que uvicorn va faire tourner)
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Branche les routes définies dans routes.py à l'application
app.include_router(router)