import streamlit as st
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from google import genai
from google.genai import types
import os
import pandas as pd
from datetime import datetime
import json
import io
import time
import uuid
from pypdf import PdfReader
from google.cloud import firestore, storage
from google.oauth2 import service_account
import plotly.express as px
from PIL import Image

# --- 2026 UI THEME ---
st.set_page_config(page_title="StudyGenie AI", page_icon="🚀", layout="wide")
st.markdown("""
<style>
    .stApp { background-color: #0E1117; }
    h1, h2, h3 { color: #4CAF50; font-family: 'Helvetica Neue', sans-serif; }
    .stButton>button { background-color: #2196F3; color: white; border-radius: 10px; }
    .stProgress > div > div > div > div { background-color: #FFD700; }
</style>
""", unsafe_allow_html=True)

st.title("🚀 Richard's StudyGenie AI")

# ==========================================
# 1. SYLLABUS MAP (Hardcoded)
# ==========================================
SYLLABUS = {
    "Ch 1": ["1.1 Equations of straight lines", "1.2 Graphs of linear equations (ax + by = k)", "1.3 Graphical method", "1.4 Algebraic methods", "1.5 Real-world applications"],
    "Ch 2": ["2.1 Simple inequalities", "2.2 Solving simple linear inequalities", "2.3 Solving problems"],
}

# ==========================================
# 2. DATABASE CONNECTIONS (FIRESTORE & GCS)
# ==========================================
@st.cache_resource
def get_cloud_clients():
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        creds = service_account.Credentials.from_service_account_info(creds_dict)
        db_fs = firestore.Client(credentials=creds, project=creds_dict["project_id"])
        storage_client = storage.Client(credentials=creds, project=creds_dict["project_id"])
        bucket = storage_client.bucket("studygenie-materials-guan")
        return db_fs, bucket
    except Exception as e:
        return None, None

db_fs, bucket = get_cloud_clients()

# Keeping Sheets just for Parent View backup
@st.cache_resource
def get_sheets():
    try:
        creds_dict = dict(st.secrets["gcp_service_account"])
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key("1Lo-X7A7y0UTgCJqDTiDp87YHtohxOLJF3_qnkvGvXOA")
        return spreadsheet.worksheet("Progress"), spreadsheet.worksheet("Work_Log")
    except: return None, None

progress_sheet, work_log_sheet = get_sheets()
api_key = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key=api_key)

# --- THE ANTI-LOOP AI ENGINE ---
def ask_ai(prompt, config=None):
    """Includes Retry Logic and Prevents Infinite Loops"""
    # Updated to the latest supported models
    models_to_try = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]
    max_retries = 3
    
    for model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt, config=config)
                return response.text
            except Exception as e:
                time.sleep(2 ** attempt) # Exponential backoff (1s, 2s, 4s)
                continue
    raise Exception("AI is temporarily unavailable. Please try again.")

# ==========================================
# 3. XP & HELPER FUNCTIONS
# ==========================================
xp = 0
if progress_sheet:
    try: xp = int(progress_sheet.row_values(2)[1])
    except: pass

if xp < 1000: level, badge = "Level 1: Novice 🌱", "🥉 Bronze Scout"
elif xp < 2500: level, badge = "Level 2: Apprentice 📖", "🥈 Silver Explorer"
else: level, badge = "Level 3: Scholar 🧠", "🥇 Gold Master"

def save_progress(new_xp):
    if progress_sheet and not st.session_state.get('test_mode'):
        try: progress_sheet.update('B2', [[new_xp]])
        except: pass

def log_firestore_mistake(subject, question, correct, user_ans):
    if db_fs and not st.session_state.get('test_mode'):
        db_fs.collection("Mistakes").add({
            "date": datetime.now(), "subject": subject, 
            "question": question, "correct_answer": correct, "user_answer": user_ans
        })

def log_firestore_work(activity, subject, chapter, score, xp_earned):
    if db_fs and not st.session_state.get('test_mode'):
        db_fs.collection("Work_Log").add({
            "date": datetime.now(), "activity": activity, "subject": subject, 
            "chapter": chapter, "score": score, "xp": xp_earned
        })

# ==========================================
# 4. SIDEBAR & LOGIN
# ==========================================
with st.sidebar:
    st.header("🏆 Richard's Progress")
    st.subheader(level)
    st.write(f"**Badge:** {badge}")
    st.progress(min(xp / 2500.0, 1.0))
    st.write(f"**XP:** {xp} points")
    
    st.divider()
    user_mode = st.radio("Mode:", ["Student (Richard)", "Developer (Parent)"])
    
    if "is_dev" not in st.session_state: st.session_state.is_dev = False
    if "test_mode" not in st.session_state: st.session_state.test_mode = False

    if user_mode == "Developer (Parent)":
        if st.text_input("Password:", type="password") == "parent123":
            st.session_state.is_dev = True
            st.success("Dev Access ✅")
            st.session_state.test_mode = st.checkbox("🧪 Test as Student (No Progress Saved)")
        else:
            st.session_state.is_dev = False
            st.session_state.test_mode = False
    else:
        st.session_state.is_dev = False
        st.session_state.test_mode = False

# ==========================================
# 5. PARENT DASHBOARD
# ==========================================
if st.session_state.get("is_dev") and not st.session_state.get("test_mode"):
    st.header("👨‍💻 Parent Dashboard")
    st.info("Phase 3 will build the full visual analytics here. For now, you can view recent mistakes in Firestore.")
    
    if db_fs:
        mistakes = db_fs.collection("Mistakes").order_by("date", direction=firestore.Query.DESCENDING).limit(10).stream()
        for m in mistakes:
            data = m.to_dict()
            with st.expander(f"❌ {data.get('question')[:50]}..."):
                st.write(f"**Richard's Answer:** {data.get('user_answer')}")
                st.write(f"**Correct Answer:** {data.get('correct_answer')}")

