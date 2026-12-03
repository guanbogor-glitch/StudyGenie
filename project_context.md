# Project: StudyGenie AI - Master Codebase Context (v6.5)

## 1. Project Overview
A personalized AI tutor for Richard (Sec 2, Jurong Secondary). Built with Streamlit, Google Cloud, and Gemini API.

## 2. Tech Stack & Data Architecture
- **AI:** `gemini-3.5-flash` (with exponential backoff retry).
- **File Storage:** Google Cloud Storage (GCS).
- **NoSQL DB:** Google Firestore.
  - `materials`: Textbook text.
  - `Sessions`: Refresh recovery.
  - `Mistakes`: Wrong answers & recovery status.
  - `Work_Log`: Test scores and time spent.
  - `Mastery`: Mastered vs Learning status.
  - `Redemptions`: Pending/Approved reward requests.
- **Relational DB:** Google Sheets (`Progress` tab for XP).

## 3. Security
- **Student Password:** `richard123`
- **Developer Password:** `parent123`
- **Test Mode:** A developer toggle to test without saving to the database.

## 4. Core Features
1. **Syllabus Map:** Hardcoded sub-topics (1.1, 1.2, etc.) to prevent AI hallucination.
2. **1-on-1 Teaching:** Chat interface that won't advance until Richard answers correctly.
3. **Progressive Testing:** 10 questions, filtered by Subject & Chapter.
4. **Session Recovery:** "Resume Learning" button if the page is refreshed.
5. **Mastery Engine:** Scores >= 80% mark a chapter as MASTERED.
6. **Recovery Loop:** Similar question generated for wrong answers.
7. **Parent Analytics Dashboard:** 4 Tabs (Charts, Mastery, Mistakes, Reward Approvals).
8. **Learning Behaviour Score:** Out of 100 (Accuracy 40%, Recovery 30%, Consistency 30%).
9. **AI Tutor Report:** Generates a personalized parent report via AI.
10. **Rewards Vault:** Richard redeems XP for real-world rewards. Parents approve/reject in the dashboard.

## 5. Code Rules (Do Not Break)
- Always use `st.session_state.get("mode")` instead of `st.session_state.mode` to prevent KeyErrors.
- All code inside `with tabX:` must be indented by 4 spaces.
- Always include `st.rerun()` after a successful reward redemption request.
