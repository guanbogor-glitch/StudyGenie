# Project: StudyGenie AI - Master Codebase Context (v5.5)

## 1. Project Overview
A personalized, supportive AI tutor for Richard (Singapore Secondary 2, Jurong Secondary School). 
**Context:** Richard scored 45% in Sec 1. The app is designed to act as a 1-on-1 MOE teacher, building foundational confidence, teaching sub-topics step-by-step, and ensuring mastery before advancing. The system must not overwhelm him.

## 2. Tech Stack & Architecture
- **Frontend:** Streamlit (Python).
- **AI Engine:** Google Gemini API. 
  - *Verified Models:* `gemini-3.5-flash` (Primary), `gemini-3.5-flash-lite`, `gemini-flash-latest`. 
  - *Anti-Loop Rule:* Use `time.sleep(2 ** attempt)` for exponential backoff on retries. Never use older models (1.5/2.5) as they cause 404 errors.
- **File Storage:** Google Cloud Storage (GCS). Bucket: `studygenie-materials-guan`.
- **NoSQL DB (Core Analytics):** Google Firestore.
  - `materials`: Stores extracted textbook/exam text.
  - `Sessions`: Handles page refresh recovery (MUST use `json.dumps()` for the answers dictionary to prevent Firestore `ValueError`).
  - `Mistakes`: Stores wrong answers, first attempt, and recovery status.
  - `Work_Log`: Stores test completion history and duration.
  - `Mastery`: Tracks if a chapter is "MASTERED" (>=80%) or "LEARNING".
- **Relational DB (Parent Backup):** Google Sheets (`Progress` tab for XP).
- **PDF Engine:** `pypdf` for extracting text.

## 3. Security & Access Control
- **Student Password:** `richard123` (Required to access Student View).
- **Developer Password:** `parent123` (Required to access Parent Dashboard).
- **Developer Test Mode:** A checkbox (`test_mode`) that allows the parent to test the app WITHOUT saving any data to Firestore or Google Sheets.

## 4. Core Features Built (Phase 1 & 2)
1. **Syllabus Map:** Hardcoded sub-topics (1.1, 1.2, etc.) to prevent the AI from hallucinating unrelated topics.
2. **1-on-1 Teaching Mode:** A chat interface where the AI teaches sub-topic by sub-topic. It will not advance until Richard answers correctly.
3. **Progressive Test Mode:** Generates 10 questions. Strictly filtered by Subject AND Chapter to prevent cross-contamination of data.
4. **Session Recovery:** If Richard refreshes the page, a "Resume Learning" button appears, restoring his exact question and answers via Firestore.
5. **Mastery Engine:** If a test score is >=80%, the chapter is marked as `MASTERED`. Otherwise, `LEARNING`.
6. **Recovery Loop (Mistake Correction):** When reviewing test results, if he got a question wrong, the AI generates a NEW, similar question. He must answer this to complete the review.
7. **Time Tracking:** Records how many minutes he spent on the test (from click Start to Submit).

## 5. Core Pedagogical Rules (Strict Prompts)
- **Equation Formatting:** If multiple equations exist, force a newline: `2x + y = 10 \n AND \n x - y = 2`.
- **Test Generation:** Use JSON format `[{"question": "...", "options": ["A) ...", "B) ..."], "answer": "A"}]`.
- **Hints:** No fluffy words. Give the first mathematical step directly.

## 6. The Syllabus Map (Hardcoded in Code)
```json
{
  "Ch 1": ["1.1 Equations of straight lines", "1.2 Graphs of linear equations (ax + by = k)", "1.3 Graphical method", "1.4 Algebraic methods", "1.5 Real-world applications"],
  "Ch 2": ["2.1 Simple inequalities", "2.2 Solving simple linear inequalities", "2.3 Solving problems"]
}
