
import logging

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Request,
    Response
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.config import (
    APP_NAME,
    APP_VERSION,
    APP_DESCRIPTION,
    ALLOWED_ORIGINS,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    VALID_CLAIM_STATUSES
)

from backend.schemas import (
    AskRequest,
    AskResponse,
    ClaimsResponse,
    DocumentsResponse,
    HealthResponse
)

from backend.services import HealthcareService


# Logging configuration

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Application startup and shutdown

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Healthcare Multi-Agent API")

    app.state.service = HealthcareService()

    logger.info("Healthcare API started successfully")

    try:

        yield

    finally:

        logger.info("Shutting down Healthcare API")

        app.state.service = None


# Create FastAPI application

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)


# CORS configuration

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


# Retrieve initialized service

def get_service(request: Request):

    service = getattr(
        request.app.state,
        "service",
        None
    )

    if service is None:

        raise HTTPException(
            status_code=503,
            detail="Healthcare service is unavailable"
        )

    return service


# Root endpoint

@app.get(
    "/",
    tags=["Application"]
)
def root():

    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "message": (
            "Welcome to the Healthcare "
            "Multi-Agent RAG API"
        ),
        "data_type": "Synthetic demonstration data",
        "endpoints": {
            "chatbot": "POST /ask",
            "claims": "GET /claims",
            "documents": "GET /documents",
            "health": "GET /health",
            "swagger": "/docs"
        }
    }


# Chatbot endpoint

@app.post(
    "/ask",
    response_model=AskResponse,
    tags=["Chatbot"],
    summary="Ask a healthcare insurance question"
)
def ask_question(
    payload: AskRequest,
    request: Request,
    response: Response
):

    service = get_service(request)

    result = service.ask(
        payload.question
    )

    if result.status == "error":

        response.status_code = 500

    return result


# Claims endpoint

@app.get(
    "/claims",
    response_model=ClaimsResponse,
    tags=["Claims"],
    summary="Retrieve and filter insurance claims"
)
def get_claims(
    request: Request,

    status: Annotated[
        str | None,
        Query(
            description=(
                "Approved, Pending or Rejected"
            )
        )
    ] = None,

    patient_id: Annotated[
        str | None,
        Query(
            pattern=r"^[Pp][0-9]+$",
            max_length=20
        )
    ] = None,

    policy_id: Annotated[
        str | None,
        Query(
            pattern=r"^[Pp][Oo][Ll][0-9]+$",
            max_length=20
        )
    ] = None,

    page: Annotated[
        int,
        Query(ge=1)
    ] = 1,

    page_size: Annotated[
        int,
        Query(
            ge=1,
            le=MAX_PAGE_SIZE
        )
    ] = DEFAULT_PAGE_SIZE

):

    service = get_service(request)

    if status is not None:

        status = status.strip().title()

        if status not in VALID_CLAIM_STATUSES:

            raise HTTPException(
                status_code=422,
                detail=(
                    "Invalid claim status. "
                    "Use Approved, Pending or Rejected."
                )
            )

    try:

        return service.get_claims(
            status=status,
            patient_id=patient_id,
            policy_id=policy_id,
            page=page,
            page_size=page_size
        )

    except Exception:

        logger.exception(
            "Unable to retrieve claim records"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve claim records"
        )


# Documents endpoint

@app.get(
    "/documents",
    response_model=DocumentsResponse,
    tags=["Documents"],
    summary="List available healthcare documents"
)
def get_documents(request: Request):

    service = get_service(request)

    try:

        return service.get_documents()

    except Exception:

        logger.exception(
            "Unable to retrieve documents"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve documents"
        )


# Health endpoint

@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Application"],
    summary="Check application health"
)
def get_health(
    request: Request,
    response: Response
):

    service = get_service(request)

    result = service.get_health()

    if result.status == "unhealthy":

        response.status_code = 503

    return result


# Global exception handler

@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception
):

    logger.error(
        "Unhandled application exception",
        exc_info=(
            type(exc),
            exc,
            exc.__traceback__
        )
    )

    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": (
                "An unexpected server error occurred"
            )
        }
    )
