# Test Guide - Backend Testing

This guide covers how to run the automated tests for the AIOutfit backend system. All tests are located in the `backend/test/` directory.

## 🚀 Quick Command Reference

**All commands should be run from the `backend/` directory.**

### Test Each File with Full Output (-s -vv)

```bash
# 1. Recommendations API
pdm run pytest test/test_recommendations.py -s -vv

# 2. Agent Flow (requires env vars)
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py -s -vv

# 3. Image Generation (requires API key)
GENERATE_OUTFIT_IMAGES=true OPENAI_API_KEY=your_key \
  pdm run pytest test/test_image_generation.py -s -vv

# 4. Base User Model
pdm run pytest test/test_base_user.py -s -vv

# 5. Blogger User Model
pdm run pytest test/test_blogger_user.py -s -vv

# 6. Retailer User Model
pdm run pytest test/test_retailer_user.py -s -vv

# Run ALL tests
pdm run pytest test/ -s -vv
```

### Test Individual Functions

```bash
# Example: Test specific function with full output
pdm run pytest test/test_agent_flow.py::test_agent_demo_full_journey -s -vv
```

**Key flags:**
- `-s`: Show print/output statements (essential for seeing results)
- `-vv`: Extra verbose output (shows detailed test information)

## Prerequisites

1. **Backend dependencies installed**:
   ```bash
   cd backend
   pdm install
   ```

2. **Environment setup**:
   - Tests use SQLite by default (can be configured via `SQLALCHEMY_DATABASE_URI`)
   - For image generation tests, set `OPENAI_API_KEY` and `GENERATE_OUTFIT_IMAGES=true`
   - For agent tests, optionally set `AGENT_ENABLED=true`, `AGENT_DEBUG=true`

3. **Install pytest** (if not already installed):
   ```bash
   pdm add pytest pytest-cov
   ```

## Running Tests

### Pytest Command Parameters

- `-s` or `--capture=no`: Show print statements and stdout (important for seeing test output)
- `-v` or `--verbose`: Verbose output (show test names)
- `-vv` or `-vvv`: Extra verbose (show more details)
- `-x` or `--exitfirst`: Stop on first failure
- `-k <expression>`: Run tests matching the expression

**Recommended flags for manual testing**: `-s -vv` (shows output + verbose)

### Quick Reference: Commands for Each Test File

#### 1. Test Recommendations API

```bash
# Run all recommendation tests
cd backend
pdm run pytest test/test_recommendations.py -s -vv

# Test daily mode basic functionality
pdm run pytest test/test_recommendations.py::test_recommendations_daily_basic -s -vv

# Test travel mode with packing list
pdm run pytest test/test_recommendations.py::test_recommendations_travel_returns_packing -s -vv
```

#### 2. Test Agent Flow (AI Agents)

```bash
# Run all agent flow tests (requires AGENT_ENABLED=true)
cd backend
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py -s -vv

# Test agent with virtual items and save
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py::test_agent_virtual_generate_and_save -s -vv

# Full journey demo (best for showing complete workflow)
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py::test_agent_demo_full_journey -s -vv
```

#### 3. Test Image Generation (requires OpenAI API key)

```bash
# Run all image generation tests
cd backend
GENERATE_OUTFIT_IMAGES=true OPENAI_API_KEY=your_key_here \
  pdm run pytest test/test_image_generation.py -s -vv

# Test single outfit image generation
GENERATE_OUTFIT_IMAGES=true OPENAI_API_KEY=your_key_here \
  pdm run pytest test/test_image_generation.py::test_image_generation_single_outfit -s -vv

# Test graceful failure without API key
pdm run pytest test/test_image_generation.py::test_image_generation_without_api_key -s -vv
```

#### 4. Test Base User Model

```bash
# Run all base user tests
cd backend
pdm run pytest test/test_base_user.py -s -vv

# Test user CRUD operations
pdm run pytest test/test_base_user.py::test_base_user_crud -s -vv
```

#### 5. Test Blogger User Model

```bash
# Run all blogger user tests
cd backend
pdm run pytest test/test_blogger_user.py -s -vv

# Test blogger user CRUD
pdm run pytest test/test_blogger_user.py::test_blogger_user_crud -s -vv
```

#### 6. Test Retailer User Model

```bash
# Run all retailer user tests
cd backend
pdm run pytest test/test_retailer_user.py -s -vv

# Test subscription status and upgrade
pdm run pytest test/test_retailer_user.py::test_subscription_status_and_upgrade -s -vv

# Test dictionary output
pdm run pytest test/test_retailer_user.py::test_to_dict_output -s -vv
```

### Run All Tests

```bash
cd backend
pdm run pytest test/ -s -vv
```

Or with virtual environment activated:
```bash
cd backend
pdm shell
pytest test/ -s -vv
```

### Run Specific Test Categories

```bash
# Run all user model tests
pdm run pytest test/test_base_user.py test/test_blogger_user.py test/test_retailer_user.py -s -vv

# Run all API tests (without agent/image generation)
pdm run pytest test/test_recommendations.py -s -vv

# Run all tests except image generation (to avoid API costs)
pdm run pytest test/ -s -vv -k "not image_generation"
```

