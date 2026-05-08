#!/bin/bash

# API Test Script
BASE_URL="http://localhost:8000/api/v1"
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}========================================${NC}"
echo -e "${YELLOW}  Testing Expense Tracker API${NC}"
echo -e "${YELLOW}========================================${NC}"

# Function to test endpoint
test_endpoint() {
    local method=$1
    local endpoint=$2
    local data=$3
    local description=$4
    
    echo -e "\n${YELLOW}Testing: ${description}${NC}"
    echo -e "  ${method} ${endpoint}"
    
    if [ -z "$data" ]; then
        response=$(curl -s -X ${method} "${BASE_URL}${endpoint}" \
            -H "Content-Type: application/json")
    else
        response=$(curl -s -X ${method} "${BASE_URL}${endpoint}" \
            -H "Content-Type: application/json" \
            -d "${data}")
    fi
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Response:${NC}"
        echo "$response" | python3 -m json.tool 2>/dev/null || echo "$response"
    else
        echo -e "${RED}✗ Failed${NC}"
    fi
}

# 1. Health Check
echo -e "\n${YELLOW}=== Health Check ===${NC}"
curl -s http://localhost:8000/health | python3 -m json.tool

# 2. Test Tags API
echo -e "\n${YELLOW}=== Tags API Tests ===${NC}"

# List tags
test_endpoint "GET" "/tags/" "" "List all tags"

# Create a tag
test_endpoint "POST" "/tags/" \
    '{"name": "Test Category", "description": "Test description"}' \
    "Create new tag"

# 3. Test Executives API
echo -e "\n${YELLOW}=== Executives API Tests ===${NC}"

# List executives
test_endpoint "GET" "/executives/" "" "List all executives"

# Create executive
test_endpoint "POST" "/executives/" \
    '{
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "9876543210",
        "designation": "Manager"
    }' \
    "Create new executive"

# 4. Test Expenses API
echo -e "\n${YELLOW}=== Expenses API Tests ===${NC}"

# Generate today's date
TODAY=$(date +%Y-%m-%d)

# Create expense
test_endpoint "POST" "/expenses/" \
    "{
        \"bill_name\": \"Test Office Supplies\",
        \"bill_number\": \"BILL-001\",
        \"total_amount\": 1500.00,
        \"bill_date\": \"${TODAY}\",
        \"transaction_type\": \"OUT\",
        \"description\": \"Test expense\",
        \"vendor_name\": \"Test Vendor\",
        \"executive_id\": 1,
        \"tag_id\": 1
    }" \
    "Create new expense"

# List expenses
test_endpoint "GET" "/expenses/?page=1&page_size=5" "" "List expenses"

# 5. Test Wallet API
echo -e "\n${YELLOW}=== Wallet API Tests ===${NC}"

# Get wallet balance
test_endpoint "GET" "/wallet/balance" "" "Get wallet balance"

# Get wallet summary
test_endpoint "GET" "/wallet/summary" "" "Get wallet summary"

# Get recent transactions
test_endpoint "GET" "/wallet/recent?limit=5" "" "Get recent transactions"

# 6. Test Dashboard API
echo -e "\n${YELLOW}=== Dashboard API Tests ===${NC}"

# Get dashboard summary
test_endpoint "GET" "/dashboard/summary" "" "Get dashboard summary"

# Get recent transactions
test_endpoint "GET" "/dashboard/recent-transactions" "" "Get dashboard recent transactions"

# Get category breakdown
test_endpoint "GET" "/dashboard/category-breakdown" "" "Get category breakdown"

echo -e "\n${YELLOW}========================================${NC}"
echo -e "${GREEN}  API Testing Complete! ✓${NC}"
echo -e "${YELLOW}========================================${NC}"