# ==========================================
# 6. STUDENT VIEW
# ==========================================
else:
    if st.session_state.get("test_mode"):
        st.warning("🧪 **TEST MODE ACTIVE.** Progress will not be saved.")
        
    if "mode" not in st.session_state: st.session_state.mode = "home"
    
    if st.session_state.mode == "home":
        st.write("Welcome Richard! Choose your study mode:")
        
        subj = st.selectbox("Subject:", ["Mathematics", "Science"])
        chap = st.selectbox("Chapter:", ["Ch 1", "Ch 2"])
        
        # --- SESSION RECOVERY CHECK ---
        if db_fs and not st.session_state.get('test_mode'):
            active_sessions = db_fs.collection("Sessions").where("status", "==", "active").limit(1).stream()
            has_active = False
            for s in active_sessions:
                has_active = True
                s_data = s.to_dict()
                st.warning("⏸️ You have an unfinished test. Let's continue!")
                if st.button("▶️ Resume Learning"):
                    st.session_state.current_test = s_data['test_data']
                    st.session_state.q_idx = s_data['q_idx']
                    st.session_state.answers = s_data['answers']
                    st.session_state.session_id = s.id
                    st.session_state.test_info = (s_data['subject'], "Sec 2A", s_data['chapter'])
                    st.session_state.mode = "test"
                    st.rerun()
            if has_active: st.divider()

        col1, col2 = st.columns(2)
        with col1:
            if st.button("📝 Standard Practice"):
                st.session_state.mode = "test"
                st.session_state.test_info = (subj, "Sec 2A", chap)
                st.session_state.q_idx = 0
                st.session_state.answers = {}
                st.session_state.current_test = None
                st.session_state.test_results = None
                st.session_state.session_id = str(uuid.uuid4()) # Unique ID for Anti-Loop
                st.rerun()
        with col2:
            if st.button("🔥 Hard Mode"):
                st.session_state.mode = "test"
                st.session_state.test_info = (subj, "Sec 2A", chap)
                st.session_state.q_idx = 0
                st.session_state.answers = {}
                st.session_state.current_test = None
                st.session_state.test_results = None
                st.session_state.session_id = str(uuid.uuid4())
                st.rerun()

    # --- TEST MODE ---
    elif st.session_state.mode == "test":
        subj, book, chap = st.session_state.test_info
        
        # 1. GENERATE TEST (If not exists)
        if st.session_state.get("test_results") is None and st.session_state.get("current_test") is None:
            if "processing" not in st.session_state: st.session_state.processing = True
            
            st.header("📝 Generating your test...")
            with st.spinner("Teacher is preparing questions..."):
                context_text = "Standard MOE Sec 2 questions."
                if db_fs:
                    docs = db_fs.collection("materials").where("chapter", "==", chap).limit(1).stream()
                    for d in docs: context_text = d.to_dict().get("extracted_text", context_text)
                
                prompt = f"""Generate 5 questions for {chap}. Use JSON: [{{"question": "...", "options": ["A) ...", "B) ..."], "answer": "A"}}]"""
                
                try:
                    config = types.GenerateContentConfig(response_mime_type="application/json")
                    raw_json = ask_ai(prompt, config=config)
                    if raw_json.startswith("```json"): raw_json = raw_json[7:-3]
                    st.session_state.current_test = json.loads(raw_json)
                    st.session_state.processing = False
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")
                    if st.button("Try Again"): 
                        st.session_state.processing = False
                        st.rerun()
                    st.stop()

        # 2. DISPLAY TEST
        if st.session_state.get("test_results") is None:
            test_data = st.session_state.current_test
            total_q = len(test_data)
            curr_idx = st.session_state.q_idx
            
            if curr_idx < total_q:
                st.header(f"📝 Question {curr_idx + 1} of {total_q}")
                q_data = test_data[curr_idx]
                
                st.markdown(f"### {q_data['question']}")
                ans = st.radio("Select an answer:", ["--- Select ---"] + q_data['options'], key=f"radio_{curr_idx}")
                st.session_state.answers[curr_idx] = ans
                
                # SAVE SESSION TO FIRESTORE
                if db_fs and not st.session_state.get('test_mode'):
                    db_fs.collection("Sessions").document(st.session_state.session_id).set({
                        "status": "active", "subject": subj, "chapter": chap,
                        "test_data": test_data, "q_idx": curr_idx, 
                        "answers": st.session_state.answers, "date": datetime.now()
                    })
                
                if st.button("Next ➡️" if curr_idx < total_q - 1 else "Submit Test 🚀"):
                    if st.session_state.answers[curr_idx] == "--- Select ---":
                        st.warning("Please select an answer.")
                    elif curr_idx < total_q - 1:
                        st.session_state.q_idx += 1
                        st.rerun()
                    else:
                        st.session_state.test_results = True
                        # Clear Active Session
                        if db_fs and not st.session_state.get('test_mode'):
                            db_fs.collection("Sessions").document(st.session_state.session_id).delete()
                        st.rerun()

        # 3. RESULTS
        else:
            st.header("📊 Results")
            test_data = st.session_state.current_test
            score = 0
            for i, q in enumerate(test_data):
                if st.session_state.answers[i].startswith(q['answer']): score += 1
            
            base_xp = (score * 2) + 10
            save_progress(xp + base_xp)
            log_firestore_work("Test", subj, chap, f"{score}/{len(test_data)}", base_xp)
            
            st.success(f"You scored {score}/{len(test_data)} and earned {base_xp} XP!")
            
            if st.button("Return Home"):
                st.session_state.mode = "home"
                st.session_state.test_results = None
                st.rerun()
