from fastapi import FastAPI
from app.routes import router

# Instance principale de l'application FastAPI (celle que uvicorn va faire tourner)
app = FastAPI()

# Branche les routes définies dans routes.py à l'application
app.include_router(router)