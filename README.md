# FastAPI Application Structure

- app/
  - main.py         # FastAPI app instance and routes
- tests/
  - test_main.py    # Pytest tests for the API
- requirements.txt  # Python dependencies
- pytest.ini        # Pytest configuration

## How to Run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the server:
   ```bash
   uvicorn app.main:app --reload
   ```
3. Run tests:
   ```bash
   pytest
   ```
