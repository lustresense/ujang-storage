# LMS Attendance Surveys & Auto-Graded Homework Workflows

Procedures and verification rules for online university courses (e.g., UTokyo GCI, OmniCampus, edX, Coursera) that combine LMS surveys for attendance and code-grader platforms for assignments.

## 1. Asynchronous LMS Attendance Surveys

Many large-cohort global courses do not take live attendance in Zoom. Instead, attendance is verified through an LMS questionnaire / survey (e.g., OmniCampus, Moodle, Canvas).

### Key Mechanics
- **Window:** Usually opens on lecture day and stays open for 1–2 weeks (e.g., until the start of the next or subsequent lecture).
- **Strict Cutoff:** Typically no late submissions allowed for attendance surveys. Submitting even 1 minute late results in zero attendance credit.
- **Required Minimums:** Often requires a minimum number of completed surveys (e.g., 7 of 14) for completion.
- **Character Requirements:** Open-ended fields (e.g., "What did you learn today?") typically enforce minimum character counts (e.g., 50–1000 characters). Always provide substantive technical summaries covering topics taught, not generic filler.

### Survey Draft Assistance Checklist
1. Draft ratings for overall satisfaction, content appropriateness, instructor pacing, and self-evaluation.
2. Provide a technically accurate, dense response (>50 characters) referencing concrete algorithms, libraries, or concepts covered in that specific lecture.
3. Clearly mark optional versus required questions so the student can submit quickly.

## 2. Notebook Auto-Graders & Submission Rules

When courses provide Jupyter starter notebooks (e.g., `HW1 for Session2.ipynb`) for automated evaluation:

### Extraction and Function Isolation
- Graders typically evaluate a single pure function (e.g., `def homework(a):`).
- **Never include imports:** Graders supply the runtime environment with pre-imported libraries (`import numpy as np`, etc.). Including imports inside the submission box can cause syntax or runtime re-evaluation errors.
- **Never include I/O:** Do not include `print()`, file downloads, `open()`, or data-loading cells in the submission box.
- **Copy exact function signature:** Copy from `def homework(...):` to the final `return` statement.

### Grading Behavior & Resubmission
- **Latest is final:** In systems like OmniCampus, the recorded score is the **latest** submission, not the highest score. If a student gets 3.0 and resubmits getting 0.0, the recorded grade becomes 0.0. Stop resubmitting once full points are achieved.
- **Resubmission:** Multiple submissions are allowed within the active window without penalty to fix bugs.
- **Late submission penalty:** A secondary late window often exists, but caps maximum score (e.g., max 2.0 instead of 3.0). Prioritize on-time submissions for Honors/Outstanding tracks.

## 3. Meeting Recording & Media Capture Evaluation

When students ask about automating video/audio capture for Zoom/Meet lectures:

| Approach | Feasibility | Risk / Friction | Recommendation |
|---|---|---|---|
| **Transcript-First (LMS / Docs)** | Highest | Zero | **Primary.** Official transcripts + slides cover 95% of analysis needs at minimal token cost. |
| **In-Browser Screen Recorder (e.g. Screenity)** | High | Browser permissions, local CPU | **Recommended fallback** when visual demo is needed. Saves directly to Google Drive without local clutter. |
| **Local System Audio (e.g. Meetily)** | High | Requires local whisper/runtime | Good fallback if official transcript is unavailable or poor quality. |
| **Zoom Headless SDK Bots (Docker/K8s)** | Very Low | Severe. Easily flagged as bot, breaks permission models, high infra maintenance | **Avoid.** Disproportionate overhead for course attendance. |