### Run Specific Test Files

```bash
# Test recommendation API
pdm run pytest test/test_recommendations.py -v

# Test agent flow
pdm run pytest test/test_agent_flow.py -v -s

# Test image generation
pdm run pytest test/test_image_generation.py -v

# Test user models
pdm run pytest test/test_base_user.py -v
pdm run pytest test/test_blogger_user.py -v
pdm run pytest test/test_retailer_user.py -v
```

### Run Specific Test Functions

```bash
# Run a single test function
pdm run pytest test/test_recommendations.py::test_recommendations_daily_basic -v

# Run agent demo test
pdm run pytest test/test_agent_flow.py::test_agent_demo_full_journey -v -s
```

## Test Files Overview

### 1. `test_recommendations.py` - Recommendation API Tests

Tests the core recommendation engine endpoints.

#### Test: `test_recommendations_daily_basic`
- **Purpose**: Tests basic daily mode recommendation functionality
- **What it does**:
  - Seeds test inventory (Basic Tee, Slim Pants, Casual Shoes, Denim Jacket)
  - Sends POST request to `/recommendations/` with daily mode
  - Validates response structure (results, weather, outfit format)
  - Checks that outfits contain at least 2 items

**Run it**:
```bash
pdm run pytest test/test_recommendations.py::test_recommendations_daily_basic -v
```

**Expected output**:
- Status code 200
- Response contains `client_req_id`, `results` (list), `weather` (dict)
- Each outfit has `items` (list), `price` (number)
- Optional fields: `violations`, `explanation`, `score`

#### Test: `test_recommendations_travel_returns_packing`
- **Purpose**: Tests travel mode with packing list generation
- **What it does**:
  - Seeds test inventory
  - Sends POST request with `mode: "travel"` and `duration_days: 3`
  - Validates that response includes `packing` list

**Run it**:
```bash
pdm run pytest test/test_recommendations.py::test_recommendations_travel_returns_packing -v
```

**Expected output**:
- Status code 200
- Response contains `results` and `packing` (list)

---

### 2. `test_agent_flow.py` - AI Agent Integration Tests

Tests the LangChain-based agent system and end-to-end workflows.

#### Test: `test_agent_virtual_generate_and_save`
- **Purpose**: Tests agent with virtual items (no catalog dependency)
- **Environment variables needed**:
  ```bash
  export AGENT_ENABLED=true
  export AGENT_VIRTUAL_ITEMS=true
  export AGENT_DEBUG=true
  ```
- **What it does**:
  1. Creates a test user in database
  2. Requests daily recommendation with agent enabled
  3. Validates outfit generation
  4. Saves selected outfit via `/recommendations/select` endpoint
  5. Verifies outfit is persisted in `OutfitSelection` table

**Run it**:
```bash
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py::test_agent_virtual_generate_and_save -v -s
```

#### Test: `test_agent_demo_full_journey`
- **Purpose**: Comprehensive end-to-end demo showing Perception/Decision/Interaction
- **Best for**: Demonstrating full system capabilities to tutors/instructors
- **Environment variables needed**:
  ```bash
  export AGENT_ENABLED=true
  export AGENT_VIRTUAL_ITEMS=true
  export AGENT_DEBUG=true
  ```
- **What it demonstrates**:
  1. **Perception**: Context ingestion (location, date, activities, budget)
  2. **Decision**: Outfit generation with explanations and scores
  3. **Sensitivity**: How recommendations change with different budgets
  4. **Task Planning**: Travel mode with packing list generation
  5. **Interaction**: Saving selections to database

**Run it**:
```bash
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true AGENT_DEBUG=true \
  pdm run pytest test/test_agent_flow.py::test_agent_demo_full_journey -v -s
```

**Expected output** (with `-s` flag):
- Detailed print statements showing each step
- Weather information
- Generated items with explanations
- Packing list for travel mode
- Saved selection IDs

---

### 3. `test_image_generation.py` - Image Generation Tests

Tests DALL-E 3 image generation functionality (requires OpenAI API key).

#### Test: `test_image_generation_single_outfit`
- **Purpose**: Tests image generation for a single outfit
- **Requirements**:
  - `OPENAI_API_KEY` environment variable set
  - `GENERATE_OUTFIT_IMAGES=true`
- **Cost**: This test will make actual API calls and incur costs (~$0.02-0.04)
- **What it does**:
  - Creates a test outfit (White T-Shirt, Slim Jeans, White Sneakers)
  - Calls `generate_outfit_image()` function
  - Validates that a valid image URL is returned

**Run it**:
```bash
GENERATE_OUTFIT_IMAGES=true OPENAI_API_KEY=your_key_here \
  pdm run pytest test/test_image_generation.py::test_image_generation_single_outfit -v -s
```

**Note**: Test will be skipped automatically if environment variables are not set.

#### Test: `test_image_generation_without_api_key`
- **Purpose**: Tests graceful failure when API key is missing
- **What it does**:
  - Temporarily removes API key
  - Attempts image generation
  - Verifies function returns `None` gracefully

