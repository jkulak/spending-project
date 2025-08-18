"""CORS configuration for the FastAPI application."""

from fastapi.middleware.cors import CORSMiddleware

# CORS settings - restrictive configuration for security
CORS_SETTINGS = {
    "allow_origins": ["http://localhost:3000"],  # Only allow React dev server
    "allow_credentials": True,  # Allow cookies and authorization headers
    "allow_methods": ["*"],  # Allow all methods
    "allow_headers": ["*"],  # Allow all headers
    "max_age": 600,  # Cache preflight responses for 10 minutes
}


def configure_cors(app):
    """
    Configure CORS middleware for the FastAPI application.

    Args:
        app: FastAPI application instance
    """
    app.add_middleware(CORSMiddleware, **CORS_SETTINGS)
