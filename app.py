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
# 1. MASTER CURRICULUM MAP
# ==========================================
CURRICULUM = {
    "Mathematics": {
        "Sec 2A": {
            "Ch 1: Linear Graphs & Simultaneous Equations": [
                "1.1 Equations of straight lines", 
                "1.2 Graphs of linear equations in the form ax + by = k", 
                "1.3 Solving simultaneous linear equations using graphical method", 
                "1.4 Solving simultaneous linear equations using algebraic methods", 
                "1.5 Applications of simultaneous equations in real-world contexts"
            ],
            "Ch 2: Linear Inequalities": [
                "2.1 Simple inequalities", 
                "2.2 Solving simple linear inequalities", 
                "2.3 Solving problems involving linear inequalities"
            ],
            "Ch 3: Expansion & Factorisation of Algebraic Expressions": [
                "3.1 Addition and subtraction of quadratic expressions", 
                "3.2 Expansion of algebraic expressions of the form (a + b)(c + d)", 
                "3.3 Expansion of quadratic expressions", 
                "3.4 Factorisation of quadratic expressions", 
                "3.5 Factorisation of algebraic expressions into the form (a + b)(c + d)"
            ],
            "Ch 4: Expansion & Factorisation using Special Identities": [
                "4.1 Expansion using special algebraic identities", 
                "4.2 Factorisation using special algebraic identities"
            ],
            "Ch 5: Quadratic Equations & Graphs": [
                "5.1 Solving quadratic equations by factorisation", 
                "5.2 Quadratic functions and graphs"
            ],
            "Ch 6: Algebraic Fractions & Formulae": [
                "6.1 Algebraic fractions", 
                "6.2 Multiplication and division of algebraic fractions", 
                "6.3 Addition and subtraction of algebraic fractions", 
                "6.4 Solving equations involving algebraic fractions", 
                "6.5 Manipulation of algebraic formulae"
            ],
            "Ch 7: Direct & Inverse Proportions": [
                "7.1 Direct proportion", 
                "7.2 Algebraic and graphical representations of direct proportion", 
                "7.3 Other forms of direct proportion", 
                "7.4 Inverse proportion", 
                "7.5 Algebraic and graphical representations of inverse proportion", 
                "7.6 Other forms of inverse proportion"
            ]
        },
        "Sec 2B": {
            # You can fill this in later when you have the 2B contents
            "Ch 8: Dummy Chapter": ["8.1 Dummy Topic"] 
        }
    },
    "Science": {
        "Sec 2A": {
            # You can fill this in later when you have the Science contents
            "Ch 1: Dummy Science Chapter": ["1.1 Dummy Topic"]
        }
    }
}
# ==========================================
# 2. DATABASE CONNECTIONS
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
        st.error(f"Cloud connection error: {e}")
        return None, None

db_fs, bucket = get_cloud_clients()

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

def ask_ai(prompt, config=None):
    models_to_try = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]
    max_retries = 3
    for model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt, config=config)
                return response.text
            except Exception as e:
                time.sleep(2 ** attempt)
                continue
    raise Exception("AI is temporarily unavailable. Please try again.")
import streamlit.components.v1 as components

def add_read_aloud_button(text):
    safe_text = (
        text.replace("\\", "\\\\")
            .replace("'", "\\'")
            .replace("\n", " ")
            .replace('"', '\\"')
    )
    components.html(f"""
        <div style="display:flex; gap:8px; align-items:center; margin-top:4px;">
            <button onclick="speakText('{safe_text}')" style="
                background:#2196F3;color:white;border:none;padding:5px 10px;
                border-radius:8px;cursor:pointer;font-size:13px;">
                🔊 Read Aloud
            </button>
            <button onclick="window.speechSynthesis.cancel()" style="
                background:#555;color:white;border:none;padding:5px 10px;
                border-radius:8px;cursor:pointer;font-size:13px;">
                ⏹ Stop
            </button>
        </div>
        <script>
        function speakText(text) {{
            if (localStorage.getItem("sg_muted") === "true") return;
            window.speechSynthesis.cancel();
            var u = new SpeechSynthesisUtterance(text);
            u.lang = 'en-GB';
            u.rate = 0.95;
            var savedVoice = localStorage.getItem("sg_voice");
            if (savedVoice) {{
                var voices = window.speechSynthesis.getVoices();
                var chosen = voices.find(v => v.name === savedVoice);
                if (chosen) u.voice = chosen;
            }}
            window.speechSynthesis.speak(u);
        }}
        </script>
    """, height=45)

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

