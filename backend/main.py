# backend/main.py

from fastapi import FastAPI
from backend.routes import drugs, dosage, nlp

app = FastAPI(title="Drug Interaction System")

# Include routers
app.include_router(drugs.router)
app.include_router(dosage.router)
app.include_router(nlp.router)

@app.get("/")
def root():
    return {"message": "Drug Interaction System Backend Running"}
