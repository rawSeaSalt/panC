import streamlit as st
import requests
from PIL import Image
import json
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="PAN Sahayak", layout="centered")

st.title("🪪 PAN Card Sahayak (April 2026)")
st.markdown("**Malda version** — Documents auto-send via ntfy")

# ================== CHANGE THESE ==================
NTFY_TOPIC = "malda_pan_helper_2026"   # ← Your private topic
NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
# ==================================================

st.info("Upload documents → They will be sent to helper via ntfy push.")

# Lazy OCR loading to save memory
def get_ocr():
    try:
        import easyocr
        return easyocr.Reader(['en'], gpu=False)
    except Exception:
        st.error("OCR loading failed. Try again or reboot app.")
        return None

uploaded_files = st.file_uploader(
    "Aadhaar, Photo, Voter ID, Proofs (max 5 files, each <5MB)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

extracted = {"full_name": "", "mother_name": "", "aadhaar": ""}

if uploaded_files:
    if len(uploaded_files) > 5:
        st.error("Too many files. Max 5 allowed.")
        st.stop()
    
    for file in uploaded_files:
        if file.size > 5 * 1024 * 1024:  # 5MB
            st.error(f"{file.name} is too big (>5MB). Please compress.")
            st.stop()

    st.success("Processing images...")

    # Load OCR only now
    reader = get_ocr()
    if reader:
        for file in uploaded_files:
            try:
                image = Image.open(file)
                st.image(image, caption=file.name, width=280)
                
                result = reader.readtext(image, detail=0)
                text = " ".join(result).upper()
                if any(x in text for x in ["AADHAAR", "UID", "आधार"]):
                    extracted["aadhaar"] = "Detected"
                if any(x in text for x in ["NAME", "नाम"]):
                    extracted["full_name"] = "Auto from image"
                if any(x in text for x in ["MOTHER", "माता"]):
                    extracted["mother_name"] = "Auto from image"
            except Exception as e:
                st.warning(f"Could not process {file.name}: {e}")

    # Form
    st.subheader("Details")
    full_name = st.text_input("Full Name *", value=extracted["full_name"])
    mother_name = st.text_input("Mother's Name *", value=extracted["mother_name"])
    aadhaar = st.text_input("Aadhaar Number *", value=extracted["aadhaar"])
    mobile = st.text_input("Mobile Number *")

    if st.button("🚀 Send to Helper via ntfy", type="primary"):
        if not (full_name and mother_name and aadhaar and mobile):
            st.error("Fill all * fields")
        else:
            message = f"""PAN Application
Name: {full_name}
Mother: {mother_name}
Aadhaar: {aadhaar}
Mobile: {mobile}
Time: {datetime.now().strftime('%d %b %Y %I:%M %p')}"""

            try:
                files = []
                for f in uploaded_files:
                    files.append(("file", (f.name, f.getvalue(), f.type)))

                response = requests.post(
                    NTFY_URL,
                    data=message,
                    headers={"Title": f"New PAN - {full_name}", "Tags": "pan", "Priority": "high"},
                    files=files,
                    timeout=30
                )

                if response.status_code == 200:
                    st.success("✅ Sent to helper! Check your ntfy app.")
                    st.balloons()
                else:
                    st.error(f"Send failed: {response.status_code}")
            except Exception as e:
                st.error(f"Network error: {e}. Try again.")

st.caption("If app crashes often, reboot it from Streamlit Cloud dashboard.")