def update_mastery(subject, chapter, score_percentage):
    if db_fs and not st.session_state.get('test_mode'):
        status = "MASTERED" if score_percentage >= 80 else "LEARNING"
        doc_id = f"{subject}_{chapter}".replace(" ", "_")
        db_fs.collection("Mastery").document(doc_id).set({
            "subject": subject, "chapter": chapter, 
            "status": status, "last_score": score_percentage,
            "last_updated": datetime.now()
        })

def log_mistake_recovery(subject, question, first_ans, correct_ans, recovered):
    if db_fs and not st.session_state.get('test_mode'):
        db_fs.collection("Mistakes").add({
            "date": datetime.now(), "subject": subject, "question": question, 
            "correct_answer": correct_ans, "first_answer": first_ans, 
            "recovered_successfully": recovered
        })

def log_work_time(subject, chapter, score_str, xp_earned, duration_mins):
    if db_fs and not st.session_state.get('test_mode'):
        db_fs.collection("Work_Log").add({
            "date": datetime.now(), "activity": "Test", "subject": subject, 
            "chapter": chapter, "score": score_str, "xp": xp_earned,
            "duration_mins": duration_mins
        })

# ==========================================
# 4. SIDEBAR & SECURE LOGIN
# ==========================================
with st.sidebar:
    st.header("🏆 Richard's Progress")
    st.subheader(level)
    st.write(f"**Badge:** {badge}")
    st.progress(min(xp / 2500.0, 1.0))
    st.write(f"**XP:** {xp} points")
    st.subheader("🔊 Audio Settings")
    components.html("""
        <div style="background:#1c2333; padding:10px; border-radius:10px; color:white;">
            <label style="font-size:13px;">Voice: </label>
            <select id="voiceSelect" onchange="localStorage.setItem('sg_voice', this.value)"
                style="padding:4px; border-radius:6px; width:100%; margin-bottom:8px;"></select>
            <label style="font-size:13px; margin-right:12px;">
                <input type="checkbox" id="muteBox" 
                    onchange="localStorage.setItem('sg_muted', this.checked ? 'true' : 'false')"> 
                🔇 Mute
            </label>
            <label style="font-size:13px;">
                <input type="checkbox" id="autoReadBox" 
                    onchange="localStorage.setItem('sg_autoread', this.checked ? 'true' : 'false')"> 
                ▶️ Auto-Read
            </label>
        </div>
        <script>
        function loadVoices() {
            var voices = window.speechSynthesis.getVoices();
            var sel = document.getElementById("voiceSelect");
            sel.innerHTML = "";
            voices.sort(function(a, b) {
                var aGB = a.lang.startsWith('en-GB') ? 0 : 1;
                var bGB = b.lang.startsWith('en-GB') ? 0 : 1;
                return aGB - bGB;
            });
            voices.forEach(function(v) {
                var opt = document.createElement("option");
                opt.value = v.name;
                opt.textContent = v.name + " (" + v.lang + ")";
                sel.appendChild(opt);
            });
            var saved = localStorage.getItem("sg_voice");
            if (saved) sel.value = saved;
            document.getElementById("muteBox").checked = localStorage.getItem("sg_muted") === "true";
            document.getElementById("autoReadBox").checked = localStorage.getItem("sg_autoread") === "true";
        }
        window.speechSynthesis.onvoiceschanged = loadVoices;
        setTimeout(loadVoices, 300);
        </script>
        """, height=140)
    st.divider()
   
    st.header("🔐 Login")
    user_mode = st.radio("Mode:", ["Student (Richard)", "Developer (Parent)"])
    
    if "is_dev" not in st.session_state: st.session_state.is_dev = False
    if "is_student" not in st.session_state: st.session_state.is_student = False
    if "test_mode" not in st.session_state: st.session_state.test_mode = False

    
    if user_mode == "Developer (Parent)":
        st.session_state.is_student = False
        if st.text_input("Parent Password:", type="password") == st.secrets["DEVELOPER_PASSWORD"]:
            st.session_state.is_dev = True
            st.success("Dev Access ✅")
            st.session_state.test_mode = st.checkbox("🧪 Test as Student (No Progress Saved)")
        else:
            st.session_state.is_dev = False
            st.session_state.test_mode = False
    else:
        st.session_state.is_dev = False
        st.session_state.test_mode = False
        if st.text_input("Student Password:", type="password") == st.secrets["STUDENT_PASSWORD"]:
            st.session_state.is_student = True
            st.success("Welcome Richard! ✅")
        else:
            st.session_state.is_student = False


