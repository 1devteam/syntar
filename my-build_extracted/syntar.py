from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# api routers
from api import spawn_api, forks_api, security_api, logs_api, missions_api

app = FastAPI(title="Syntar Control Panel API")

# CORS (tighten later if you want)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# include routers
app.include_router(spawn_api.router,     prefix="/api")
app.include_router(forks_api.router,     prefix="/api")
app.include_router(security_api.router,  prefix="/api")
app.include_router(logs_api.router,      prefix="/api")
app.include_router(missions_api.router,  prefix="/api")

@app.get("/")
def root():
    return {"ok": True, "message": "Syntar API running"}
