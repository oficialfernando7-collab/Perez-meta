from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .database import Base, engine
from .routers import calls, catalog, email_automation, expenses, intake, leads, profit, quotes, revenue

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Perez Digital — AI Agency Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health():
    return {"ok": True, "service": "perez-digital-ai-agency"}


app.include_router(intake.router)
app.include_router(leads.router)
app.include_router(calls.router)
app.include_router(quotes.router)
app.include_router(catalog.router)
app.include_router(expenses.router)
app.include_router(revenue.router)
app.include_router(profit.router)
app.include_router(email_automation.router)
