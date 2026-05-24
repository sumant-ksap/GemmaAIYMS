import os
import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv


load_dotenv()

app = FastAPI(
    title="YMSNow AI Middleware",
    description="Gemma 4 integration for Yard Management System",
    version="2.0.0"
)

# --- Configuration (Error Handling for None URL) ---

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL_NAME = os.getenv("MODEL_NAME", "gemma4:e4b")

# --- Data Schemas ---
class AIRequest(BaseModel):
    trailer_id: str = Field(None, example="T-505")
    message: str = Field(..., example="What is the status of this trailer?")
    user_id: str = Field(default="Guest_User")

# --- Helper: CSV Database Search ---
def get_yard_context(t_id):
    try:
        
        csv_path = os.path.join("..", "data", "yard_data.csv")
        if not os.path.exists(csv_path):
            
            csv_path = "data/yard_data.csv"
            
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            match = df[df['Trailer_ID'].str.upper() == t_id.upper()]
            if not match.empty:
                return f"DATABASE_RECORD: {match.to_dict(orient='records')[0]}"
        return "No specific record found in local yard database."
    except Exception as e:
        return f"Database access error: {str(e)}"

# --- Main REST Endpoint ---
@app.post("/v1/ai/query")
async def process_ai_query(data: AIRequest):
    
    context = ""
    if data.trailer_id:
        context = get_yard_context(data.trailer_id)

    
    final_prompt = f"""
    [System Context]: {context}
    [User Message]: {data.message}
    [Instruction]: You are a KSAP Yard AI. Use the context to answer. 
    If data is missing, suggest checking with Gate Security or BusinessNow.
    """

   
    payload = {
        "model": MODEL_NAME,
        "prompt": f"<|think|>\n{final_prompt}",
        "stream": False
    }

    try:
       
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
        response.raise_for_status() 
        
        ai_output = response.json().get("response")
        return {
            "status": "success",
            "ai_response": ai_output,
            "metadata": {"model": MODEL_NAME, "source": "Edge-Gateway"}
        }
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=503, detail=f"Ollama connection failed: {str(e)}")

# --- Health Check ---
@app.get("/health")
async def health():
    return {"status": "online", "model": MODEL_NAME, "endpoint": OLLAMA_URL}