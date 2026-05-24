import mysql.connector
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import base64
import os
import uvicorn

app = FastAPI(title="Logistics Yard Management AI")

# --- 1. database configuration ---
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "abcd",  # 
    "database": "yms_db"
}

# --- 2. Pydantic  (Request Body) ---
class QueryRequest(BaseModel):
    trailer_id: str
    message: str

class ImageEntry(BaseModel):
    image_path: str

# --- 3. helper function: convert image to Base64 ---
def get_image_binary(path):
    try:
        if os.path.exists(path):
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode('utf-8')
        return None
    except Exception as e:
        print(f"Error reading image: {e}")
        return None

# --- 4. Gemma 4:e4b Vision Function ---
def ask_gemma_vision(image_base64, target_id, user_message):
    url = "http://localhost:11434/api/generate"
    

    full_prompt = f"""
    Role: Logistics Yard Manager AI
    Task: 
    1. Identify the license plate number in this image.
    2. Check if the plate matches '{target_id}'.
    3. If yes, answer: '{user_message}' based on what you see in the image (truck color, position, etc.)
    
    Response Format:
    Detected_Number: [Found Number]
    Match: [Yes/No]
    Response: [Your status update in according to question]
    """
    
    payload = {
        "model": "gemma4:e4b",
        "prompt": full_prompt,
        "images": [image_base64],
        "stream": False
    }
    
    try:
        response = requests.post(url, json=payload, timeout=60)
        return response.json().get("response", "")
    except Exception as e:
        return f"AI_OFFLINE_ERROR: {e}"

# --- 5. API: add image ---
@app.post("/v1/yard/add-image")
async def add_image_to_db(entry: ImageEntry):
    conn = None
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        # image path in database
        query = "INSERT INTO truck_image (Image_Path) VALUES (%s)"
        cursor.execute(query, (entry.image_path,))
        conn.commit()
        
        return {"status": "Success", "path_added": entry.image_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# --- 6. API: full yard scan--
@app.post("/v1/yard/full-scan-report")
async def get_full_report(request: QueryRequest):
    conn = None
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        
        # sved images reading
        cursor.execute("SELECT Image_Path FROM truck_image")
        records = cursor.fetchall()
        
        if not records:
            return {"status": "Empty", "message": "No images registered in database."}

        scan_results = []

        for row in records:
            path = row['Image_Path']
            img_b64 = get_image_binary(path)
            
            if img_b64:
                ai_raw = ask_gemma_vision(img_b64, request.trailer_id, request.message)
                
                # AI answer structure
                try:
                    det_no = ai_raw.split("Detected_Number:")[1].split("\n")[0].strip()
                    is_match = "Yes" if "Match: Yes" in ai_raw else "No"
                    remark = ai_raw.split("Response:")[1].strip() if "Response:" in ai_raw else ai_raw
                except:
                    det_no = "Scanning..."
                    is_match = "No"
                    remark = ai_raw

                scan_results.append({
                    "image_path": path,
                    "truck_number_found": det_no,
                    "is_match": is_match,
                    "ai_remark": remark
                })
            else:
                scan_results.append({
                    "image_path": path,
                    "truck_number_found": "File Missing",
                    "is_match": "No",
                    "ai_remark": "File not found at specified path."
                })

        return {
            "requested_id": request.trailer_id,
            "total_scanned": len(scan_results),
            "report": scan_results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# --- 7. runner---
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)