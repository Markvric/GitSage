from fastapi import FastAPI

from app.api.routes import github, issues


app = FastAPI(
    title="GitSage API",
    description="AI-powered GitHub Issue Intelligence and Auto-Triage Platform",
    version="0.1.0",
)

app.include_router(issues.router, prefix="/api/v1")
app.include_router(github.router, prefix="/api/v1")




app.include_router(
    issues.router,
    prefix="/api/v1",
)

app.include_router(
    github.router,
    prefix="/api/v1",
)


@app.get("/")
def root():
    return {
        "project": "GitSage",
        "message": "GitSage API is running",
        "version": "0.1.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "GitSage Backend",
    }