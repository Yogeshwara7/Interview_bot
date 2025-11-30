from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import logging

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Adaptive Interview Agent API")

# Initialize Google Cloud clients on startup
@app.on_event("startup")
async def startup_event():
    try:
        from app.core.google_cloud import google_clients
        health = google_clients.health_check()
        logger.info(f"Google Cloud services health: {health}")
    except Exception as e:
        logger.error(f"Failed to initialize Google Cloud services: {e}")
        # Continue startup even if Google Cloud services fail
        # Voice features will gracefully degrade to text-only mode
    
    # Start voice security cleanup task
    try:
        from app.services.voice_security import voice_security
        voice_security.start_cleanup_task()
    except Exception as e:
        logger.error(f"Failed to start voice security cleanup: {e}")
    
    # Log registered WebSocket routes
    logger.info("=" * 80)
    logger.info("🔌 Registered WebSocket Routes:")
    from starlette.routing import WebSocketRoute
    for route in app.routes:
        if isinstance(route, WebSocketRoute):
            logger.info(f"  ✅ WebSocket: {route.path}")
    logger.info("=" * 80)

# Add logging middleware to track WebSocket connections
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Log WebSocket upgrade attempts
        if "/api/realtime/" in str(request.url.path):
            import sys
            sys.stderr.write(f"🌐 Incoming WebSocket request: {request.method} {request.url.path}\n")
            sys.stderr.flush()
            logger.info(f"🌐 Incoming WebSocket request: {request.method} {request.url.path}")
            logger.info(f"   Headers: {dict(request.headers)}")
            # Force flush
            for handler in logger.handlers:
                handler.flush()
        response = await call_next(request)
        return response

app.add_middleware(LoggingMiddleware)

# Configure CORS - WebSocket connections are handled automatically by FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],  # Frontend origins
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Import routers
try:
    from app.api.routes import router as interview_router
    from app.api.admin import router as admin_router
    from app.api.candidate import router as candidate_router
    from app.api.voice import router as voice_router
    from app.api.voice_analytics import router as voice_analytics_router
    from app.api.realtime_voice import router as realtime_voice_router
    logger.info("✅ Successfully imported realtime_voice router")
    from app.api.voice_monitoring import router as voice_monitoring_router
    from app.api.voice_security import router as voice_security_router
    from app.api.voice_deployment import router as voice_deployment_router
except Exception as e:
    logger.error(f"❌ Failed to import routers: {e}", exc_info=True)
    raise

# Register routers
app.include_router(interview_router, prefix="/api") # Keep existing for backward compat or refactor
app.include_router(admin_router, prefix="/api/admin")
app.include_router(candidate_router, prefix="/api/candidate")
app.include_router(voice_router, prefix="/api")
app.include_router(voice_analytics_router)
app.include_router(realtime_voice_router, prefix="/api")
logger.info("✅ Registered realtime_voice router at /api/realtime")
app.include_router(voice_monitoring_router, prefix="/api")
app.include_router(voice_security_router, prefix="/api")
app.include_router(voice_deployment_router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Adaptive Interview Agent API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/debug/routes")
async def debug_routes():
    """Debug endpoint to list all registered routes."""
    from starlette.routing import WebSocketRoute, Route
    routes_info = {
        "websocket_routes": [],
        "http_routes": []
    }
    for route in app.routes:
        if isinstance(route, WebSocketRoute):
            routes_info["websocket_routes"].append({
                "path": route.path,
                "name": getattr(route, "name", "N/A")
            })
        elif isinstance(route, Route):
            routes_info["http_routes"].append({
                "path": route.path,
                "methods": list(route.methods) if hasattr(route, "methods") else [],
                "name": getattr(route, "name", "N/A")
            })
    return routes_info
