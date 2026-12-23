Project: StudyGenie AI - Master Codebase Context (v6.6)

1. Project Overview

A personalized AI tutor for Richard (Sec 2, Jurong Secondary). Built with Streamlit, Google Cloud, and Gemini API.

2. Tech Stack & Data Architecture

· AI: gemini-3.5-flash (fallback to gemini-3.5-flash-lite, gemini-flash-latest with exponential backoff retry).
· File Storage: Google Cloud Storage (GCS) bucket studygenie-materials-guan.
· NoSQL DB: Google Firestore (db_fs).
  · materials: Textbook text (subject, book_level, chapter, type, file_name, gcs_path, extracted_text, timestamp).
  · Sessions: Refresh recovery.
  · Mistakes: Wrong answers & recovery status (date, subject, question, correct_answer, first_answer, recovered_successfully).
  · Work_Log: Test scores and time spent (date, activity, subject, chapter, score, xp, duration_mins).
  · Mastery: Mastered vs Learning status (subject, chapter, status, last_score, last_updated).
  · Redemptions: Pending/Approved/Rejected reward requests (reward_name, cost, status, date).
· Relational DB: Google Sheets (Progress tab cell B2 for XP; Work_Log tab). Spreadsheet key: 1Lo-X7A7y0UTgCJqDTiDp87YHtohxOLJF3_qnkvGvXOA.
· Cloud Init: get_cloud_clients() and get_sheets() cached with @st.cache_resource. Credentials loaded from st.secrets["gcp_service_account"].

3. Security & Auth

· Student Password: [store securely in steamlite secret] (sets st.session_state.is_student = True).
· Developer Password: [store securely in steamlite secret] (sets st.session_state.is_dev = True).
· Role Variable: user_mode radio in sidebar ("Student (Richard)" or "Developer (Parent)").
· Test Mode: Developer checkbox (st.session_state.test_mode) to test Student view without saving to DB/Sheets.
· Important: st.session_state.mode is strictly for Student navigation ("home", "study_chat", "test"). Never use st.session_state.mode for auth/role checks.

4. Core Features

1. Master Curriculum Map (CURRICULUM dict): Hardcoded Subject → Book (Sec 2A/2B) → Chapter → Sub-topics list to prevent AI hallucination. (Note: previously referenced as SYLLABUS in older snippets; must now always use CURRICULUM[subj][book][chap]).
2. 1-on-1 Teaching: Chat interface that won't advance until Richard answers correctly.
3. Progressive Testing: 10 questions, filtered by Subject & Chapter, generated as strict JSON.
4. Session Recovery: "Resume Learning" button if the page is refreshed.
5. Mastery Engine: Scores >= 80% mark a chapter as MASTERED.
6. Recovery Loop: Similar question generated for wrong answers; logs recovery success.
7. Parent Analytics Dashboard: 5 Tabs (Visual Analytics, Topic Mastery, Recent Mistakes, Reward Approvals, Upload Materials).
8. Learning Behaviour Score: Out of 100 (Accuracy 40%, Recovery 30%, Consistency 30%).
9. AI Tutor Report: Generates a personalized 2-paragraph parent report via AI.
10. Rewards Vault:
    · Shown only inside Student Home view (mode == "home").
    · Checks Firestore Redemptions for status == "pending". If pending exists, shows pending banner + Cancel button.
    · If not has_pending, shows Redeem buttons (1 Hour Gaming: 250 XP; Fast Food Meal: 350 XP).
    · Writes new request to Firestore Redemptions with status: "pending" and date string.
    · Parents approve/reject in Parent Dashboard Tab 4 (Reward Approvals). Approval deducts XP from Google Sheets.

5. Code Rules (Do Not Break)

· Always use st.session_state.get("mode"), st.session_state.get("is_student"), st.session_state.get("is_dev"), st.session_state.get("test_mode") to prevent KeyErrors.
· All code inside with tabX: must be indented by 4 spaces.
· Always include st.rerun() after a successful reward redemption request or cancellation.
· Rewards Vault must be indented inside the Student view block (if st.session_state.get("is_student") or st.session_state.get("test_mode"):), and specifically inside if st.session_state.get("mode") == "home":.
· elif st.session_state.get("mode") == "study_chat": and elif st.session_state.get("mode") == "test": must align at the same indentation level as if st.session_state.get("mode") == "home": (4 spaces inside Student view).
· Never use SYLLABUS; always use CURRICULUM.
· In Tab 5 (Upload Materials), use up_subject, up_book, up_chapter consistently (not subject, book_level, chapter).
· Firestore dates should use string format datetime.now().strftime("%Y-%m-%d %H:%M:%S") for Redemptions to avoid serialization issues.

6. Recent Fixes Applied (v6.6)

· Fixed IndentationError at lines 105–107 in get_cloud_clients() (st.error and return indented inside except).
· Added st.error(f"Cloud connection error: {e}") in get_cloud_clients() to surface silent credential failures.
· Replaced SYLLABUS[chap] with CURRICULUM.get(subj, {}).get(book, {}).get(chap, []) to fix NameError at line 542.
· Moved Rewards Vault inside Student Home (mode == "home") and fixed role check so buttons show for Student and don't crash/blank in Developer mode.
· Added try/except around Firestore pending check and redemption writes.
· Removed duplicate/misindented vault block that hid learning buttons after clicking quizzes.
