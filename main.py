import os, json, sqlite3, uuid, re
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "haqse.db")
app = FastAPI(title="HaqSe — Voice-first Citizen Services", version="0.2.0")

SCHEMES = [
    {"id":"pm-kisan","name":"PM-KISAN","category":"Farmer support","summary":"Income support for eligible landholding farmer families, subject to scheme rules and exclusions.","who":"Eligible landholding farmer families; exclusions and land-record conditions apply.","indicative_rules":{"occupation":["farmer","agriculture","किसान"],"landholding":True},"documents":["Landholding / land record details","Identity document accepted by the official process","Bank account details (enter only on the official portal)"],"steps":["Confirm that your land records are updated with the relevant state authority.","Check current eligibility and exclusions on the official PM-KISAN portal.","Use the official portal or visit the local agriculture office for help.","Review every field before submitting; keep the acknowledgement number."],"url":"https://pmkisan.gov.in/","disclaimer":"This prototype only indicates a possible match. The official portal and competent authorities determine eligibility."},
    {"id":"pmjay","name":"Ayushman Bharat PM-JAY","category":"Healthcare","summary":"Cashless hospitalisation cover for eligible families at empanelled hospitals, subject to current programme rules.","who":"Families included under applicable beneficiary identification criteria and current expansions.","indicative_rules":{"check_database":True},"documents":["Identity document accepted by the official process","Family / ration details if requested"],"steps":["Check beneficiary status through official PM-JAY channels.","If listed, visit an empanelled hospital or Ayushman help desk.","Ask the help desk to explain the verification and e-card process."],"url":"https://beneficiary.nha.gov.in/","disclaimer":"Eligibility is based on official beneficiary records and current rules; this demo cannot confirm it."},
    {"id":"nsap","name":"National Social Assistance Programme (NSAP)","category":"Pension / social assistance","summary":"Social assistance pensions for eligible older persons, widows and persons with disabilities under applicable components.","who":"Applicants meeting the relevant component's age/status and poverty-related criteria; state rules may add conditions.","indicative_rules":{"age_min":60},"documents":["Age proof","Identity and address proof","Bank / post office account details (provide only through the official process)","Income / BPL or other state-required evidence"],"steps":["Ask your Gram Panchayat, municipality or state social welfare office which pension component applies.","Confirm state-specific eligibility and the current application form.","Fill applicant and household details as shown on your supporting documents.","Submit through the notified local office or official state process and keep the receipt."],"url":"https://nsap.nic.in/","disclaimer":"Components and state processes differ. Confirm current criteria with the relevant authority."},
    {"id":"nsp","name":"National Scholarship Portal (NSP)","category":"Education","summary":"A central platform for scholarships from multiple ministries and departments. Each scholarship has separate criteria.","who":"Students who meet the selected scholarship's course, institution, income, category and academic criteria.","indicative_rules":{"student":True},"documents":["Student and institution details","Previous examination marks","Income certificate if required","Bank details (enter only on the official portal)","Other scholarship-specific documents"],"steps":["Create or access the required student account on the official portal.","Choose the scholarship that matches your course, institution and circumstances.","Read that scholarship's eligibility rules and application dates.","Enter details exactly as shown on your documents; upload only requested documents.","Preview the application, submit it, and save the application ID."],"url":"https://scholarships.gov.in/","disclaimer":"There is no single eligibility rule for all NSP scholarships. The selected scholarship's official guidelines control."}
]

