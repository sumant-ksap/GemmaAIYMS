import mysql.connector
import requests
import base64
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Logistics Truck Fitness AI Server")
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

class FitnessRequest(BaseModel):
    trailer_id: str

# --- 2. Image Helper (Base64 Conversion) ---
def get_image_binary(path):
    if not path:
        return None
    
    # Windows/Linux पाथ के बीच के अंतर को ठीक करने के लिए
    normalized_path = os.path.normpath(path.strip())
    
    if os.path.exists(normalized_path):
        try:
            with open(normalized_path, "rb") as f:
                return base64.b64encode(f.read()).decode('utf-8')
        except Exception as e:
            print(f"❌ [READ-ERROR]: {e}")
            return None
    else:
        print(f"⚠️ [FILE-MISSING]: {normalized_path}")
        return None

# --- 3. AI Analysis Function (Connecting to Ollama) ---
def analyze_view_fitness(image_base64, view_name):
    url = "http://localhost:11434/api/generate"
    
    prompt = f"""
    You are a professional Logistics Vehicle Auditor. 
    Task: Analyze the {view_name} of the truck.
    1. Identify License Plate if visible in Front and Rear view.
    2. Check for structural damage, dents, or maintenance issues and Door and Tyre condition in Left or Right view.
    3. Final Verdict.

    Respond in this format:
    View: {view_name}
    Detected_Plate: [Number/Not Visible]
    Status: [Ok/Damaged]
    Findings: [Brief Technical Details]
    """
    
    payload = {
        "model": "gemma4:e4b",
        "prompt": prompt,
        "images": [image_base64],
        "stream": False
    }
    
    try:
        # Timeout 120 seconds for slow GPUs
        response = requests.post(url, json=payload, timeout=120)
        return response.json().get("response", "Analysis failed.")
    except Exception as e:
        return f"AI Server Error: {e}"

# --- 4. Main API Endpoint ---
@app.post("/v1/truck/full-fitness-report")
async def get_multi_view_fitness(request: FitnessRequest):
    conn = None
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True, buffered=True)
        
        # नवीनतम रिकॉर्ड प्राप्त करने के लिए क्वेरी
        query = """
        SELECT Front_Image, Rear_Image, Left_Image, Right_Image 
        FROM truck_fitness 
        WHERE Trailer_ID = %s 
        ORDER BY id DESC LIMIT 1
        """
        cursor.execute(query, (request.trailer_id,))
        record = cursor.fetchone()
        
        if not record:
            return {"status": "Error", "message": f"Trailer ID {request.trailer_id} not found in database."}

        full_report = []
        # डेटाबेस के कॉलम नाम
        views = ["Front_Image", "Rear_Image", "Left_Image", "Right_Image"]

        for view in views:
            img_path = record.get(view)
            img_b64 = get_image_binary(img_path)
            
            if img_b64:
                print(f"🔄 Processing {view} for {request.trailer_id}...")
                analysis = analyze_view_fitness(img_b64, view.replace("_", " "))
                full_report.append({
                    "camera_angle": view,
                    "image_path": img_path,
                    "ai_analysis": analysis.strip()
                })
            else:
                full_report.append({
                    "camera_angle": view,
                    "image_path": img_path,
                    "ai_analysis": "Error: Image file not accessible on server disk."
                })

        return {
            "trailer_id": request.trailer_id,
            "overall_fitness_audit": full_report
        }

    except Exception as e:
        print(f"🔥 Server Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == "__main__":
    # Change 0.0.0.0 to 127.0.0.1
    uvicorn.run(app, host="127.0.0.1", port=8001)