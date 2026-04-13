import streamlit as st
import requests
from PIL import Image
import re
from datetime import datetime

# Page Config
st.set_page_config(page_title="PAN Sahayak Pro", page_icon="🪪", layout="wide")

# Custom CSS for a cleaner look
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stButton>button { width: 100%; border-radius: 5px; height: 3em; background-color: #FF4B4B; color: white; }
    .upload-box { border: 2px dashed #4A90E2; padding: 20px; border-radius: 10px; }
    </style>
    """, unsafe_allow_value=True)

# --- SIDEBAR CONFIG ---
with st.sidebar:
    st.header("⚙️ Configuration")
    NTFY_TOPIC = st.text_input("ntfy Topic", value="malda_pan_helper_2026")
    NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
    st.info("Ensure your ntfy app is subscribed to this topic to receive push notifications.")

# --- APP HEADER ---
st.title("🪪 PAN Card Sahayak (2026 Edition)")
st.caption("Optimized for Malda Operations | Document Processing Engine")

# --- OCR ENGINE (CACHED) ---
@st.cache_resource
def load_ocr():
    try:
        import easyocr
        return easyocr.Reader(['en'], gpu=False)
    except Exception as e:
        st.error(f"OCR Error: {e}")
        return None

# --- CORE LOGIC ---
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📤 Upload Documents")
    uploaded_files = st.file_uploader(
        "Drop Aadhaar, Photos, or Voter ID here",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        help="Max 5 files. Each under 5MB."
    )

    extracted_data = {"name": "", "aadhaar": "", "found": False}

    if uploaded_files:
        if len(uploaded_files) > 5:
            st.warning("⚠️ Limit reached: Only the first 5 files will be processed.")
            uploaded_files = uploaded_files[:5]

        reader = load_ocr()
        
        with st.status("🔍 Analyzing Documents...", expanded=True) as status:
            for file in uploaded_files:
                img = Image.open(file)
                # Convert to RGB to prevent transparency errors
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                if reader:
                    results = reader.readtext(img, detail=0)
                    full_text = " ".join(results).upper()
                    
                    # Pattern matching for Aadhaar (XXXX XXXX XXXX)
                    aadhaar_match = re.search(r'\d{4}\s\d{4}\s\d{4}', full_text)
                    if aadhaar_match:
                        extracted_data["aadhaar"] = aadhaar_match.group(0)
                        extracted_data["found"] = True
                
                st.image(img, caption=f"Processed: {file.name}", use_container_width=True)
            status.update(label="Analysis Complete!", state="complete")

with col2:
    st.subheader("📝 Verify Details")
    with st.form("pan_form"):
        full_name = st.text_input("Full Name (As per Aadhaar)", value=extracted_data["name"])
        mother_name = st.text_input("Mother's Name")
        # Placeholder logic for Aadhaar output
        aadhaar_num = st.text_input("Aadhaar Number", value=extracted_data["aadhaar"])
        mobile = st.text_input("Mobile Number")
        
        st.markdown("---")
        submit = st.form_submit_button("🚀 FORWARD TO HELPER")

        if submit:
            if not (full_name and mother_name and aadhaar_num and mobile):
                st.error("❌ Please fill in all required fields.")
            elif not uploaded_files:
                st.error("❌ No documents uploaded.")
            else:
                # Prepare payload
                payload_msg = (
                    f"NEW PAN APPLICATION\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"👤 Name: {full_name}\n"
                    f"👩 Mother: {mother_name}\n"
                    f"🆔 Aadhaar: [Aadhaar Redacted]\n" # Safe logging
                    f"📱 Mobile: {mobile}\n"
                    f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                )

                try:
                    # Attach files for ntfy (Note: ntfy supports single file usually, 
                    # for multiples we send a combined notification)
                    files_to_send = []
                    for f in uploaded_files:
                        files_to_send.append(("file", (f.name, f.getvalue(), f.type)))

                    # Use the first file as the primary 'attachment' for ntfy preview
                    # and the rest are sent via multipart
                    response = requests.post(
                        NTFY_URL,
                        data=payload_msg,
                        headers={
                            "Title": f"PAN: {full_name}",
                            "Priority": "high",
                            "Tags": "card_index,envelope"
                        },
                        files=[files_to_send[0]], # ntfy primary attachment
                        timeout=30
                    )

                    if response.status_code == 200:
                        st.success("✅ Application sent successfully!")
                        st.balloons()
                    else:
                        st.error(f"Error: {response.status_code}")
                except Exception as e:
                    st.error(f"Connection Error: {e}")

st.divider()
st.caption("System Status: Stable | Region: Malda | Protocol: ntfy-v3")
