#!/bin/bash

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Expense Tracker - Docker Test Setup   ${NC}"
echo -e "${BLUE}========================================${NC}"

# Check Docker
echo -e "\n${YELLOW}[1/6] Checking Docker installation...${NC}"
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Docker is not installed. Please install Docker first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker is installed${NC}"

# Check Docker Compose
echo -e "\n${YELLOW}[2/6] Checking Docker Compose...${NC}"
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}Docker Compose is not installed. Please install Docker Compose first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker Compose is installed${NC}"

# Stop existing containers
echo -e "\n${YELLOW}[3/6] Stopping existing containers...${NC}"
docker-compose down -v 2>/dev/null
echo -e "${GREEN}✓ Existing containers stopped${NC}"

# Build images
echo -e "\n${YELLOW}[4/6] Building Docker images...${NC}"
docker-compose build --no-cache
echo -e "${GREEN}✓ Docker images built${NC}"

# Start containers
echo -e "\n${YELLOW}[5/6] Starting containers...${NC}"
docker-compose up -d
echo -e "${GREEN}✓ Containers started${NC}"

# Wait for services to be ready
echo -e "\n${YELLOW}[6/6] Waiting for services to be ready...${NC}"
sleep 10

# Check if containers are running
if [ "$(docker ps -q -f name=expense_tracker_api)" ] && [ "$(docker ps -q -f name=expense_tracker_db)" ]; then
    echo -e "${GREEN}✓ All services are running${NC}"
else
    echo -e "${RED}✗ Some services failed to start${NC}"
    docker-compose logs
    exit 1
fi

echo -e "\n${BLUE}========================================${NC}"
echo -e "${GREEN}  Setup Complete! 🚀${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "\n${YELLOW}Services:${NC}"
echo -e "  • API: ${GREEN}http://localhost:8000${NC}"
echo -e "  • API Docs: ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  • API ReDoc: ${GREEN}http://localhost:8000/redoc${NC}"
echo -e "  • Health: ${GREEN}http://localhost:8000/health${NC}"
echo -e "  • pgAdmin: ${GREEN}http://localhost:5050${NC}"
echo -e "    - Email: admin@bizwy.com"
echo -e "    - Password: admin123"
echo -e "\n${YELLOW}Database:${NC}"
echo -e "  • Host: localhost"
echo -e "  • Port: 5432"
echo -e "  • Database: expense_tracker"
echo -e "  • User: postgres"
echo -e "  • Password: Saketh12@"
echo -e "\n${YELLOW}Useful Commands:${NC}"
echo -e "  • View logs: ${BLUE}docker-compose logs -f api${NC}"
echo -e "  • Stop: ${BLUE}docker-compose down${NC}"
echo -e "  • Restart: ${BLUE}docker-compose restart${NC}"
echo -e "  • Shell: ${BLUE}docker exec -it expense_tracker_api bash${NC}"
