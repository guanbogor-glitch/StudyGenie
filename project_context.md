# Project: StudyGenie AI - Master Codebase Context (v5.0)

## 1. Project Overview
A personalized AI tutor for Richard (Singapore Secondary 2). 
**Context:** Richard needs foundational support. The app acts as a 1-on-1 MOE teacher, teaching sub-topics step-by-step, ensuring mastery, and building confidence.

## 2. Tech Stack & Architecture
- **Frontend:** Streamlit (Python).
- **AI Engine:** Google Gemini API. 
  - *Verified Models:* `gemini-3.5-flash` (Primary), `gemini-3.5-flash-lite`, `gemini-flash-latest`.
  - *Anti-Loop Rule:* Never use older models (like 1.5 or 2.5) as they cause 404 errors. 
- **File Storage:** Google Cloud Storage (GCS). Bucket: `studygenie-materials-guan`.
- **NoSQL DB (Core Analytics):** Google Firestore. 
  - Collection `materials`: Stores textbook/exam text.
  - Collection `Sessions`: Handles page refresh recovery.
  - Collection `Mistakes`: Stores wrong answers for analytics.
  - Collection `Work_Log`: Stores test completion history.
- **Relational DB (Backup/View):** Google Sheets (Tabs: `Progress`, `Work_Log`).
- **PDF Engine:** `pypdf` for extracting text.

## 3. Data Structures & Technical Fixes
### A. Firestore `Sessions` (Session Recovery)
- **Problem Fixed:** When users refresh the browser, Streamlit's `st.session_state` clears, losing test progress.
- **Solution:** Every time a question is answered, save the state to Firestore. 
- **Critical Fix:** `st.session_state.answers` uses integer keys (0, 1, 2). Firestore requires strings. Therefore, ALWAYS convert to JSON string via `json.dumps()` before saving, and `json.loads()` when resuming.

### B. Firestore `Mistakes` & `Work_Log`
- Replaced Google Sheets for data storage to allow complex queries (Phase 2/3).

### C. The Anti-Loop AI Engine
- **Problem Fixed:** Double-clicking submit or AI timeouts caused infinite loading loops.
- **Solution:** The `ask_ai` function includes a 3-retry exponential backoff (wait 1s, 2s, 4s). If all fail, it throws an error to the UI so the button re-enables. Every test session gets a UUID (`st.session_state.session_id`) to prevent duplicate processing.

## 4. Core Pedagogical Rules (The "Cope & Progress" System)
1. **1-on-1 Teaching Mode (Sub-topic Pacing):**
   - The AI must start at the first sub-topic (e.g., 1.1). 
   - It explains a concept using a real-world analogy and asks ONE question.
   - It CANNOT advance to the next sub-topic until Richard answers correctly. 
2. **Progressive Test Mode:**
   - Q1-Q3: Warm-up. Q4-Q7: Standard. Q8-Q10: Challenging.
   - **Formatting Rule:** If multiple equations exist, force `AND` on a new line: `2x + y = 10 \n AND \n x - y = 2`.
3. **Mastery Loop (Test Review):**
   - Wrong answers are explained. 
   - A NEW, similar question is generated immediately. The student must answer it to finish the review.

## 5. Security & State
- Developer Mode Password: `parent123`.
- **Test Mode:** If `st.session_state.test_mode` is True, the app WILL NOT write to Firestore or Google Sheets.

## 6. Next Steps (Phase 2 Roadmap)
- Implement Active Time Tracking (Heartbeat mechanism).
- Implement Topic Mastery Levels (NOT STARTED -> LEARNING -> MASTERED).
- Build the Spaced Repetition scheduler.
