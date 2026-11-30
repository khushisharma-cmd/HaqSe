# HaqSe — Voice-first Citizen Services MVP

**Your voice. Your rights. Your government.**

This round's MVP combines three citizen-facing capabilities in one prototype:

1. **Scheme discovery** — indicative matching against a small demo catalogue (PM-KISAN, PM-JAY, NSAP and NSP).
2. **Form Saathi** — explains common form fields one at a time, accepts typed or browser voice answers, reads field guidance, and produces a reviewable preparation checklist. It does not submit official forms.
3. **Civic grievance filing and tracking** — structures a complaint, suggests a department, stores a local demo record and creates a tracking ID.

It also includes a simple officer dashboard with complaint counts, area/category clusters and editable demo statuses.

## Run on Windows (PowerShell)

Open PowerShell in this project folder and run:

```powershell
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload
```

Then open **http://127.0.0.1:8000** in Chrome or Edge. Allow microphone access if you want to use voice input. Keep the terminal open while demonstrating the app.

Optional API documentation: **http://127.0.0.1:8000/docs**

## Suggested 3-minute demo

1. **Home (15 sec):** Explain that HaqSe has one voice interface for benefits, forms and civic issues.
2. **Scheme discovery (30 sec):** Say “I am a student” or load a student profile manually; show the NSP possible match and its caveat.
3. **Form Saathi (60 sec):** Select National Scholarship Portal. Answer each question by typing or pressing the microphone. Review the summary and show the field explanations / checklist.
4. **Grievance (40 sec):** Enter “There is a large pothole on our road” and Ward 12; create a demo complaint ID.
5. **Officer view (25 sec):** Refresh the dashboard and show the complaint queue and area/category grouping. Change the demo status to “Under review”.
6. **Track (10 sec):** Paste the ID into Track complaint and demonstrate the spoken status response.

## Main API routes

- `GET /api/health`
- `GET /api/schemes`
- `POST /api/match`
- `GET /api/form-guides`
- `GET /api/form-guides/{form_id}`
- `POST /api/grievances`
- `GET /api/grievances/{grievance_id}`
- `GET /api/dashboard`
- `POST /api/demo/status/{grievance_id}?status=Under%20review`
- `GET/POST /api/enquiries`

## What is implemented vs simulated

**Implemented locally:** FastAPI backend, SQLite storage, scheme catalogue, transparent rule-based indicative matching, guided form Q&A, in-browser speech recognition/speech synthesis where supported, grievance records, tracking IDs, demo status updates, officer dashboard and basic category/location grouping.

**Simulated / not integrated:** Government application submission, CPGRAMS/state portal filing, live complaint status, official department routing, verified eligibility, Aadhaar authentication, OTP, document upload, real automatic seven-day follow-up and live government datasets. Dashboard status changes are demo-only.

## Privacy and safety

- Do not enter Aadhaar numbers, OTPs, passwords, bank account numbers or upload identity documents.
- Form Saathi answers are held in the browser session and are not sent to the backend.
- Grievances are saved in a local SQLite database on the computer running the app. The complaint ID is a demo reference, not an official acknowledgement.
- Scheme results are only indicative. Scheme conditions and forms can change and may vary by state or scholarship. Always verify the current official instructions.
- Browser speech recognition support and accuracy vary by browser, language, device and network. For a production build, evaluate a reliable multilingual ASR/TTS service and get consent before processing voice data.

## Project structure

```text
HaqSe_MVP_Project/
├── main.py
├── requirements.txt
├── README.md
└── static/
    └── index.html
```

## Next steps after this round

1. Validate every form guide against current official instructions and show a source + last-verified date.
2. Add regional languages and test with low-literacy users and older adults.
3. Integrate a verified speech service and a privacy-preserving consent flow.
4. Add secure authentication, role-based officer access and audit logs.
5. Integrate authorized government APIs only after permissions and agreements.
6. Add a real scheduled follow-up workflow and stronger duplicate detection after confirming data governance.