# ==========================================
# 5. PARENT DASHBOARD (Phase 3: Analytics)
# ==========================================
if st.session_state.get("is_dev") and not st.session_state.get("test_mode"):
    st.header("👨‍💻 Parent Dashboard")
    
    if db_fs:
        # Fetch Work Log data for charts
        logs_ref = db_fs.collection("Work_Log").order_by("date").stream()
        logs_data = []
        for log in logs_ref:
            d = log.to_dict()
            d['date_str'] = d['date'].strftime("%d %b %H:%M")
            logs_data.append(d)
        
        df_logs = pd.DataFrame(logs_data)
        
        # --- AI WEEKLY REPORT GENERATOR ---
        st.subheader("🤖 AI Tutor Report")
        st.write("Click below to have the AI analyze Richard's recent data and generate a personalized report.")
        if st.button("Generate AI Report"):
            with st.spinner("AI is analyzing Richard's learning history..."):
                try:
                    recent_mistakes = list(db_fs.collection("Mistakes").order_by("date", direction=firestore.Query.DESCENDING).limit(5).stream())
                    mistakes_text = ""
                    for m in recent_mistakes:
                        d = m.to_dict()
                        mistakes_text += f"- Question: {d.get('question')} | Wrong Answer: {d.get('first_answer')} | Recovered: {d.get('recovered_successfully')}\n"
                    
                    recent_tests = list(db_fs.collection("Work_Log").order_by("date", direction=firestore.Query.DESCENDING).limit(5).stream())
                    tests_text = ""
                    for t in recent_tests:
                        d = t.to_dict()
                        tests_text += f"- Score: {d.get('score')} | Time: {d.get('duration_mins')} mins | Date: {d.get('date').strftime('%d %b')}\n"
                    
                    prompt = f"""You are an AI EdTech tutor writing a short weekly report for Richard's parents.
                    Here are his recent test scores: \n{tests_text}
                    Here are his recent mistakes: \n{mistakes_text}
                    
                    Write a short, 2-paragraph report. 
                    Paragraph 1: Summarize his performance (mention his effort and mistake recovery).
                    Paragraph 2: Give 2 actionable pieces of advice for the parent to help him improve.
                    Use a supportive and professional tone."""
                    
                    report = ask_ai(prompt)
                    st.info(report)
                except Exception as e:
                    st.error(f"Could not generate report: {e}")
        
        st.divider()
        # -----------------------------------

        # Create 3 Tabs for the Parent Dashboard
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["📈 Visual Analytics", "🏆 Topic Mastery", "❌ Recent Mistakes", "🎁 Reward Approvals", "📚 Upload Materials"])
        
        with tab1:
            st.subheader("Learning Analytics")
            if not df_logs.empty:
                def parse_score(s):
                    try:
                        num, den = s.split('/')
                        return (int(num) / int(den)) * 100
                    except:
                        return 0
                
                df_logs['Score %'] = df_logs['score'].apply(parse_score)
                
                # --- CALCULATE LEARNING BEHAVIOUR SCORE ---
                avg_score = df_logs['Score %'].mean()
                score_points = (avg_score / 100) * 40
                
                mistakes_docs = db_fs.collection("Mistakes").stream()
                total_mistakes = 0
                recovered_mistakes = 0
                for m in mistakes_docs:
                    total_mistakes += 1
                    if m.to_dict().get('recovered_successfully'): recovered_mistakes += 1
                
                recovery_rate = (recovered_mistakes / total_mistakes) if total_mistakes > 0 else 1.0
                recovery_points = recovery_rate * 30
                
                unique_days = len(set(df_logs['date'].dt.date))
                consistency_points = min((unique_days / 3) * 30, 30) 
                
                behaviour_score = int(score_points + recovery_points + consistency_points)
                
                st.markdown(f"### 🌟 Learning Behaviour Score: **{behaviour_score}/100**")
                st.caption(f"Score based on Accuracy ({int(score_points)}/40), Mistake Recovery ({int(recovery_points)}/30), and Consistency ({int(consistency_points)}/30).")
                st.divider()
                
                col1, col2 = st.columns(2)
                with col1:
                    fig_score = px.line(df_logs, x='date_str', y='Score %', title="Test Accuracy Over Time (%)", markers=True)
                    st.plotly_chart(fig_score, use_container_width=True)
                with col2:
                    fig_time = px.bar(df_logs, x='date_str', y='duration_mins', title="Time Spent per Test (Minutes)")
                    st.plotly_chart(fig_time, use_container_width=True)
            else:
                st.info("No test data logged yet. Complete a test to see charts.")
                
        with tab2:
            st.subheader("📈 Topic Mastery Status")
            mastery_docs = db_fs.collection("Mastery").stream()
            for m in mastery_docs:
                data = m.to_dict()
                color = "green" if data['status'] == "MASTERED" else "orange"
                st.markdown(f"**{data['subject']} - {data['chapter']}**: :{color}[{data['status']}] (Last Score: {data['last_score']}%)")
                
        with tab3:
            st.subheader("❌ Recent Mistakes (Recovery Log)")
            mistakes = db_fs.collection("Mistakes").order_by("date", direction=firestore.Query.DESCENDING).limit(10).stream()
            for m in mistakes:
                data = m.to_dict()
                recovered = "✅ Recovered" if data.get('recovered_successfully') else "❌ Not Recovered"
                with st.expander(f"{data.get('question')[:50]}... - {recovered}"):
                    st.write(f"**First Answer:** {data.get('first_answer')}")
                    st.write(f"**Correct Answer:** {data.get('correct_answer')}")
        with tab4:
            st.subheader("🎁 Reward Redemptions")
            st.write("Approve or reject Richard's reward requests.")
            
            try:
                redemptions = db_fs.collection("Redemptions").where("status", "==", "pending").stream()
                has_pending = False
                for r in redemptions:
                    has_pending = True
                    r_data = r.to_dict()
                    
                    # Use a clean container for each request
                    with st.container():
                        st.warning(f"**Request:** {r_data.get('reward_name')} (Cost: {r_data.get('cost')} XP)")
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("✅ Approve", key=f"app_{r.id}"):
                                db_fs.collection("Redemptions").document(r.id).update({"status": "approved"})
                                try:
                                    current_xp = int(progress_sheet.row_values(2)[1])
                                    progress_sheet.update('B2', [[max(0, current_xp - r_data.get('cost'))]])
                                except: pass
                                st.success("Approved!")
                                time.sleep(1)
                                st.rerun()
                        with col2:
                            if st.button("❌ Reject", key=f"rej_{r.id}"):
                                db_fs.collection("Redemptions").document(r.id).update({"status": "rejected"})
                                st.error("Rejected.")
                                time.sleep(1)
                                st.rerun()
                        st.divider()
                        
                if not has_pending:
                    st.info("No pending redemptions.")
            except Exception as e:
                st.error("Could not load redemptions.")
        with tab5:
            st.subheader("📚 Upload Materials")
            st.write("Upload PDFs to Firestore/GCS. The AI will extract the text to generate tests.")
            col1, col2, col3 = st.columns(3)
            with col1:
                up_subject = st.selectbox("Upload Subject:", list(CURRICULUM.keys()))
            with col2:
                up_book = st.selectbox("Upload Book:", list(CURRICULUM[up_subject].keys()))
            with col3:
                up_chapter = st.selectbox("Upload Chapter:", list(CURRICULUM[up_subject][up_book].keys()))
                
            mat_type = st.radio("Type:", ["Knowledge Base (Textbook)", "Question Bank (Exam Papers)"])
            
            # ... (rest of the upload code, just change subject/book/chapter to up_subject/up_book/up_chapter)
                
            uploaded_files = st.file_uploader("Upload PDFs", type=["pdf"], accept_multiple_files=True)
            
            if st.button("Process & Upload to Cloud"):
                if uploaded_files and db_fs and bucket:
                    for file in uploaded_files:
                        with st.spinner(f"Extracting & uploading {file.name}..."):
                            try:
                                reader = PdfReader(io.BytesIO(file.getvalue()))
                                extracted_text = "".join([page.extract_text() + "\n" for page in reader.pages])
                            except:
                                extracted_text = "No text could be extracted."
                            blob = bucket.blob(f"{up_subject}/{up_book}/{up_chapter}/{mat_type}/{file.name}")
                            blob.upload_from_string(file.getvalue(), content_type=file.type)
                            db_fs.collection("materials").document().set({
                                "subject": up_subject, "book_level": up_book, "chapter": up_chapter,
                                "type": mat_type, "file_name": file.name, "gcs_path": blob.name,
                                "extracted_text": extracted_text[:100000], "timestamp": firestore.SERVER_TIMESTAMP
                            })
                    st.success("Saved to Cloud!")
                    st.rerun()
        
            st.divider()
            st.subheader("☁️ Files in Cloud Database")
            docs = list(db_fs.collection("materials").order_by("timestamp", direction=firestore.Query.DESCENDING).stream())
            for doc in docs:
                data = doc.to_dict()
                col1, col2 = st.columns([5, 1])
                with col1:
                    st.write(f"**{data.get('subject')}** | {data.get('book_level')} | {data.get('chapter')} | {data.get('type')} | `{data.get('file_name')}`")
                with col2:
                    if st.button("🗑️", key=f"del_{doc.id}"):
                        try:
                            if data.get('gcs_path'):
                                bucket.blob(data['gcs_path']).delete()
                        except Exception:
                            pass
                        db_fs.collection("materials").document(doc.id).delete()
                        st.rerun()