FORM_GUIDES = {
 "pm-kisan": {"title":"PM-KISAN application preparation guide","intro":"This guide helps you understand the information commonly needed. It does not submit an application.","fields":[
  {"key":"applicant_name","label":"Applicant name","question":"What is the applicant's full name, as written on their documents?","hint":"Use the same spelling as the supporting identity and land records.","type":"text"},
  {"key":"state","label":"State","question":"Which state do you live in?","hint":"Choose the state where the land record is maintained.","type":"text"},
  {"key":"district","label":"District","question":"Which district is your land in?","hint":"Use the district shown in the land record.","type":"text"},
  {"key":"land_record","label":"Land record available?","question":"Do you have the relevant land record details?","hint":"If not, ask the local revenue / agriculture office how to obtain or correct them.","type":"choice","options":["Yes","No","Not sure"]},
  {"key":"bank_ready","label":"Bank details ready?","question":"Do you have your bank details available for the official process? Do not tell them to this demo.","hint":"Never speak or enter account numbers here. Add them only on the verified official portal if required.","type":"choice","options":["Yes","No","Need help"]}
 ]},
 "nsp": {"title":"Scholarship application preparation guide","intro":"Scholarships on NSP have different rules. This guide helps organise information before visiting the official portal.","fields":[
  {"key":"student_name","label":"Student name","question":"What is the student's full name as written on school or college records?","hint":"Keep spelling consistent with your institution records.","type":"text"},
  {"key":"course","label":"Course and year","question":"Which course and year are you studying in?","hint":"For example, B.Tech first year or Class 12.","type":"text"},
  {"key":"institution","label":"Institution","question":"What is the name of your school or college?","hint":"Check the institution is registered on the relevant portal, if required.","type":"text"},
  {"key":"income_certificate","label":"Income certificate","question":"Do you have an income certificate, if your chosen scholarship requires one?","hint":"Requirements vary by scholarship.","type":"choice","options":["Yes","No","Not required / not sure"]},
  {"key":"marksheet","label":"Previous marksheet","question":"Do you have your previous examination marksheet?","hint":"Keep the original information nearby while filling the official form.","type":"choice","options":["Yes","No"]}
 ]},
 "nsap": {"title":"Social pension application preparation guide","intro":"Pension eligibility and forms vary by state and component. Confirm the applicable process with your local authority.","fields":[
  {"key":"applicant_name","label":"Applicant name","question":"What is the applicant's full name?","hint":"Use the spelling on supporting documents.","type":"text"},
  {"key":"age","label":"Age","question":"How old is the applicant?","hint":"The relevant pension component may have an age requirement.","type":"text"},
  {"key":"state_district","label":"State and district","question":"Which state and district does the applicant live in?","hint":"Local rules and application routes can differ.","type":"text"},
  {"key":"component","label":"Pension category","question":"Which category best describes the application?","hint":"The local office can confirm the correct component.","type":"choice","options":["Old age","Widow","Disability","Not sure"]},
  {"key":"proofs","label":"Supporting documents","question":"Do you have age, identity, address and income-related documents that may be required?","hint":"Ask the local office for the exact state-specific list.","type":"choice","options":["Yes","Some","No"]}
 ]},
 "pmjay": {"title":"PM-JAY beneficiary check guide","intro":"PM-JAY access depends on official beneficiary records. This is a preparation guide, not an eligibility check.","fields":[
  {"key":"state","label":"State","question":"Which state do you live in?","hint":"Use the official beneficiary portal for the current process.","type":"text"},
  {"key":"district","label":"District","question":"Which district do you live in?","hint":"This helps you identify nearby help desks.","type":"text"},
  {"key":"family_details","label":"Family details ready?","question":"Do you have the family or ration details that may be requested?","hint":"Do not enter identity numbers or share OTPs in this demo.","type":"choice","options":["Yes","No","Not sure"]}
 ]}
}

DEPARTMENTS = {"water":"Water Supply / Jal Board","roads":"Roads / PWD / Municipal Engineering","sanitation":"Sanitation / Municipal Corporation","ration":"Food & Civil Supplies","electricity":"Electricity Distribution Department","other":"Relevant Municipal / District Department"}


def db():
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row; return con

def init_db():
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS enquiries (id TEXT PRIMARY KEY, created_at TEXT, language TEXT, profile_json TEXT, matched_json TEXT, consent INTEGER DEFAULT 0)")
        con.execute("""CREATE TABLE IF NOT EXISTS grievances (
            id TEXT PRIMARY KEY, created_at TEXT, language TEXT, category TEXT, description TEXT,
            location TEXT, duration TEXT, affected TEXT, urgency TEXT, department TEXT,
            status TEXT DEFAULT 'Submitted', citizen_note TEXT DEFAULT ''
        )""")
init_db()

class MatchRequest(BaseModel): profile: dict; language: str="en"; save_demo_enquiry: bool=False
class EnquiryRequest(BaseModel): language: str="en"; profile: dict; matched: list; consent: bool=False
class GrievanceRequest(BaseModel):
    language: str="hi"; category: str; description: str=Field(min_length=8); location: str=Field(min_length=2)
    duration: str="Not specified"; affected: str="Not specified"; urgency: str="Medium"

@app.get("/api/health")
def health(): return {"ok":True,"product":"HaqSe","version":"0.2.0","modules":["scheme-discovery","form-saathi","grievance-filing","complaint-tracking","officer-dashboard"]}
@app.get("/api/schemes")
def schemes(): return SCHEMES
@app.get("/api/form-guides")
def form_guides(): return [{"id":k,"title":v["title"],"intro":v["intro"],"field_count":len(v["fields"])} for k,v in FORM_GUIDES.items()]
@app.get("/api/form-guides/{form_id}")
def form_guide(form_id:str):
    if form_id not in FORM_GUIDES: raise HTTPException(404,"Form guide not found")
    return {"id":form_id,**FORM_GUIDES[form_id]}
