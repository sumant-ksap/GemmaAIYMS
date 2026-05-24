import csv
import mysql.connector
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import base64
import os
from dotenv import load_dotenv
import uvicorn

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
MODEL_NAME = os.getenv("MODEL_NAME", "gemma4:e4b")

app = FastAPI(title="Logistics AI Yard Manager")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # This allows your React app to connect
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. Database Config ---
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "abcd", 
    "database": "yms_db"
}

class QueryRequest(BaseModel):
    trailer_id: str
    message: str

# --- 2. Helper: Fetch Detailed Data from DB ---
def fetch_trailer_details_from_db(trailer_id):
    """मैच मिलने पर yard_status और cargo_details से डेटा लाता है"""
    try:
        conn = mysql.connector.connect(**db_config)
        conn.autocommit = True 
        
        cursor = conn.cursor(dictionary=True, buffered=True)
        
        query = """
        SELECT ys.Location, ys.Status, cd.Cargo_Type, cd.Priority, cd.Company
        FROM yard_status ys
        LEFT JOIN cargo_details cd ON ys.Trailer_ID = cd.Trailer_ID
        WHERE UPPER(ys.Trailer_ID) LIKE UPPER(%s)
        LIMIT 1
        """
        
        search_param = f"%{trailer_id.strip()}%"
        cursor.execute(query, (search_param,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        return result
    except Exception as e:
        print(f"🔥 [DB-ERROR]: {str(e)}")
        return None

# --- 3. Helper: Generate Natural Language Answer via Gemma ---
def generate_final_response(user_query, db_data):
    """Gemma AI answer"""
    url = OLLAMA_URL
    
    prompt = f"""
    You are a professional Yard Management Assistant. 
    Use the following database record to answer the user's question.
    
    Database Record: {db_data}
    User Question: {user_query}
    
    Instructions:
    1. Answer in the SAME language as the user's question .
    2. Be concise and polite.
    3. If the data is missing a specific field, say you don't have that information.
    """
    
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(url, json=payload, timeout=30)
        return response.json().get("response", "").strip()
    except Exception as e:
        print(f"🔥 [Gemma-Response-Error]: {e}")
        return "Data found, but I couldn't format the response right now."

class ChatRequest(BaseModel):
    trailer_id: str = ""
    message: str


def fetch_csv_yard_data(trailer_id):
    """Load matching trailer context from the local CSV file."""
    csv_path = os.path.join(os.path.dirname(__file__), "data", "yard_data.csv")
    if not os.path.exists(csv_path):
        csv_path = os.path.join("data", "yard_data.csv")

    if not os.path.exists(csv_path):
        return None

    try:
        with open(csv_path, newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                trailer_column = row.get('Trailer_ID', '') or row.get('trailer_id', '') or ''
                if trailer_id.strip().upper() in trailer_column.upper():
                    return row
    except Exception as e:
        print(f"🔥 [CSV-ERROR]: {e}")
    return None


def build_chat_context(trailer_id):
    db_data = fetch_trailer_details_from_db(trailer_id) if trailer_id else None
    csv_data = fetch_csv_yard_data(trailer_id) if trailer_id else None
    return {
        "database_record": db_data or {},
        "csv_record": csv_data or {}
    }


def generate_chat_response(user_question, trailer_id):
    url = OLLAMA_URL
    context = build_chat_context(trailer_id)

    prompt = f"""
    You are an expert Yard Management and Logistics Assistant.
    Use the following available context from the MySQL database and the local yard CSV file.

    Database Record: {context['database_record']}
    CSV Record: {context['csv_record']}

    User Question: {user_question}

    Instructions:
    1. Answer in the same language as the user's question.
    2. Reference the trailer ID if it is provided.
    3. If the context is not available, be honest about missing information.
    4. Keep the answer concise and professional.
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(url, json=payload, timeout=45)
        return response.json().get("response", "").strip()
    except Exception as e:
        print(f"🔥 [Chat-Response-Error]: {e}")
        return "The chat service is unavailable right now."


@app.post("/v1/chat")
async def chat(request: ChatRequest):
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message is required")

    trailer_id = request.trailer_id.strip() if request.trailer_id else ""
    chat_response = generate_chat_response(request.message, trailer_id)
    context = build_chat_context(trailer_id)

    return {
        "chat_response": chat_response,
        "context": context
    }

# --- 4. Image Processing ---
def get_image_binary(path):
    normalized_path = os.path.normpath(path)
    if os.path.exists(normalized_path):
        with open(normalized_path, "rb") as f:
            return base64.b64encode(f.read()).decode('utf-8')
    return None

def ask_gemma_vision(image_base64, target_id):
    url = OLLAMA_URL
    full_prompt = f"""
    Analyze the image for trailer ID '{target_id}'.
    Format:
    Detected_Number: [ID]
    Match: [Yes/No]
    Response: [Short status]
    """
    payload = {
        "model": MODEL_NAME,
        "prompt": full_prompt,
        "images": [image_base64],
        "stream": False
    }
    try:
        response = requests.post(url, json=payload, timeout=60)
        return response.json().get("response", "").strip()
    except Exception as e:
        return f"ERROR: {str(e)}"

# --- 5. Endpoints ---

@app.get("/")
def home():
    return {"message": "Yard Management AI is Online"}

@app.post("/v1/yard/full-scan-report")
async def get_full_report(request: QueryRequest):
    conn = None
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT Image_Path FROM truck_image")
        records = cursor.fetchall()
        
        scan_results = []

        for row in records:
            path = row['Image_Path']
            img_b64 = get_image_binary(path)
            
            if img_b64:
                # 1. Image Analysis (Gemma Vision)
                ai_raw = ask_gemma_vision(img_b64, request.trailer_id)
                
                is_match = "No"
                if "match: yes" in ai_raw.lower():
                    is_match = "Yes"
                
                db_data = None
                smart_response = ""
                
                # 2. Database Lookup & Smart Answer
                if is_match == "Yes":
                    print(f"✅ Match found for {request.trailer_id}. Fetching DB info...")
                    db_data = fetch_trailer_details_from_db(request.trailer_id)
                    
                    if db_data:
                       
                        smart_response = generate_final_response(request.message, db_data)

                scan_results.append({
                    "image_path": path,
                    "is_match": is_match,
                    "ai_raw_output": ai_raw,
                    "database_info": db_data,
                    "final_answer": smart_response
                })

        return {
            "requested_id": request.trailer_id,
            "total_images_scanned": len(scan_results),
            "report": scan_results
        }

    except Exception as e:
        print(f"🔥 Critical Server Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    # Change 0.0.0.0 to 127.0.0.1
    uvicorn.run(app, host="127.0.0.1", port=8000)