**Run it**:
```bash
pdm run pytest test/test_image_generation.py::test_image_generation_without_api_key -v
```

---

### 4. `test_base_user.py` - Base User Model Tests

Tests the BaseUser model functionality.

#### Test: `test_base_user_crud`
- **Purpose**: Tests CRUD operations for BaseUser
- **What it tests**:
  - User creation with email and password
  - Password hashing and verification
  - Contact info updates (email, display name)
  - Locale and timezone updates
  - Account status changes (activate/deactivate)
  - Last login tracking

**Run it**:
```bash
pdm run pytest test/test_base_user.py::test_base_user_crud -v
```

---

### 5. `test_blogger_user.py` - Blogger User Model Tests

Tests the BloggerUser model (extends BaseUser).

#### Test: `test_blogger_user_crud`
- **Purpose**: Tests blogger-specific functionality
- **What it tests**:
  - User creation with preferred dress codes and exclusions
  - Adding preferred dress codes
  - Adding exclusions
  - Sharing outfits (incrementing counter)

**Run it**:
```bash
pdm run pytest test/test_blogger_user.py::test_blogger_user_crud -v
```

---

### 6. `test_retailer_user.py` - Retailer User Model Tests

Tests the RetailerUser model (extends BaseUser).

#### Test: `test_subscription_status_and_upgrade`
- **Purpose**: Tests subscription management
- **What it tests**:
  - Subscription status checking
  - Subscription tier upgrades
  - Expiration date handling

#### Test: `test_to_dict_output`
- **Purpose**: Tests dictionary serialization
- **What it tests**:
  - `to_dict()` method returns correct structure
  - All retailer-specific fields are included

**Run it**:
```bash
pdm run pytest test/test_retailer_user.py -v
```

---

## Test Configuration (`conftest.py`)

The test configuration provides:

- **`test_app` fixture**: Creates a Flask test application
- **Database**: Uses SQLite by default (`sqlite:///local.db`)
  - Can be overridden with `SQLALCHEMY_DATABASE_URI` environment variable
  - Database persists between tests by default (set `KEEP_TEST_DB=false` to auto-cleanup)

### Customizing Test Database

```bash
# Use PostgreSQL for tests
SQLALCHEMY_DATABASE_URI=postgresql://user:pass@localhost/test_db \
  pdm run pytest test/ -v

# Auto-cleanup database after tests
KEEP_TEST_DB=false pdm run pytest test/ -v
```

---

## Running Tests with Coverage

Generate code coverage reports:

```bash
# Install coverage tool
pdm add pytest-cov

# Run tests with coverage
pdm run pytest test/ --cov=app --cov-report=html --cov-report=term

# View HTML report
# Open htmlcov/index.html in browser
```

---

## Test Data

### Inventory Seeding

Tests automatically seed a basic inventory:
- **Basic Tee** (top, white, $19.9)
- **Slim Pants** (pants, black, $39.9)
- **Casual Shoes** (shoes, white, $49.9)
- **Denim Jacket** (outer, blue, $59.9)

### Test Users

Tests create temporary users with:
- Email: `test+{timestamp}@test.com` (to avoid conflicts)
- Default password: Various (see individual tests)

---

## Common Issues and Solutions

### Issue: Database locked errors

**Solution**: Tests are running in parallel or previous test didn't cleanup
```bash
# Use sequential test execution
pdm run pytest test/ -v -x
```

### Issue: Agent tests fail

**Solution**: Ensure environment variables are set
```bash
AGENT_ENABLED=true AGENT_VIRTUAL_ITEMS=true \
  pdm run pytest test/test_agent_flow.py -v
```

### Issue: Image generation tests skipped

**Solution**: This is expected if `GENERATE_OUTFIT_IMAGES` is not set
- Set `GENERATE_OUTFIT_IMAGES=true` and `OPENAI_API_KEY` to run these tests
- Tests are skipped gracefully if not configured

### Issue: Import errors

**Solution**: Ensure you're in the backend directory and dependencies are installed
```bash
cd backend
pdm install
pdm run pytest test/
```

---

## Integration with CI/CD

Example GitHub Actions workflow:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.12'
      - name: Install PDM
        run: pip install pdm
      - name: Install dependencies
        run: cd backend && pdm install
      - name: Run tests
        run: cd backend && pdm run pytest test/ -v
        env:
          SQLALCHEMY_DATABASE_URI: sqlite:///test.db
```

---

## Quick Test Checklist

Before committing code, run:

```bash
# 1. Basic recommendation tests
pdm run pytest test/test_recommendations.py -v

# 2. User model tests
pdm run pytest test/test_base_user.py test/test_blogger_user.py test/test_retailer_user.py -v

# 3. All tests (without agent/image generation)
pdm run pytest test/test_recommendations.py test/test_base_user.py test/test_blogger_user.py test/test_retailer_user.py -v
```

For full system test (requires API keys):
```bash
# Set environment variables
export AGENT_ENABLED=true
export AGENT_VIRTUAL_ITEMS=true
export AGENT_DEBUG=true

# Run all tests
pdm run pytest test/ -v -s
```

---

Happy testing! 🚀
