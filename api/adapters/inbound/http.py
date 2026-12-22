"""HTTP adapter: the FastAPI application and its endpoints."""

from fastapi import FastAPI


def create_app(docs_enabled: bool) -> FastAPI:
    """Create the application with its endpoints."""
    app = FastAPI(
        title="IA Personal Assistant",
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
