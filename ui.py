import streamlit as st
import requests
import os

# --- पेज कॉन्फ़िगरेशन ---
st.set_page_config(page_title="Truck Logistics AI Audit", layout="wide", page_icon="🚛")

# कस्टम CSS स्टाइलिंग
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stStatusOk { color: #28a745; font-weight: bold; }
    .stStatusDamage { color: #dc3545; font-weight: bold; }
    </style>
    """, unsafe_allow_html=True)

st.title("🚛 Smart Logistics: Multi-View Truck Fitness AI")
st.markdown("Automated Inspection System | Powered by Gemma 4:e4b Vision AI")
st.divider()

# --- साइडबार ---
st.sidebar.header("Logistics Console")
st.sidebar.info("प्रवेश द्वार (Gate) से प्राप्त डेटा को यहाँ प्रोसेस करें।")

# इनपुट फ़ील्ड (आपके द्वारा टेस्ट किया गया नंबर: 23BH3043L)
trailer_id = st.sidebar.text_input("Enter Trailer ID:", placeholder="e.g., 23BH3043L")
start_audit = st.sidebar.button("Run AI Fitness Audit")

# --- बैकएंड API URL (imageserver.py का पोर्ट 8001) ---
API_URL = "http://localhost:8001/v1/truck/full-fitness-report"

if start_audit:
    if not trailer_id:
        st.sidebar.error("कृपया एक वैध Trailer ID दर्ज करें।")
    else:
        with st.spinner(f"Processing Logistics Data for {trailer_id}..."):
            try:
                # API कॉल
                payload = {"trailer_id": trailer_id}
                response = requests.post(API_URL, json=payload)
                
                if response.status_code == 200:
                    data = response.json()
                    # आपके JSON के अनुसार 'overall_fitness_audit' लिस्ट को उठाना
                    audit_results = data.get("overall_fitness_audit", [])

                    st.success(f"Audit Results for Vehicle: {data.get('trailer_id')}")
                    
                    # 2-Column लेआउट में डिस्प्ले
                    cols = st.columns(2)
                    
                    for index, result in enumerate(audit_results):
                        with cols[index % 2]:
                            view_name = result.get('camera_angle', 'Unknown View').replace('_', ' ')
                            st.subheader(f"🔍 {view_name}")
                            
                            # इमेज डिस्प्ले लॉजिक
                            img_path = result.get('image_path')
                            if img_path and os.path.exists(img_path):
                                st.image(img_path, use_container_width=True, caption=f"Source: {img_path}")
                            else:
                                st.error(f"Image not found at path: {img_path}")

                            # AI एनालिसिस डिस्प्ले
                            with st.expander("Detailed AI Findings", expanded=True):
                                analysis_text = result.get("ai_analysis", "No analysis found.")
                                st.markdown(analysis_text)
                                
                                # स्टेटस के आधार पर इंडिकेटर
                                if "Status: Ok" in analysis_text:
                                    st.markdown("<span class='stStatusOk'>✅ फिटनेस: फिट (Fit)</span>", unsafe_allow_html=True)
                                else:
                                    st.markdown("<span class='stStatusDamage'>⚠️ फिटनेस: मेंटेनेंस आवश्यक</span>", unsafe_allow_html=True)
                    
                    # रिपोर्ट समरी (Optional)
                    st.divider()
                    st.info(f"Summary: AI has analyzed {len(audit_results)} angles for {trailer_id}.")

                else:
                    st.error(f"Server Error: {response.status_code}")
                    st.write(response.text)
            
            except Exception as e:
                st.error(f"Could not connect to AI Server: {e}")
                st.info("सुनिश्चित करें कि 'imageserver.py' टर्मिनल में रन हो रहा है (Port 8001)।")

else:
    st.info("साइडबार में Trailer ID दर्ज करें और ऑडिट शुरू करने के लिए बटन दबाएं।")

# --- फूटर ---
st.divider()
st.caption("Enterprise Logistics Solution | Developed for Automated Vehicle Inspection")