@app.post("/api/match")
def match(req:MatchRequest):
    p=req.profile or {}; age=p.get("age"); occupation=str(p.get("occupation","")).lower()
    student=bool(p.get("student")) or "student" in occupation or "विद्यार्थी" in occupation
    farmer=any(w in occupation for w in ["farmer","agriculture","किसान"]); land=bool(p.get("landholding")); results=[]
    for s in SCHEMES:
        score=0; reasons=[]
        if s["id"]=="pm-kisan":
            if farmer: score+=55; reasons.append("You described yourself as a farmer.")
            if land: score+=35; reasons.append("You indicated that your family has landholding.")
        elif s["id"]=="pmjay": score=25; reasons.append("This programme uses official beneficiary records; your profile alone cannot establish eligibility.")
        elif s["id"]=="nsap":
            if isinstance(age,int) and age>=60: score+=65; reasons.append("Your age may meet an older-person component threshold.")
            if p.get("low_income"): score+=25; reasons.append("You indicated low household income; confirm state/component rules.")
        elif s["id"]=="nsp":
            if student: score+=60; reasons.append("You indicated that you are a student.")
            if p.get("low_income"): score+=15; reasons.append("Some scholarships consider family income.")
        if score: results.append({"id":s["id"],"name":s["name"],"category":s["category"],"score":min(score,95),"match_level":"Potential match" if score>=50 else "Worth checking","summary":s["summary"],"who":s["who"],"reasons":reasons,"documents":s["documents"],"steps":s["steps"],"url":s["url"],"disclaimer":s["disclaimer"]})
    results.sort(key=lambda x:x["score"],reverse=True)
    return {"results":results,"notice":"Indicative matches only—not an eligibility decision. Official rules and beneficiary records take precedence."}
@app.post("/api/enquiries")
def save_enquiry(req:EnquiryRequest):
    if not req.consent: return {"saved":False,"message":"No enquiry saved because consent was not provided."}
    eid="HQ-"+uuid.uuid4().hex[:7].upper()
    with db() as con: con.execute("INSERT INTO enquiries VALUES (?, ?, ?, ?, ?, ?)",(eid,datetime.now(timezone.utc).isoformat(),req.language,json.dumps(req.profile,ensure_ascii=False),json.dumps(req.matched,ensure_ascii=False),1))
    return {"saved":True,"id":eid,"message":"Demo enquiry saved."}
@app.get("/api/enquiries")
def enquiries():
    with db() as con: rows=con.execute("SELECT id,created_at,language,profile_json,matched_json FROM enquiries ORDER BY created_at DESC LIMIT 100").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/grievances")
def create_grievance(req:GrievanceRequest):
    if req.category not in DEPARTMENTS: raise HTTPException(400,"Unsupported complaint category")
    gid="GRV-2026-"+uuid.uuid4().hex[:4].upper()
    department=DEPARTMENTS[req.category]
    with db() as con:
        con.execute("INSERT INTO grievances (id,created_at,language,category,description,location,duration,affected,urgency,department,status) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(gid,datetime.now(timezone.utc).isoformat(),req.language,req.category,req.description,req.location,req.duration,req.affected,req.urgency,department,"Submitted"))
    return {"id":gid,"category":req.category,"department":department,"location":req.location,"urgency":req.urgency,"status":"Submitted","message":"Demo complaint recorded locally. It has not been sent to a government department."}
@app.get("/api/grievances/{grievance_id}")
def track_grievance(grievance_id:str):
    with db() as con: row=con.execute("SELECT * FROM grievances WHERE id=?",(grievance_id.upper(),)).fetchone()
    if not row: raise HTTPException(404,"No demo complaint found with that tracking ID")
    return dict(row)
@app.get("/api/dashboard")
def dashboard():
    with db() as con:
        rows=con.execute("SELECT * FROM grievances ORDER BY created_at DESC LIMIT 200").fetchall()
        counts=con.execute("SELECT category,location,COUNT(*) AS total FROM grievances GROUP BY category,LOWER(location) ORDER BY total DESC").fetchall()
    items=[dict(r) for r in rows]
    clusters=[{"category":r["category"],"location":r["location"],"count":r["total"]} for r in counts]
    urgent=sum(1 for r in items if r["urgency"]=="High")
    pending=sum(1 for r in items if r["status"] not in ("Resolved","Closed"))
    return {"total":len(items),"pending":pending,"urgent":urgent,"clusters":clusters,"grievances":items}
@app.post("/api/demo/status/{grievance_id}")
def update_demo_status(grievance_id:str, status:str="Under review"):
    allowed={"Submitted","Under review","Action planned","Resolved"}
    if status not in allowed: raise HTTPException(400,"Invalid demo status")
    with db() as con:
        cur=con.execute("UPDATE grievances SET status=? WHERE id=?",(status,grievance_id.upper()))
        if cur.rowcount==0: raise HTTPException(404,"Complaint not found")
    return {"id":grievance_id.upper(),"status":status}

@app.get("/")
def home(): return FileResponse(os.path.join(APP_DIR,"static","index.html"))
app.mount("/static",StaticFiles(directory=os.path.join(APP_DIR,"static")),name="static")