# ==========================================
# 6. STUDENT VIEW
# ==========================================
if st.session_state.get("is_student") or st.session_state.get("test_mode"):
    if st.session_state.get("test_mode"):
        st.warning("🧪 **TEST MODE ACTIVE.** Progress will not be saved.")
        
    if "mode" not in st.session_state: 
        st.session_state.mode = "home"
    
    if st.session_state.get("mode") == "home":
        st.write("Welcome Richard! Choose your study mode:")
        
        # Resume Learning check
        if db_fs and not st.session_state.get("test_mode"):
                try:
                    recent_sessions = db_fs.collection("Sessions").order_by("last_updated", direction=firestore.Query.DESCENDING).limit(1).stream()
                    for sess in recent_sessions:
                        s_data = sess.to_dict()
                        if s_data.get("chat_history"):
                            with st.container():
                                st.info(f"📚 **Unfinished Lesson:** {s_data.get('subj')} - {s_data.get('chap')}")
                                if st.button("▶️ Resume Learning", key="resume_btn"):
                                    st.session_state.mode = "study_chat"
                                    st.session_state.study_info = (s_data.get('subj'), s_data.get('book'), s_data.get('chap'))
                                    st.session_state.chat_history = s_data.get('chat_history', [])
                                    st.session_state.current_subtopic_idx = s_data.get('subtopic_idx', 0)
                                    st.session_state.completed_subtopics = s_data.get('completed_subtopics', [])
                                    st.session_state.study_started = True
                                    st.session_state.session_id = sess.id
                                    st.rerun()
                except Exception:
                    pass
        
        subj = st.selectbox("Subject:", list(CURRICULUM.keys()))
        book = st.selectbox("Book:", list(CURRICULUM[subj].keys()))
        chap = st.selectbox("Chapter:", list(CURRICULUM[subj][book].keys()))

        subtopics = CURRICULUM[subj][book][chap]
        
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("🧑‍🏫 1-on-1 Teaching"):
                st.session_state.mode = "study_chat"
                st.session_state.study_info = (subj, book, chap)
                st.session_state.chat_history = []
                st.session_state.study_started = False
                st.session_state.current_subtopic_idx = 0
                st.session_state.completed_subtropics = []
                st.session_state.session_id = str(uuid.uuid4())
                st.rerun()
        with col2:
            if st.button("📝 Standard Practice"):
                st.session_state.mode = "test"
                st.session_state.test_info = (subj, book, chap)
                st.session_state.q_idx = 0
                st.session_state.answers = {}
                st.session_state.current_test = None
                st.session_state.test_results = None
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.test_start_time = time.time()
                st.rerun()
        with col3:
            if st.button("🔥 Hard Mode"):
                st.session_state.mode = "test"
                st.session_state.test_info = (subj, book, chap)
                st.session_state.q_idx = 0
                st.session_state.answers = {}
                st.session_state.current_test = None
                st.session_state.test_results = None
                st.session_state.session_id = str(uuid.uuid4())
                st.session_state.test_start_time = time.time()
                st.rerun()

        # --- REWARDS VAULT (Only visible in Student mode on Home screen) ---
        st.divider()
        st.subheader("🎁 The Rewards Vault")
        st.write("Spend your XP on real-life rewards! (Requires Parent Approval).")

        has_pending = False
        if db_fs:
            try:
                pending_reqs = list(db_fs.collection("Redemptions").where("status", "==", "pending").stream())
                if pending_reqs:
                    has_pending = True
                    for pr in pending_reqs:
                        pr_data = pr.to_dict()
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.info(f"⏳ Pending: {pr_data.get('reward_name')} (Cost: {pr_data.get('cost')} XP)")
                        with col2:
                            if st.button("❌ Cancel", key=f"cancel_{pr.id}"):
                                db_fs.collection("Redemptions").document(pr.id).delete()
                                st.success("Request cancelled.")
                                time.sleep(1)
                                st.rerun()
            except Exception as e:
                st.error(f"Pending check error: {e}")

        if not has_pending:
            col_v1, col_v2 = st.columns(2)
            with col_v1:
                if st.button("🎮 Redeem 1 Hour Gaming (Cost: 250 XP)", use_container_width=True):
                    try:
                        if xp >= 250:
                            db_fs.collection("Redemptions").add({
                                "reward_name": "1 Hour Gaming",
                                "cost": 250,
                                "status": "pending",
                                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            })
                            st.success("Request sent to Dad! Wait for approval.")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Not enough XP!")
                    except Exception as e:
                        st.error(f"Redeem error: {e}")

            with col_v2:
                if st.button("🍔 Redeem Fast Food Meal (Cost: 350 XP)", use_container_width=True):
                    try:
                        if xp >= 350:
                            db_fs.collection("Redemptions").add({
                                "reward_name": "Fast Food Meal",
                                "cost": 350,
                                "status": "pending",
                                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            })
                            st.success("Request sent to Dad! Wait for approval.")
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error("Not enough XP!")
                    except Exception as e:
                        st.error(f"Redeem error: {e}")

         # --- 1-ON-1 TEACHING MODE ---
    elif st.session_state.get("mode") == "study_chat":
                subj, book, chap = st.session_state.study_info
                subtopics = CURRICULUM.get(subj, {}).get(book, {}).get(chap, [])
                if not subtopics:
                    st.warning(f"No subtopics found for: {chap}")
                st.header(f"🧑‍🏫 1-on-1 Lesson: {subj} {book} {chap}")
                if st.button("⬅️ Exit Lesson"):
                    st.session_state.mode = "home"
                    st.rerun()
                    
                if not st.session_state.study_started:
                    with st.spinner("Teacher is finding the sub-topics..."):
                        context_text = ""
                        if db_fs:
                            chap_prefix = chap.split(":")[0].strip()          # "Ch 1"
                            chap_num = chap_prefix.replace("Ch", "").strip()   # "1"
                            docs = db_fs.collection("materials").where("subject", "==", subj).stream()
                            for doc in docs:
                                d = doc.to_dict()
                                stored_chap = str(d.get("chapter", ""))
                                file_name = str(d.get("file_name", "")).lower()
                                if (chap_prefix in stored_chap or f"Ch{chap_num}" in stored_chap.replace(" ", "")) and "answer key" not in file_name:
                                    context_text += d.get("extracted_text", "")
                        
                        if len(context_text) < 100:
                            st.warning("No textbook PDF uploaded yet. Using the MOE Syllabus Map instead.")
                            st.session_state.textbook_text = f"Subject: {subj}, Book: {book}, Chapter: {chap}. Subtopics: {', '.join(subtopics)}"
                        else:
                            st.session_state.textbook_text = context_text[:8000]
            
                        # THIS MUST RUN FOR BOTH PDF AND FALLBACK:
                        initial_prompt = f"""You are a patient, fun 1-on-1 MOE tutor for Richard. 
                            Textbook Context: {st.session_state.textbook_text}
                            
                            TASK:
                            1. Look at the Subtopics/Table of Contents in the text above. Start with the VERY FIRST sub-topic listed (e.g., 1.1 Equations of straight lines).
                            2. Explain the concept using a simple analogy. 
                            3. IMPORTANT: Draw a simple text-based graph (ASCII art) or diagram to help him visualize it. 
                            4. End by asking Richard ONE simple question."""
                        try:
                            first_response = ask_ai(initial_prompt)
                            st.session_state.chat_history.append({"role": "assistant", "content": first_response})
                        except Exception as e:
                            st.error(f"Failed to load lesson. Error: {e}")
                        st.session_state.study_started = True
                        st.rerun()
            
                for msg in st.session_state.chat_history:
                    with st.chat_message(msg["role"]):
                        st.markdown(msg["content"])
            
                if prompt := st.chat_input("Type your answer here..."):
                    st.session_state.chat_history.append({"role": "user", "content": prompt})
                    with st.chat_message("user"):
                        st.markdown(prompt)
            
                    with st.chat_message("assistant"):
                        with st.spinner("Thinking..."):
                            history_str = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.chat_history])
                            current_subtopic = subtopics[st.session_state.current_subtopic_idx]
                            next_subtopic = subtopics[st.session_state.current_subtopic_idx + 1] if st.session_state.current_subtopic_idx + 1 < len(subtopics) else "None"
                            
                            chat_prompt = f"""You are a 1-on-1 MOE tutor. Context: {st.session_state.textbook_text}
                                Current Sub-topic: "{current_subtopic}". Next (DO NOT TEACH YET): "{next_subtopic}".
                                Conversation: {history_str}
                                RULES: 
                                1. If he is correct, praise him and teach {next_subtopic}. Include a text-based graph if relevant.
                                2. If he is wrong, gently correct him (e.g., "Almost! You forgot to..."). Then ask a similar question.
                                3. Keep it conversational and encouraging."""
                            
                            response = ask_ai(chat_prompt)
                            if "move to" in response.lower() and next_subtopic != "None":
                                st.session_state.current_subtopic_idx += 1
                            st.session_state.chat_history.append({"role": "assistant", "content": response})
                            st.markdown(response)
    
        # --- TEST MODE ---
    elif st.session_state.get("mode") == "test":
            subj, book, chap = st.session_state.test_info
            
            if st.button("⬅️ Exit Test"):
                st.session_state.mode = "home"
                st.rerun()
                
            if st.session_state.get("test_results") is None and st.session_state.get("current_test") is None:
                st.header("📝 Generating your test...")
                q_count = 5 if st.session_state.get("test_mode") else 10
                with st.spinner(f"Teacher is preparing {q_count} questions..."):
                    context_text = ""
                    if db_fs:
                        chap_prefix = chap.split(":")[0].strip()
                        chap_num = chap_prefix.replace("Ch", "").strip()
                        docs = db_fs.collection("materials").where("subject", "==", subj).stream()
                        for d in docs:
                            data = d.to_dict()
                            stored_chap = str(data.get("chapter", ""))
                            file_name = str(data.get("file_name", "")).lower()
                            if (chap_prefix in stored_chap or f"Ch{chap_num}" in stored_chap.replace(" ", "")) and "answer key" not in file_name:
                                context_text += data.get("extracted_text", "")
                                break
                    
                    subtopics = ", ".join(CURRICULUM.get(subj, {}).get(book, {}).get(chap, []))
                    if len(context_text) < 100:
                        context_text = f"Subject: {subj}, Book: {book}, Chapter: {chap}. Use MOE Sec 2 syllabus subtopics: {subtopics}."
                    prompt = f"""Here is material from Richard's textbook:
                    {context_text}
                    The syllabus for this chapter is strictly: {subtopics}.
                    Generate exactly {q_count} multiple-choice questions. Output ONLY a valid JSON array: [{{"question": "...", "options": ["A) ...", "B) ..."], "answer": "A"}}]
                    """
                    try:
                        config = types.GenerateContentConfig(response_mime_type="application/json")
                        raw_json = ask_ai(prompt, config=config)
                        if raw_json.startswith("```json"): raw_json = raw_json[7:-3]
                        st.session_state.current_test = json.loads(raw_json)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed: {e}")
                        if st.button("Try Again"): st.rerun()
                        st.stop()
    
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
                    
                    if st.button("Next ➡️" if curr_idx < total_q - 1 else "Submit Test 🚀"):
                        if st.session_state.answers[curr_idx] == "--- Select ---":
                            st.warning("Please select an answer.")
                        elif curr_idx < total_q - 1:
                            st.session_state.q_idx += 1
                            st.rerun()
                        else:
                            st.session_state.test_results = True
                            st.rerun()
    
            else:
                st.header("📊 Results & Mastery Review")
                test_data = st.session_state.current_test
                score = 0
                wrong_questions = []
                
                for i, q in enumerate(test_data):
                    if st.session_state.answers[i].startswith(q['answer']): score += 1
                    else: wrong_questions.append((i, q))
                
                percentage = (score / len(test_data)) * 100
                duration_mins = round((time.time() - st.session_state.test_start_time) / 60, 1)
                base_xp = (score * 2) + 10
                
                update_mastery(subj, chap, percentage)
                log_work_time(subj, chap, f"{score}/{len(test_data)}", base_xp, duration_mins)
                save_progress(xp + base_xp)
                
                st.success(f"You scored {score}/{len(test_data)} ({percentage:.0f}%) in {duration_mins} minutes! Earned {base_xp} XP.")
                
                if percentage >= 80:
                    st.balloons()
                    st.info(f"🏅 **MASTERY ACHIEVED!** {chap} is now marked as MASTERED.")
                
                if wrong_questions:
                    st.divider()
                    st.subheader("🔍 Recovery Mode: Fix Your Mistakes")
                    for idx, q_data in wrong_questions:
                        st.markdown(f"**Original Question:** {q_data['question']}")
                        correct_opt = next((opt for opt in q_data['options'] if opt.startswith(q_data['answer'])), q_data['answer'])
                        st.error(f"You answered: {st.session_state.answers[idx]} | Correct: {correct_opt}")
                        help_key = f"help_shown_{idx}"
                        if st.button("💡 Show Me How (Step-by-Step Help)", key=f"help_btn_{idx}"):
                            with st.spinner("Teacher is explaining..."):
                                help_prompt = f"""Richard got this Sec 2 Math question wrong:
                                Question: {q_data['question']}
                                Options: {q_data['options']}
                                His Answer: {st.session_state.answers[idx]}
                                Correct Answer: {correct_opt}
                        
                                Explain step-by-step HOW to solve this question in simple, encouraging language for a Sec 2 student. Do not just give the answer — walk him through the method."""
                                st.session_state[help_key] = ask_ai(help_prompt)
                        
                        if help_key in st.session_state:
                            st.info(st.session_state[help_key])
                            add_read_aloud_button(st.session_state[help_key])
                                                                        
                        # --- Recovery Question ---
                                rec_key = f"rec_{idx}"
                                if rec_key not in st.session_state:
                                    with st.spinner("Generating a similar question..."):
                                        rec_prompt = f"Create ONE similar multiple-choice question to this: {q_data['question']}. Output ONLY JSON: {{\"question\": \"...\", \"options\": [\"A) ...\", \"B) ...\"], \"answer\": \"A\"}}"
                                        try:
                                            config = types.GenerateContentConfig(response_mime_type="application/json")
                                            st.session_state[rec_key] = json.loads(ask_ai(rec_prompt, config=config))
                                        except:
                                            continue
                        
                                rec_q = st.session_state[rec_key]
                                st.markdown(f"**Recovery Question:** {rec_q['question']}")
                                rec_ans = st.radio("Select:", ["--- Select ---"] + rec_q['options'], key=f"rec_ans_{idx}")
                        
                                if st.button("Submit Recovery", key=f"rec_btn_{idx}"):
                                    if rec_ans.startswith(rec_q['answer']):
                                        st.success("🎉 Correct! You have recovered from this mistake.")
                                        log_mistake_recovery(subj, q_data['question'], st.session_state.answers[idx], correct_opt, True)
                                    else:
                                        st.error(f"Still incorrect. The correct answer was {rec_q['answer']}.")
                                        with st.spinner("Teacher is explaining..."):
                                            explain_prompt = f"""Explain step-by-step how to solve this question for a Sec 2 student:
                                            Question: {rec_q['question']}
                                            Correct Answer: {rec_q['answer']}
                                            Make it simple and encouraging."""
                                            st.info(ask_ai(explain_prompt))
                                        log_mistake_recovery(subj, q_data['question'], st.session_state.answers[idx], correct_opt, False)
                        
                                # --- Step-by-Step Help Button ---
                                help_key = f"help_shown_{idx}"
                                if st.button("💡 Show Me How (Step-by-Step Help)", key=f"help_btn_{idx}"):
                                    with st.spinner("Teacher is explaining..."):
                                        help_prompt = f"""Richard got this Sec 2 Math question wrong:
                                        Question: {q_data['question']}
                                        Options: {q_data['options']}
                                        His Answer: {st.session_state.answers[idx]}
                                        Correct Answer: {correct_opt}
                        
                                        Explain step-by-step HOW to solve this question in simple, encouraging language for a Sec 2 student. Do not just give the answer — walk him through the method."""
                                        st.session_state[help_key] = ask_ai(help_prompt)
                        
                                # --- Help Explanation + Follow-up Chat ---
                                if help_key in st.session_state:
                                    st.info(st.session_state[help_key])
                                    add_read_aloud_button(st.session_state[help_key])
                        
                                    # --- Follow-up Q&A Chat for this mistake ---
                                    chat_key = f"rec_chat_{idx}"
                                    if chat_key not in st.session_state:
                                        st.session_state[chat_key] = []
                        
                                    for cmsg in st.session_state[chat_key]:
                                        with st.chat_message(cmsg["role"]):
                                            st.markdown(cmsg["content"])
                                            if cmsg["role"] == "assistant":
                                                add_read_aloud_button(cmsg["content"])
                        
                                    follow_q = st.text_input(
                                        "Still confused? Ask your teacher here (e.g. Why put 0?):",
                                        key=f"follow_input_{idx}"
                                    )
                                    if st.button("Ask Teacher", key=f"follow_btn_{idx}") and follow_q.strip():
                                        st.session_state[chat_key].append({"role": "user", "content": follow_q})
                                        with st.spinner("Teacher is answering..."):
                                            follow_prompt = f"""You are a patient Sec 2 Math tutor for Richard.
                                            Original Question: {q_data['question']}
                                            Correct Answer: {correct_opt}
                                            Previous Explanation: {st.session_state[help_key]}
                                            Richard's follow-up question: "{follow_q}"
                        
                                            Answer his specific question clearly and simply, using a short example. Do not move on until he understands."""
                                            reply = ask_ai(follow_prompt)
                                        st.session_state[chat_key].append({"role": "assistant", "content": reply})
                                        st.rerun()
                        
                        if st.button("Return Home"):
                            st.session_state.mode = "home"
                            st.session_state.test_results = None
                            st.rerun()
