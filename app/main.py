from fastapi import FastAPI

from app.routers import debug, tasks

app = FastAPI(title="TaskBoard", version="0.1.0")
app.include_router(tasks.router)
app.include_router(debug.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
