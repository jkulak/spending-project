"""CORS configuration for the FastAPI application."""

from fastapi.middleware.cors import CORSMiddleware

# CORS settings - restrictive configuration for security
CORS_SETTINGS = {
    "allow_origins": ["http://localhost:3000"],  # Only allow React dev server
    "allow_credentials": True,  # Allow cookies and authorization headers
    "allow_methods": ["GET", "OPTIONS"],  # Only allow GET requests and preflight OPTIONS
    "allow_headers": ["Content-Type", "Authorization"],  # Restrict to essential headers
    "max_age": 600,  # Cache preflight responses for 10 minutes
}


def configure_cors(app):
    """
    Configure CORS middleware for the FastAPI application.
    
    This applies a restrictive CORS policy that:
    - Only allows requests from http://localhost:3000 (React development server)
    - Only permits GET requests and OPTIONS preflight requests
    - Only allows Content-Type and Authorization headers
    - Caches preflight responses for 600 seconds (10 minutes)
    
    Args:
        app: FastAPI application instance
    """
    app.add_middleware(CORSMiddleware, **CORS_SETTINGS)