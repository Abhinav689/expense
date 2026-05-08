from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import text
import os
import logging
from datetime import datetime
from app.database import engine, Base, get_db
from app.routers import expenses, tags, executives, wallet, dashboard, ocr

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create database tables
DB_READY = False
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
    DB_READY = True
except Exception as e:
    logger.error(f"Error creating database tables: {str(e)}")

# Initialize FastAPI app
app = FastAPI(
    title="Expense Tracker API",
    description="""
    ## Expense Tracker API for Bizwy
    
    A comprehensive expense tracking system with:
    
    ### Features:
    - **Expense Management**: Create, update, delete bills/expenses
    - **OCR Processing**: Scan and extract bill data from images/PDFs
    - **Wallet System**: Track all money in/out with running balance
    - **Tag Management**: Categorize expenses with custom tags
    - **Executive Tracking**: Track expenses per user/executive
    - **Dashboard**: Get summaries, trends, and analytics
    - **Multi-format Support**: Upload JPG, PNG, PDF files
    
    ### Key Concepts:
    - **Company ID**: Default is 2 (configurable)
    - **Executive ID**: Each user can track their own expenses
    - **Branch ID**: Optional branch-level tracking
    - **Tags**: Categories for expense classification
    
    ### Technical Details:
    - Built with FastAPI and PostgreSQL
    - OCR powered by Tesseract
    - Automatic wallet balance management
    - Real-time data validation
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={
        "name": "Bizwy Support",
        "email": "support@bizwy.com",
        "url": "https://bizwy.com"
    },
    license_info={
        "name": "Proprietary",
        "url": "https://bizwy.com/terms"
    }
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:8080",
        "https://bizwy.in",
        "https://business.bizwy.in",
        "*"  # Allow all origins in development
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "Accept",
        "Origin",
        "Access-Control-Request-Method",
        "Access-Control-Request-Headers"
    ],
    expose_headers=[
        "Content-Length",
        "Content-Disposition",
        "X-Total-Count"
    ],
    max_age=3600  # Cache preflight requests for 1 hour
)

# Create upload directories
UPLOAD_DIRS = [
    "uploads",
    "uploads/bills",
    "uploads/ocr",
    "uploads/temp",
    "uploads/exports"
]

for directory in UPLOAD_DIRS:
    os.makedirs(directory, exist_ok=True)
    logger.info(f"Created directory: {directory}")

# Mount static files for uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Exception Handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions"""
    logger.warning(f"HTTP exception: {exc.status_code} - {exc.detail}")
    error_detail = exc.detail
    if isinstance(error_detail, dict):
        error_code = error_detail.get("code", exc.status_code)
        error_message = error_detail.get("message", "Request failed")
        extra_details = error_detail.get("details")
    else:
        error_code = exc.status_code
        error_message = str(error_detail)
        extra_details = None

    error_payload = {
        "code": error_code,
        "message": error_message,
        "timestamp": datetime.utcnow().isoformat()
    }
    if extra_details is not None:
        error_payload["details"] = extra_details

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": error_payload
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors"""
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error: {errors}")
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "code": 422,
                "message": "Validation Error",
                "details": errors,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": 500,
                "message": "Internal Server Error",
                "detail": str(exc) if app.debug else "An unexpected error occurred",
                "timestamp": datetime.utcnow().isoformat()
            }
        }
    )

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all incoming requests"""
    start_time = datetime.utcnow()
    
    # Log request
    logger.info(f"Request: {request.method} {request.url.path}")
    
    try:
        response = await call_next(request)
        
        # Log response
        process_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        logger.info(
            f"Response: {request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {process_time:.2f}ms"
        )
        
        # Add custom headers
        response.headers["X-Process-Time"] = f"{process_time:.2f}ms"
        response.headers["X-API-Version"] = "1.0.0"
        
        return response
        
    except Exception as e:
        logger.error(f"Request failed: {request.method} {request.url.path} - {str(e)}")
        raise

# Include Routers
app.include_router(
    expenses.router,
    prefix="/api/v1/expenses",
    tags=["Expenses"]
)

app.include_router(
    tags.router,
    prefix="/api/v1/tags",
    tags=["Tags & Categories"]
)

app.include_router(
    executives.router,
    prefix="/api/v1/executives",
    tags=["Executives"]
)

app.include_router(
    wallet.router,
    prefix="/api/v1/wallet",
    tags=["Wallet"]
)

app.include_router(
    dashboard.router,
    prefix="/api/v1/dashboard",
    tags=["Dashboard"]
)

app.include_router(
    ocr.router,
    prefix="/api/v1/ocr",
    tags=["OCR Processing"]
)

# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """API root endpoint"""
    return {
        "name": "Expense Tracker API",
        "version": "1.0.0",
        "status": "running",
        "company_id": 2,
        "timestamp": datetime.utcnow().isoformat(),
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "health": "/health"
        }
    }

# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    
    Returns the current health status of the API and database connection
    """
    db_healthy = False
    try:
        # Check database connection
        db = next(get_db())
        db.execute(text("SELECT 1"))
        db_healthy = True
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
    
    return {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "uptime": "running"
    }

# API info endpoint
@app.get("/api/info", tags=["Info"])
async def api_info():
    """Get API information and statistics"""
    return {
        "api_version": "1.0.0",
        "company_id": 2,
        "features": [
            "Expense Management",
            "OCR Bill Scanning",
            "Wallet Tracking",
            "Tag Management",
            "Executive Tracking",
            "Dashboard Analytics",
            "Multi-format Upload (JPG, PNG, PDF)",
            "Export Reports (JSON, CSV)"
        ],
        "supported_formats": ["JPG", "PNG", "PDF"],
        "max_file_size": "10MB",
        "rate_limits": {
            "general": "1000 requests/hour",
            "file_upload": "100 uploads/hour",
            "ocr_processing": "50 scans/hour"
        }
    }

# Test endpoint
@app.get("/test", tags=["Testing"])
async def test_endpoint():
    """Test endpoint to verify API is working"""
    return {
        "message": "API is working!",
        "timestamp": datetime.utcnow().isoformat(),
        "test_data": {
            "company_id": 2,
            "environment": os.getenv("ENVIRONMENT", "development")
        }
    }

# Error test endpoint (for development only)
@app.get("/test-error", tags=["Testing"], include_in_schema=False)
async def test_error():
    """Test error handling (development only)"""
    raise HTTPException(status_code=500, detail="This is a test error")

# Startup event
@app.on_event("startup")
async def startup_event():
    """Execute on application startup"""
    logger.info("=" * 50)
    logger.info("Expense Tracker API Starting...")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"Company ID: {os.getenv('COMPANY_ID', 2)}")
    logger.info(f"Database: {'Connected' if DB_READY else 'Disconnected'}")
    logger.info(f"Upload Directory: {os.path.abspath('uploads')}")
    logger.info("=" * 50)
    
    # Create default tags only when DB is available.
    if not DB_READY:
        logger.warning("Skipping default tag initialization because database is unavailable")
        return

    try:
        from app.services.tag_service import TagService
        db = next(get_db())
        tag_service = TagService(db)
        tag_service.create_default_tags(company_id=2)
        logger.info("Default tags initialized")
    except Exception as e:
        logger.error(f"Error creating default tags: {str(e)}")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Execute on application shutdown"""
    logger.info("=" * 50)
    logger.info("Expense Tracker API Shutting Down...")
    logger.info("=" * 50)

# Run the application
if __name__ == "__main__":
    import uvicorn
    
    # Get port from environment or use default
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Starting server on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,  # Enable auto-reload in development
        log_level="info",
        workers=1  # Number of worker processes
    )