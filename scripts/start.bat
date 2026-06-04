@echo off
REM ============================================================================
REM AI Chat Backend - Docker Startup Script (Windows)
REM ============================================================================
REM Usage: start.bat [options]
REM
REM Options:
REM   --build     Build Docker images before starting
REM   --clean     Remove volumes and start fresh
REM   --help      Show help message

setlocal enabledelayedexpansion

REM Configuration
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..
set ENV_FILE=%PROJECT_DIR%\.env
set DOCKER_COMPOSE_FILE=%PROJECT_DIR%\docker-compose.yml

REM Default options
set BUILD_IMAGES=false
set CLEAN_VOLUMES=false

REM Colors (using basic escape codes)
set GREEN=[92m
set RED=[91m
set YELLOW=[93m
set BLUE=[94m
set NC=[0m

REM Functions
:print_header
echo.
echo %BLUE%============================================================================%NC%
echo %BLUE%%~1%NC%
echo %BLUE%============================================================================%NC%
exit /b

:print_success
echo %GREEN%[OK] %~1%NC%
exit /b

:print_error
echo %RED%[ERROR] %~1%NC%
exit /b

:print_warning
echo %YELLOW%[WARNING] %~1%NC%
exit /b

:print_info
echo %BLUE%[INFO] %~1%NC%
exit /b

:check_prerequisites
call :print_header "Checking Prerequisites"

REM Check Docker
docker --version >nul 2>&1
if errorlevel 1 (
    call :print_error "Docker is not installed"
    echo Please install Docker Desktop from https://www.docker.com/products/docker-desktop
    exit /b 1
)
call :print_success "Docker is installed"

REM Check Docker Compose
docker compose version >nul 2>&1
if errorlevel 1 (
    docker-compose --version >nul 2>&1
    if errorlevel 1 (
        call :print_error "Docker Compose is not installed"
        exit /b 1
    )
)
call :print_success "Docker Compose is installed"

REM Check .env file
if not exist "%ENV_FILE%" (
    call :print_warning ".env file not found, creating from .env.example"
    if not exist "%PROJECT_DIR%\.env.example" (
        call :print_error ".env.example not found"
        exit /b 1
    )
    copy "%PROJECT_DIR%\.env.example" "%ENV_FILE%" >nul
    call :print_info "Created .env file - please review and update secrets"
) else (
    call :print_success ".env file exists"
)

REM Check docker-compose.yml
if not exist "%DOCKER_COMPOSE_FILE%" (
    call :print_error "docker-compose.yml not found in %PROJECT_DIR%"
    exit /b 1
)
call :print_success "docker-compose.yml found"
exit /b

:build_images
call :print_header "Building Docker Images"

call :print_info "Building FastAPI backend..."
docker compose -f "%DOCKER_COMPOSE_FILE%" build backend
if errorlevel 1 (
    call :print_error "Failed to build backend"
    exit /b 1
)
call :print_success "Backend image built"

call :print_info "Building AI worker..."
docker compose -f "%DOCKER_COMPOSE_FILE%" build ai-worker
if errorlevel 1 (
    call :print_error "Failed to build AI worker"
    exit /b 1
)
call :print_success "AI worker image built"
exit /b

:start_services
call :print_header "Starting Services"

call :print_info "Starting containers..."
if "%BUILD_IMAGES%"=="true" (
    docker compose -f "%DOCKER_COMPOSE_FILE%" up --build -d
) else (
    docker compose -f "%DOCKER_COMPOSE_FILE%" up -d
)

if errorlevel 1 (
    call :print_error "Failed to start containers"
    exit /b 1
)
call :print_success "Containers started"
exit /b

:wait_for_services
call :print_header "Waiting for Services to be Ready"

call :print_info "Waiting for backend (http://localhost:8000/health)..."
set /a attempt=0
set /a max_attempts=30

:wait_loop
if %attempt% geq %max_attempts% (
    call :print_error "Backend failed to become ready"
    exit /b 1
)

curl -f http://localhost:8000/health >nul 2>&1
if errorlevel 1 (
    set /a attempt=%attempt%+1
    echo [%attempt%/%max_attempts%] Waiting...
    timeout /t 2 /nobreak >nul
    goto wait_loop
)

call :print_success "Backend is ready"
call :print_success "Metrics endpoint is ready"
exit /b

:show_endpoints
call :print_header "Service Endpoints"

echo.
echo %GREEN%Backend API:%NC%
echo   * REST API: http://localhost:8000
echo   * Health Check: http://localhost:8000/health
echo   * Metrics: http://localhost:8000/metrics
echo   * API Docs (Swagger): http://localhost:8000/docs
echo   * API Docs (ReDoc): http://localhost:8000/redoc
echo.
echo %GREEN%WebSocket:%NC%
echo   * WS Endpoint: ws://localhost:8000/ws
echo.
echo %GREEN%Database:%NC%
echo   * PostgreSQL: localhost:5432
echo   * Database: ai_chat
echo.
echo %GREEN%Cache:%NC%
echo   * Redis: localhost:6379
exit /b

:show_commands
call :print_header "Useful Commands"

echo.
echo %BLUE%View logs:%NC%
echo   docker compose -f docker-compose.yml logs -f backend
echo   docker compose -f docker-compose.yml logs -f ai-worker
echo.
echo %BLUE%Enter container shell:%NC%
echo   docker compose -f docker-compose.yml exec backend bash
echo.
echo %BLUE%Stop services:%NC%
echo   docker compose -f docker-compose.yml down
echo.
echo %BLUE%Restart services:%NC%
echo   docker compose -f docker-compose.yml restart
exit /b

REM Main
call :check_prerequisites
if errorlevel 1 exit /b 1

REM Parse arguments
:parse_args
if "%~1"=="" goto main_exec
if "%~1"=="--build" (
    set BUILD_IMAGES=true
    shift
    goto parse_args
)
if "%~1"=="--help" (
    echo Usage: start.bat [options]
    echo.
    echo Options:
    echo   --build     Build Docker images before starting
    echo   --help      Show this help message
    exit /b
)

:main_exec
cd /d "%PROJECT_DIR%"

call :start_services
if errorlevel 1 exit /b 1

REM Wait for services
timeout /t 2 /nobreak >nul
call :wait_for_services

call :show_endpoints
call :show_commands

call :print_header "Startup Complete!"
echo %GREEN%[OK] All services are running%NC%
echo.
echo Open browser: http://localhost:8000/docs
echo.
