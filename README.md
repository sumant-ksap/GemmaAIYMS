# Gemma AI Project

## Overview

This repository is a multi-service prototype for smart yard management and truck fitness auditing using AI. It combines:

- FastAPI backend endpoints for yard data lookup and truck fitness analysis
- Streamlit UI for interactive inspection and reporting
- Local CSV and MySQL data sources
- Ollama-powered `gemma4:e4b` AI for text and vision responses

## Project Components

- `main.py`
  - AI middleware endpoint for yard query handling
  - Uses `data/yard_data.csv` for trailer context
  - Sends prompts to the Ollama model configured in `.env`

- `imageserver.py`
  - Truck fitness analysis API
  - Reads multiple truck view images from MySQL and sends them to Ollama for vision analysis
  - Exposes `/v1/truck/full-fitness-report`

- `MainData.py`
  - Alternate implementation of a truck fitness / yard scan API
  - Also uses MySQL and Ollama for image-based analysis
  - Exposes `/v1/truck/full-fitness-report`

- `server.py`
  - Yard management AI server for image scanning and smart question answering
  - Exposes `/v1/yard/full-scan-report`

- `ui.py`
  - Streamlit frontend for truck fitness audits
  - Calls the fitness backend on `localhost:8001`

- `UserInterface.py`
  - Streamlit control center for both fitness and yard scan flows
  - Can call `localhost:8001` and `localhost:8000`

- `data/yard_data.csv`
  - Local yard dataset used by `main.py`

- `.env`
  - Holds Ollama endpoint and model configuration

## Prerequisites

- Python 3.10+ installed
- MySQL server available with database `yms_db`
- Ollama server running locally at `http://localhost:11434`
- `gemma4:e4b` model available in Ollama

## Installation

1. Create and activate a virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuration

Update `.env` if your Ollama URL or model name differs:

```text
MODEL_NAME=gemma4:e4b
OLLAMA_URL=http://localhost:11434/api/generate
```

If your MySQL credentials differ, update the `db_config` section in `imageserver.py`, `MainData.py`, and `server.py`.

## Running the Services

### 1. Start the Ollama server

Make sure Ollama is running and available at the configured `OLLAMA_URL`.

### 2. Start the backend services

- Run the yard AI server:

```powershell
python server.py
```

- Run the truck fitness image server:

```powershell
python imageserver.py
```

> Note: `MainData.py` is an alternate image backend implementation and also runs on port `8001`. Do not run `imageserver.py` and `MainData.py` at the same time unless you change the port.

- Run `main.py` if you want the CSV-backed yard query endpoint:

```powershell
python main.py
```

### 3. Start the UI

- Streamlit frontend for fitness audit:

```powershell
streamlit run ui.py
```

- Streamlit control center for both yard scan and fitness audit:

```powershell
streamlit run UserInterface.py
```

## API Endpoints

### `main.py`

- `POST /v1/ai/query`
  - Request body:
    ```json
    {
      "trailer_id": "T-505",
      "message": "What is the status of this trailer?",
      "user_id": "Guest_User"
    }
    ```

### `imageserver.py` / `MainData.py`

- `POST /v1/truck/full-fitness-report`
  - Request body:
    ```json
    {
      "trailer_id": "23BH3043L"
    }
    ```

### `server.py`

- `POST /v1/yard/full-scan-report`
  - Request body:
    ```json
    {
      "trailer_id": "23BH3043L",
      "message": "What is the status and location of this truck?"
    }
    ```

- `POST /v1/chat`
  - Request body:
    ```json
    {
      "trailer_id": "23BH3043L",
      "message": "What is the current status of this trailer and cargo?"
    }
    ```
  - Uses MySQL table data plus local CSV file context from `data/yard_data.csv` to generate Gemma4:e4b responses.

## Notes

- The Streamlit UIs depend on the server endpoints being available.
- The image servers expect image paths stored in the MySQL database to be valid and accessible from the host machine.
- The MySQL config is currently hard-coded as:
  - host: `localhost`
  - user: `root`
  - password: `abcd`
  - database: `yms_db`

## React Frontend

A new React UI is available in the `frontend/` folder.

To run it:

```powershell
cd frontend
npm install
npm run dev
```

The React app uses the following endpoints by default:

- `http://localhost:8001/v1/truck/full-fitness-report`
- `http://localhost:8000/v1/yard/full-scan-report`

If your backend ports differ, update `frontend/src/App.tsx`.

## Helpful Files

- `API_endPoints.zip` — additional endpoint documentation
- `There Use.docx` — extra usage notes for the APIs

## License

This repository does not include a license file. Add one if you want to share or publish the project.
