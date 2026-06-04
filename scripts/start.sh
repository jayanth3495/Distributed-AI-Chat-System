#!/bin/bash

# ============================================================================
# AI Chat Backend - Docker Startup Script
# ============================================================================
# Usage: ./scripts/start.sh [options]
#
# Options:
#   --build     Build Docker images before starting
#   --clean     Remove volumes and start fresh
#   --prod      Production mode (uses existing .env.production)
#   --logs      Tail logs after startup
#   --help      Show this help message

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
ENV_FILE="${PROJECT_DIR}/.env"
DOCKER_COMPOSE_FILE="${PROJECT_DIR}/docker-compose.yml"

# Default options
BUILD_IMAGES=false
CLEAN_VOLUMES=false
PRODUCTION_MODE=false
FOLLOW_LOGS=false

# Functions
print_header() {
    echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ $1${NC}"
}

show_help() {
    grep "^#" "$0" | head -20
    exit 0
}

check_prerequisites() {
    print_header "Checking Prerequisites"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed"
        echo "Please install Docker from https://www.docker.com/products/docker-desktop"
        exit 1
    fi
    print_success "Docker is installed"
    
    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_error "Docker Compose is not installed"
        echo "Please install Docker Compose"
        exit 1
    fi
    print_success "Docker Compose is installed"
    
    # Check .env file
    if [ ! -f "$ENV_FILE" ]; then
        print_warning ".env file not found, creating from .env.example"
        if [ ! -f "${PROJECT_DIR}/.env.example" ]; then
            print_error ".env.example not found"
            exit 1
        fi
        cp "${PROJECT_DIR}/.env.example" "$ENV_FILE"
        print_info "Created .env file - please review and update secrets before running"
    else
        print_success ".env file exists"
    fi
    
    # Check docker-compose.yml
    if [ ! -f "$DOCKER_COMPOSE_FILE" ]; then
        print_error "docker-compose.yml not found in $PROJECT_DIR"
        exit 1
    fi
    print_success "docker-compose.yml found"
}

