# Project: StudyGenie AI - Master Codebase Context (v6.8)

## 1. Project Overview
A personalized AI tutor for Richard (Sec 2, Jurong Secondary). Built with Streamlit, Google Cloud, and Gemini API. **Public GitHub repo** (`guanbogor-glitch/StudyGenie`).

## 2. Tech Stack & Data Architecture
- **AI:** `gemini-3.5-flash` (fallback: `gemini-3.5-flash-lite`, `gemini-flash-latest`, exponential backoff retry). Paid Gemini API plan — trim chat history to last 6 messages (`chat_history[-6:]`) and limit replies to ~120–150 words to control token cost.
- **File Storage:** GCS bucket `studygenie-materials-guan`.
- **NoSQL DB:** Firestore (`db_fs`):
  - `materials`: textbook text + metadata
  - `Sessions`: lesson resume state (`subj`, `book`, `chap`, `subtopic_idx`, `completed_subtopics`, `chat_history`, `last_updated`)
  - `Mistakes`: wrong answers + recovery status
  - `Work_Log`: test scores + time spent
  - `Mastery`: MASTERED vs LEARNING
  - `Redemptions`: pending/approved/rejected rewards
- **Relational DB:** Google Sheets (`Progress` cell `B2` for XP; `Work_Log` tab). Key: `1Lo-X7A7y0UTgCJqDTiDp87YHtohxOLJF3_qnkvGvXOA`.
- **Cloud Init:** `get_cloud_clients()` and `get_sheets()` with `@st.cache_resource`, credentials from `st.secrets["gcp_service_account"]`.

## 3. Security & Secrets (Public Repo Safe)
- **All secrets loaded from `st.secrets`** (configured in Streamlit Cloud → Settings → Secrets, NOT committed to GitHub):
  - `STUDENT_PASSWORD` (`richard123`)
  - `DEVELOPER_PASSWORD` (`parent123`)
  - `GEMINI_API_KEY`
  - `gcp_service_account` (service account JSON)
- **`.gitignore`** blocks: `.streamlit/secrets.toml`, `.env`, `.env.*`, `*service-account*.json`, `credentials*.json`, `*.pem`, `*.key`, `__pycache__/`, `*.pyc`.
- **NEVER** hardcode passwords/keys in `app.py` or `project_context.md`.
- **Role variables:** `user_mode` sidebar radio; `st.session_state.is_student`, `is_dev`, `test_mode`. `st.session_state.mode` is strictly navigation (`"home"`, `"study_chat"`, `"test"`).

## 4. Core Features
1. **Master `CURRICULUM` dict:** Subject → Book (Sec 2A/2B) → Chapter → Subtopics. Always use `CURRICULUM[subj][book][chap]`.
2. **1-on-1 Teaching:** Chat tutor, progress checklist (`completed_subtopics`), quick buttons (`❓ Why is that?`, `🐢 Slower Please`, `➕ Another Example`, `✅ Got it, next`), Firestore `Sessions` save for Resume Learning, audio read-aloud.
3. **Progressive Testing:** 10 questions for Student; **5 questions in Developer Test Mode** (`q_count = 5 if test_mode else 10`), strict JSON output.
4. **Session Recovery:** `▶️ Resume Learning` banner on Home from Firestore `Sessions` (skipped in `test_mode`).
5. **Mastery Engine:** Score ≥ 80% → `MASTERED`.
6. **Recovery Loop:** Similar question + `💡 Show Me How` step-by-step explanation + follow-up Q&A (`Still confused? Ask your teacher...` + `Ask Teacher`), with audio.
7. **Parent Dashboard:** 5 tabs (Visual Analytics, Topic Mastery, Recent Mistakes, Reward Approvals, Upload Materials) + Learning Behaviour Score + AI Tutor Report.
8. **Rewards Vault:** Student Home only; pending check + Cancel; Redeem buttons (250 XP Gaming, 350 XP Fast Food); Parent approves/rejects in Tab 4.
9. **Global Audio Settings (Sidebar, $0 Gemini cost):** Browser Web Speech API via `add_read_aloud_button(text)`, Voice dropdown (`en-GB` first, rate `0.95`), `🔇 Mute`, `▶️ Auto-Read` (default OFF), persisted in `localStorage`.

## 5. Code Rules (Do Not Break)
- Use `.get()` for all `st.session_state` keys.
- Indent `with tabX:` and all `elif mode == ...` blocks strictly by 4 spaces (verify line alignment carefully when editing on GitHub web).
- `st.rerun()` after reward redemption, cancel, or follow-up chat append.
- Rewards Vault inside `mode == "home"`.
- Never use `SYLLABUS`; use `CURRICULUM`.
- Tab 5 upload uses `up_subject`, `up_book`, `up_chapter`.
- Wrap GCS delete in `try/except`.
- Chapter matching for `materials`: flexible prefix (`chap_prefix in stored_chap or f"Ch{chap_num}" in stored_chap.replace(" ", "")`) + exclude `"answer key"`.
- Fallback to MOE syllabus text if extracted PDF text < 100 chars.
- Recovery block (`rec_key`, `if rec_key not in...`) must be sibling to `if help_key...` inside `for idx, q_data in wrong_questions:`, with `except:` aligned to `try:`.

## 6. Recent Fixes (v6.8)
- Added `.gitignore` and moved passwords/keys to `st.secrets` (Streamlit Cloud Secrets).
- Fixed multiple indentation errors in 1-on-1 and Recovery Mode (`rec_key` at 24 spaces, `except:` aligned with `try:`, `st.rerun()` inside `Return Home`).
- Implemented all 5 audio/UX upgrades (Voice/Mute/Auto-Read, Quick buttons, Hybrid subtopic progression, Recovery audio, Firestore Resume).
- Limited Developer Test Mode to 5 questions; Student stays 10.
