from fastapi import Depends, FastAPI

from .errors import install_error_handlers
from .internal import require_internal


def create_app(title: str, description: str, internal_only: bool = True, lifespan=None) -> FastAPI:
    # Service nghiệp vụ chỉ nhận request có X-Internal-Key; bên ngoài phải đi qua gateway.
    deps = [Depends(require_internal)] if internal_only else []
    app = FastAPI(title=title, description=description, version="1.0.0", dependencies=deps,
                  lifespan=lifespan)
    install_error_handlers(app)

    @app.get("/health", tags=["health"])
    def health():
        return {"status": "ok", "service": title}

    return app