validate_environment() {
    print_header "Validating Environment"
    
    # Check required environment variables
    source "$ENV_FILE"
    
    if [ -z "$JWT_SECRET" ] || [ "$JWT_SECRET" == "your-super-secret-key-change-in-production-use-secrets-module" ]; then
        print_warning "JWT_SECRET is using default value - please change for production"
    fi
    
    if [ -z "$DB_PASSWORD" ] || [ "$DB_PASSWORD" == "your-secure-password-change-me" ]; then
        print_warning "DB_PASSWORD is using default value - please change for production"
    fi
    
    if [ "$AI_PROVIDER" == "openai" ] && ([ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" == "sk-your-openai-api-key-here" ]); then
        print_warning "OPENAI_API_KEY is not set - OpenAI provider will not work"
    fi
    
    print_success "Environment validation complete"
}

clean_volumes() {
    print_header "Cleaning Volumes"
    
    read -p "Are you sure you want to remove all volumes? This will delete all data. (yes/no): " -r
    if [[ $REPLY =~ ^yes$ ]]; then
        print_info "Stopping containers..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" down || true
        
        print_info "Removing volumes..."
        docker volume rm ai-chat-postgres ai-chat-redis || true
        print_success "Volumes cleaned"
    else
        print_info "Cleanup cancelled"
    fi
}

build_images() {
    print_header "Building Docker Images"
    
    print_info "Building FastAPI backend..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" build backend
    print_success "Backend image built"
    
    print_info "Building AI worker..."
    docker-compose -f "$DOCKER_COMPOSE_FILE" build ai-worker
    print_success "AI worker image built"
}

start_services() {
    print_header "Starting Services"
    
    print_info "Starting containers..."
    
    if [ "$BUILD_IMAGES" = true ]; then
        docker-compose -f "$DOCKER_COMPOSE_FILE" up --build -d
    else
        docker-compose -f "$DOCKER_COMPOSE_FILE" up -d
    fi
    
    print_success "Containers started"
}

wait_for_services() {
    print_header "Waiting for Services to be Ready"
    
    local max_attempts=30
    local attempt=0
    
    # Wait for backend
    print_info "Waiting for backend (http://localhost:8000/health)..."
    while [ $attempt -lt $max_attempts ]; do
        if curl -f http://localhost:8000/health &> /dev/null; then
            print_success "Backend is ready"
            break
        fi
        attempt=$((attempt + 1))
        echo -n "."
        sleep 2
    done
    
    if [ $attempt -eq $max_attempts ]; then
        print_error "Backend failed to become ready"
        exit 1
    fi
    
    # Wait for Prometheus metrics
    print_info "Waiting for metrics endpoint (http://localhost:8000/metrics)..."
    if curl -f http://localhost:8000/metrics &> /dev/null; then
        print_success "Metrics endpoint is ready"
    fi
}

show_endpoints() {
    print_header "Service Endpoints"
    
    echo -e "${GREEN}Backend API:${NC}"
    echo "  • REST API: http://localhost:8000"
    echo "  • Health Check: http://localhost:8000/health"
    echo "  • Metrics: http://localhost:8000/metrics"
    echo "  • API Docs (Swagger): http://localhost:8000/docs"
    echo "  • API Docs (ReDoc): http://localhost:8000/redoc"
    echo ""
    echo -e "${GREEN}WebSocket:${NC}"
    echo "  • WS Endpoint: ws://localhost:8000/ws"
    echo ""
    echo -e "${GREEN}Database:${NC}"
    echo "  • PostgreSQL: localhost:5432"
    echo "  • Database: ai_chat"
    echo ""
    echo -e "${GREEN}Cache:${NC}"
    echo "  • Redis: localhost:6379"
    echo ""
    echo -e "${GREEN}Services:${NC}"
    echo "  • Backend: http://localhost:8000"
    echo "  • Database: postgres://postgres:${DB_PASSWORD}@localhost:5432/ai_chat"
    echo "  • Redis: redis://localhost:6379"
}

show_commands() {
    print_header "Useful Commands"
    
    echo -e "${BLUE}View logs:${NC}"
    echo "  docker-compose -f docker-compose.yml logs -f backend"
    echo "  docker-compose -f docker-compose.yml logs -f ai-worker"
    echo ""
    echo -e "${BLUE}Enter container shell:${NC}"
    echo "  docker-compose -f docker-compose.yml exec backend /bin/bash"
    echo ""
    echo -e "${BLUE}Run database migrations:${NC}"
    echo "  docker-compose -f docker-compose.yml exec backend alembic upgrade head"
    echo ""
    echo -e "${BLUE}Stop services:${NC}"
    echo "  docker-compose -f docker-compose.yml down"
    echo ""
    echo -e "${BLUE}Restart services:${NC}"
    echo "  docker-compose -f docker-compose.yml restart"
}

# Main
main() {
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --build)
                BUILD_IMAGES=true
                shift
                ;;
            --clean)
                CLEAN_VOLUMES=true
                shift
                ;;
            --prod)
                PRODUCTION_MODE=true
                ENV_FILE="${PROJECT_DIR}/.env.production"
                shift
                ;;
            --logs)
                FOLLOW_LOGS=true
                shift
                ;;
            --help)
                show_help
                ;;
            *)
                print_error "Unknown option: $1"
                show_help
                ;;
        esac
    done
    
    cd "$PROJECT_DIR"
    
    check_prerequisites
    validate_environment
    
    if [ "$CLEAN_VOLUMES" = true ]; then
        clean_volumes
    fi
    
    start_services
    
    # Give containers a moment to start
    sleep 2
    
    wait_for_services
    
    show_endpoints
    show_commands
    
    print_header "Startup Complete!"
    echo -e "${GREEN}✓ All services are running${NC}"
    
    if [ "$FOLLOW_LOGS" = true ]; then
        print_info "Following logs (press Ctrl+C to stop)..."
        docker-compose -f "$DOCKER_COMPOSE_FILE" logs -f
    fi
}

# Run main function
main "$@"
