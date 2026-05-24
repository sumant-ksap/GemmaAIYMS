import streamlit as st
import requests
import os

# --- Page Setup ---
st.set_page_config(page_title="Logistics AI Control Center", layout="wide", page_icon="🚛")

# --- Page Setup ---
st.set_page_config(page_title="Logistics AI Control Center", layout="wide", page_icon="🚛")

# CSS स्टाइलिंग को सही करने के लिए इसे कॉपी करें
st.markdown("""
    <style>
    .stButton>button { 
        width: 100%; 
        border-radius: 5px; 
        height: 3em; 
        font-weight: bold; 
    }
    
    /* Smart Answer: White Background, Bold Blue Text */
    .smart-answer { 
        background-color: #ffffff; 
        color: #007bff; 
        font-weight: bold; 
        padding: 15px; 
        border: 2px solid #007bff; 
        border-radius: 8px; 
        margin-top: 10px; 
    }
    
    /* DB Card: White Background, Bold Blue Text */
    .db-card { 
        background-color: #ffffff; 
        color: #007bff; 
        font-weight: bold; 
        border: 1px solid #ddd; 
        padding: 15px; 
        border-radius: 8px; 
        box-shadow: 2px 2px 8px rgba(0,0,0,0.1); 
    }
    
    /* Label styling */
    .db-card b {
        color: #444;
    }
    </style>
    """, unsafe_allow_html=True)

st.title("🚛 Smart Logistics & Yard AI Control Tower")
st.divider()

# --- Sidebar ---
st.sidebar.header("Operations Desk")
target_id = st.sidebar.text_input("Enter Trailer ID:", placeholder="e.g., 23BH3043L")
user_query = st.sidebar.text_area("Ask AI about this truck:", value="What is the status and location of this truck?")

btn_fitness = st.sidebar.button("🛠️ Run AI Fitness Audit (8001)")
btn_yard_scan = st.sidebar.button("🔍 Smart Yard Scan (8000)")

# --- Backend Config ---
FITNESS_URL = "http://localhost:8001/v1/truck/full-fitness-report"
YARD_SCAN_URL = "http://localhost:8000/v1/yard/full-scan-report"

# --- CASE 1: Fitness Audit (imageserver.py) ---
if btn_fitness:
    if not target_id:
        st.error("Please enter a Trailer ID.")
    else:
        with st.spinner("Analyzing Physical Fitness..."):
            try:
                res = requests.post(FITNESS_URL, json={"trailer_id": target_id})
                if res.status_code == 200:
                    data = res.json()
                    st.header(f"Health Audit: {target_id}")
                    cols = st.columns(2)
                    for i, item in enumerate(data.get("overall_fitness_audit", [])):
                        with cols[i % 2]:
                            st.subheader(f"📷 {item['camera_angle'].replace('_',' ')}")
                            if os.path.exists(item['image_path']):
                                st.image(item['image_path'], use_container_width=True)
                            st.info(item['ai_analysis'])
                else: st.error("Fitness Server Error.")
            except Exception as e: st.error(f"Error: {e}")

# --- CASE 2: Smart Yard Scan (MainData.py / server.py) ---
if btn_yard_scan:
    if not target_id:
        st.error("Please enter a Trailer ID.")
    else:
        with st.spinner(f"Scanning Yard for {target_id}..."):
            try:
                payload = {"trailer_id": target_id, "message": user_query}
                res = requests.post(YARD_SCAN_URL, json=payload)
                
                if res.status_code == 200:
                    data = res.json()
                    st.header(f"Intelligence Report for {target_id}")
                    
                    for report in data.get("report", []):
                        if report['is_match'] == "Yes":
                            st.success("✅ MATCH FOUND IN YARD")
                            col_img, col_info = st.columns([1, 1.5])
                            
                            with col_img:
                                if os.path.exists(report['image_path']):
                                    st.image(report['image_path'], caption="Live Camera Feed")
                            
                            with col_info:
                                # 1. Smart Answer from Gemma
                                st.markdown("### 🤖 AI Smart Response")
                                st.markdown(f"<div class='smart-answer'>{report['final_answer']}</div>", unsafe_allow_html=True)
                                
                                # 2. Detailed Database Info
                                if report['database_info']:
                                    st.markdown("### 📊 Cargo & Status Details")
                                    db = report['database_info']
                                    st.markdown(f"""
                                    <div class='db-card'>
                                    <b>📍 Location:</b> {db.get('Location', 'N/A')}<br>
                                    <b>📦 Cargo Type:</b> {db.get('Cargo_Type', 'N/A')}<br>
                                    <b>🏢 Company:</b> {db.get('Company', 'N/A')}<br>
                                    <b>⚡ Priority:</b> {db.get('Priority', 'N/A')}<br>
                                    <b>🚦 Status:</b> {db.get('Status', 'N/A')}
                                    </div>
                                    """, unsafe_allow_html=True)
                            st.divider()
                        else:
                            # मूक रूप से उन इमेजेस को स्किप करें जिनमें मैच नहीं मिला (UI साफ़ रखने के लिए)
                            pass
                else: st.error("Yard Server Error.")
            except Exception as e: st.error(f"Yard Server Offline: {e}")