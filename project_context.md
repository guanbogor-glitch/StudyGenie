# Project: StudyGenie AI - Master Codebase Context (v4.0)

## 1. Project Overview
A personalized AI tutor for Richard (Singapore Secondary 2, Jurong Secondary School). 
**Context:** Richard scored 45% in Sec 1. He needs foundational support. The app acts as a 1-on-1 MOE teacher, teaching sub-topics step-by-step, ensuring mastery before advancing, and building confidence without overwhelming him.

## 2. Tech Stack & Architecture
- **Frontend:** Streamlit (Python).
- **AI Engine:** Google Gemini API. 
  - *Models used:* `gemini-2.5-flash` (Primary), `gemini-2.5-pro`, `gemini-3.5-flash`.
  - *Rule:* JSON mode (`response_mime_type="application/json"`) is used to prevent parsing crashes.
- **File Storage:** Google Cloud Storage (GCS). Bucket: `studygenie-materials-guan`.
- **NoSQL DB:** Google Firestore (Collection: `materials`).
- **Relational DB:** Google Sheets (Tabs: `Progress`, `Mistakes`, `Work_Log`).
- **PDF Engine:** `pypdf` for extracting text from textbook/exam PDFs.

## 3. Data Structures
### A. Google Cloud Storage (GCS)
Path: `/[Subject]/[Book_Level]/[Chapter]/[Material_Type]/[Filename].pdf`

### B. Firestore (`materials` collection)
Fields: `subject`, `book_level`, `chapter`, `type`, `file_name`, `gcs_path`, `extracted_text` (max 100k chars), `timestamp`.

### C. Google Sheets (`StudyGenie_Data`)
- **Tab 1: Progress** | `Student_Name` | `XP` | `Level` | `Badge`
- **Tab 2: Mistakes** | `Date` | `Subject` | `Question` | `Correct_Answer` | `Richard_Answer`
- **Tab 3: Work_Log** | `Date` | `Activity` | `Subject` | `Chapter` | `Score` | `Result` | `XP_Earned` | `Teacher_Note`

## 4. Syllabus Map (Hardcoded Logic)
The AI MUST follow this exact sub-topic progression based on the textbook.
```json
{
  "Math_Sec2A": {
    "Chapter 1": ["1.1 Equations of straight lines", "1.2 Graphs of linear equations (ax + by = k)", "1.3 Graphical method for simultaneous equations", "1.4 Algebraic methods for simultaneous equations", "1.5 Real-world applications"],
    "Chapter 2": ["2.1 Simple inequalities", "2.2 Solving simple linear inequalities", "2.3 Solving problems involving linear inequalities"],
    "Chapter 3": ["3.1 Addition and subtraction of quadratic expressions", "3.2 Expansion of (a+b)(c+d)", "3.3 Expansion of quadratic expressions", "3.4 Factorisation of quadratic expressions", "3.5 Factorisation into (a+b)(c+d)"],
    "Chapter 4": ["4.1 Expansion using special identities", "4.2 Factorisation using special identities"],
    "Chapter 5": ["5.1 Solving quadratic equations by factorisation", "5.2 Quadratic functions and graphs"],
    "Chapter 6": ["6.1 Algebraic fractions", "6.2 Multiplication and division", "6.3 Addition and subtraction", "6.4 Solving equations involving fractions", "6.5 Manipulation of formulae"],
    "Chapter 7": ["7.1 Direct proportion", "7.2 Algebraic and graphical representations", "7.3 Other forms of direct proportion", "7.4 Inverse proportion", "7.5 Algebraic and graphical representations of inverse", "7.6 Other forms"]
  }
}
