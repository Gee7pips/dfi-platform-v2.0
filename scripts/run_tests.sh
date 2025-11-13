#!/bin/bash
# Comprehensive test runner with coverage reporting

set -e

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}DFI Platform - Test Suite Runner${NC}"
echo -e "${GREEN}========================================${NC}"

# Set environment
export ENVIRONMENT=test
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Parse arguments
TEST_TYPE=${1:-all}
COVERAGE_THRESHOLD=${2:-80}

# Function to run tests
run_tests() {
    local test_path=$1
    local test_name=$2
    
    echo -e "\n${YELLOW}Running ${test_name}...${NC}"
    
    if pytest "$test_path" \
        --cov=src \
        --cov-report=html \
        --cov-report=term-missing \
        --cov-fail-under="$COVERAGE_THRESHOLD" \
        -v; then
        echo -e "${GREEN}✓ ${test_name} passed${NC}"
        return 0
    else
        echo -e "${RED}✗ ${test_name} failed${NC}"
        return 1
    fi
}

# Create test results directory
mkdir -p test_results
mkdir -p htmlcov

# Run tests based on type
case $TEST_TYPE in
    unit)
        echo -e "\n${GREEN}Running Unit Tests Only${NC}"
        run_tests "tests/unit" "Unit Tests"
        ;;
    
    integration)
        echo -e "\n${GREEN}Running Integration Tests Only${NC}"
        run_tests "tests/integration" "Integration Tests"
        ;;
    
    e2e)
        echo -e "\n${GREEN}Running E2E Tests Only${NC}"
        run_tests "tests/e2e" "E2E Tests"
        ;;
    
    fast)
        echo -e "\n${GREEN}Running Fast Tests (Unit Only)${NC}"
        pytest tests/unit -v -m "not slow"
        ;;
    
    slow)
        echo -e "\n${GREEN}Running Slow Tests${NC}"
        pytest tests/ -v -m "slow"
        ;;
    
    critical)
        echo -e "\n${GREEN}Running Critical Path Tests${NC}"
        pytest tests/ -v -m "not slow" --maxfail=1
        ;;
    
    all|*)
        echo -e "\n${GREEN}Running Complete Test Suite${NC}"
        
        # Run unit tests
        if ! run_tests "tests/unit" "Unit Tests"; then
            echo -e "${RED}Unit tests failed. Stopping.${NC}"
            exit 1
        fi
        
        # Run integration tests
        if ! run_tests "tests/integration" "Integration Tests"; then
            echo -e "${RED}Integration tests failed. Stopping.${NC}"
            exit 1
        fi
        
        # Run E2E tests if they exist
        if [ -d "tests/e2e" ] && [ "$(ls -A tests/e2e)" ]; then
            if ! run_tests "tests/e2e" "E2E Tests"; then
                echo -e "${RED}E2E tests failed.${NC}"
                exit 1
            fi
        fi
        
        # Generate combined coverage report
        echo -e "\n${GREEN}Generating Coverage Reports...${NC}"
        coverage combine 2>/dev/null || true
        coverage html
        coverage xml
        
        # Display coverage summary
        echo -e "\n${GREEN}Coverage Summary:${NC}"
        coverage report --skip-covered
        ;;
esac

# Check coverage threshold
COVERAGE=$(coverage report | grep TOTAL | awk '{print $4}' | sed 's/%//')
if [ -n "$COVERAGE" ]; then
    if (( $(echo "$COVERAGE < $COVERAGE_THRESHOLD" | bc -l) )); then
        echo -e "\n${RED}✗ Coverage ${COVERAGE}% is below threshold ${COVERAGE_THRESHOLD}%${NC}"
        exit 1
    else
        echo -e "\n${GREEN}✓ Coverage ${COVERAGE}% meets threshold ${COVERAGE_THRESHOLD}%${NC}"
    fi
fi

# Generate test report
echo -e "\n${GREEN}Test Report:${NC}"
echo -e "  HTML Coverage Report: ${YELLOW}file://$(pwd)/htmlcov/index.html${NC}"
echo -e "  XML Coverage Report: ${YELLOW}$(pwd)/coverage.xml${NC}"

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}All Tests Passed Successfully!${NC}"
echo -e "${GREEN}========================================${NC}"

exit 0
