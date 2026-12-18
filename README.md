# QuantEdge — Football MVP

A manual-odds football pricing calculator. This MVP is an educational analytics tool, not a betting recommendation engine.

## Stack
- Frontend: React + TypeScript + Vite
- Backend: Python + FastAPI
- Tests: pytest

## Features
- Decimal odds to implied break-even probability
- 1X2 market overround
- Proportional no-vig normalization
- Model probability vs normalized market probability
- Expected value (EV)
- Quarter-Kelly stake estimate with configurable bankroll
- Input validation and explanatory notes

## Run locally

### 1) Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs

### 2) Frontend
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the URL printed by Vite (usually http://localhost:5173).

The frontend calls the API at `http://127.0.0.1:8000`. Override with a `.env` file:
```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Example
For a 1X2 market:
- Home odds: 1.85
- Draw odds: 3.75
- Away odds: 4.20

The API calculates raw implied probabilities, overround and proportional normalized probabilities. Enter a model probability for one outcome and bankroll to calculate EV and quarter Kelly.

## Important assumptions
- Proportional normalization is a simple baseline for removing overround; it is not guaranteed to recover true probabilities.
- EV and Kelly are only as reliable as the model probability supplied by the user.
- Quarter Kelly is calculated as 25% of full Kelly and is floored at zero when EV is non-positive.
- The MVP assumes decimal odds and a single, mutually exclusive 1X2 market.
- No live odds, predictions, automated betting, or persistence are included.

## Project structure
```text
quantedge/
  backend/
    app/main.py
    requirements.txt
    tests/test_calculations.py
  frontend/
    index.html
    package.json
    tsconfig.json
    vite.config.ts
    src/
      main.tsx
      App.tsx
      styles.css
      api.ts
      types.ts
```
