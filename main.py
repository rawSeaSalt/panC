import streamlit as st
import requests
from PIL import Image
import re
from datetime import datetime

# Page Config
st.set_page_config(page_title="PAN Sahayak Pro", page_icon="🪪", layout="wide")

# Custom CSS
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stButton>button { width: 100%; border-radius: 5px; height: 3em; background-color: #FF4B4B; color: white; }
    </style>
    """, unsafe_allow_html=True) # Fixed the keyword argument here

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Settings")
    NTFY_TOPIC = st.text_input("ntfy Topic", value="malda_pan_helper_2026")
    NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"

st.title("🪪 PAN Card Sahayak (2026)")

@st.cache_resource
def load_ocr():
    try:
        import easyocr
        return easyocr.Reader(['en'], gpu=False)
    except Exception:
        return None

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📤 Upload Documents")
    uploaded_files = st.file_uploader("Upload images", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
    
    extracted_data = {"aadhaar": ""}
    
    if uploaded_files:
        reader = load_ocr()
        for file in uploaded_files:
            img = Image.open(file)
            st.image(img, caption=file.name, width=300)
            if reader:
                results = reader.readtext(img, detail=0)
                text = " ".join(results).upper()
                # Try to find 12-digit Aadhaar pattern
                match = re.search(r'\d{4}\s\d{4}\s\d{4}', text)
                if match:
                    extracted_data["aadhaar"] = match.group(0)

with col2:
    st.subheader("📝 Details")
    with st.form("pan_form"):
        full_name = st.text_input("Full Name")
        mother_name = st.text_input("Mother's Name")
        aadhaar_num = st.text_input("Aadhaar Number", value=extracted_data["aadhaar"])
        mobile = st.text_input("Mobile Number")
        
        submit = st.form_submit_button("🚀 SEND TO HELPER")

        if submit:
            if not (full_name and aadhaar_num and mobile):
                st.error("Please fill required fields.")
            else:
                msg = f"New PAN Request: {full_name}\nMother: {mother_name}\nAadhaar: {aadhaar_num}\nMob: {mobile}"
                
                try:
                    # Send text data and the first file
                    files_payload = None
                    if uploaded_files:
                        files_payload = {"file": (uploaded_files[0].name, uploaded_files[0].getvalue())}

                    res = requests.post(
                        NTFY_URL,
                        data=msg,
                        headers={"Title": f"PAN - {full_name}", "Priority": "high"},
                        files=files_payload
                    )
                    
                    # If there are more files, send them as follow-up messages
                    if len(uploaded_files) > 1:
                        for extra_file in uploaded_files[1:]:
                            requests.post(
                                NTFY_URL,
                                data=extra_file.getvalue(),
                                headers={"Title": f"Doc: {extra_file.name}", "X-Filename": extra_file.name}
                            )

                    st.success("Sent to ntfy!")
                    st.balloons()
                except Exception as e:
                    st.error(f"Error: {e}")
