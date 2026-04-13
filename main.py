import streamlit as st
import requests
from PIL import Image
import easyocr
import json
from datetime import datetime
from io import BytesIO

st.set_page_config(page_title="PAN Sahayak - ntfy Mode", layout="centered")

st.title("🪪 PAN Card Sahayak (April 2026)")
st.markdown("**Documents auto-send to helper via ntfy** | Malda version")

# ================== YOUR SETTINGS ==================
NTFY_TOPIC = "malda_pan_helper_2026"   # ← CHANGE THIS TO YOUR TOPIC
NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
YOUR_NAME = "Suma Helper"              # Your name shown in notification
# ==================================================

st.info(f"Documents will be sent automatically to helper's ntfy topic: **{NTFY_TOPIC}**")

@st.cache_resource
def get_ocr():
    return easyocr.Reader(['en'], gpu=False)

reader = get_ocr()

uploaded_files = st.file_uploader(
    "Upload Aadhaar, Photo, Voter ID, Address proof etc.",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

extracted = {"full_name": "", "mother_name": "", "aadhaar": ""}

if uploaded_files:
    st.success("Processing...")

    # Simple OCR for suggestions
    for file in uploaded_files:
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

    # Form fields (minimal for low-tech users)
    st.subheader("Quick Details")
    full_name = st.text_input("Full Name *", value=extracted["full_name"])
    mother_name = st.text_input("Mother's Name *", value=extracted["mother_name"])
    aadhaar = st.text_input("Aadhaar Number *", value=extracted["aadhaar"])
    mobile = st.text_input("Mobile Number *")

    if st.button("🚀 Send to Helper via ntfy", type="primary"):
        if not (full_name and mother_name and aadhaar and mobile):
            st.error("Please fill all mandatory fields")
        else:
            # Prepare message
            message = f"""PAN Application
Name: {full_name}
Mother: {mother_name}
Aadhaar: {aadhaar}
Mobile: {mobile}
Time: {datetime.now().strftime('%d %b %Y %I:%M %p')}"""

            title = f"New PAN Application - {full_name}"

            try:
                # Send notification with attachments
                files = []
                for uploaded_file in uploaded_files:
                    files.append(("file", (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)))

                response = requests.post(
                    NTFY_URL,
                    data=message,
                    headers={
                        "Title": title,
                        "Tags": "pan,document",
                        "Priority": "high",
                        "Filename": "pan_documents.zip"  # optional
                    },
                    files=files  # This sends the actual images as attachments
                )

                if response.status_code == 200:
                    st.success("✅ Sent successfully to helper via ntfy!")
                    st.balloons()
                    st.info("Helper will receive push notification with all images attached.")
                else:
                    st.error(f"Failed to send: {response.text}")
            except Exception as e:
                st.error(f"Error: {e}")

st.caption("**How it works**: Images are sent directly to helper's phone via ntfy push. No manual WhatsApp needed.")

# Optional: Show raw message preview
if uploaded_files and full_name:
    st.text_area("Message that will be sent:", f"Title: {title}\n\n{message}", height=150)
