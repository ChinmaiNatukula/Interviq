import logging
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import os

import database
import resume_parser
import problem_bank
import ai_service
import sandbox
import mailer
from config import Config

# Configure Logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("interviq.main")

app = FastAPI(
    title="Interviq AI Mock Interview Simulator API",
    description="Backend API powering adaptive, multi-agent hiring simulations.",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class MCQSubmission(BaseModel):
    session_id: str
    answers: Dict[str, int]  # maps "1", "2" ... to option index

class CodeRunRequest(BaseModel):
    session_id: str
    problem_id: str
    code: str

class CodeSubmission(BaseModel):
    session_id: str
    submissions: Dict[str, str]  # maps problem_id to code content

class VerbalAnswerSubmission(BaseModel):
    session_id: str
    answer: str

class EmailDispatchRequest(BaseModel):
    email: str


# Static Files mounting
# We will create static directory structure next.
# Mount frontend after API routes to avoid overlap.

@app.post("/api/start-interview")
async def start_interview(
    resume: Optional[UploadFile] = File(None),
    resume_text: Optional[str] = Form(None),
    role: str = Form("Software Engineer"),
    seniority: str = Form("Mid-Level")
):
    """
    Initial stage. Parses candidate resume (PDF/Text) or accepts manual text,
    plans the interview curriculum, and sets up session.
    """
    try:
        candidate_name = "Candidate"
        skills = ["Python", "Software Engineering"]
        parsed_details = {}
        
        # 1. Parsing resume details
        if resume:
            logger.info(f"Parsing resume file: {resume.filename}")
            file_bytes = await resume.read()
            parsed_details = resume_parser.parse_resume(file_bytes, resume.filename)
        elif resume_text and resume_text.strip():
            logger.info("Parsing input resume text content")
            parsed_details = resume_parser.parse_resume(resume_text.encode("utf-8"), "resume.txt")
        else:
            logger.info("No resume provided. Initializing default profile.")
            parsed_details = {
                "name": "Candidate",
                "email": "",
                "phone": "",
                "seniority": seniority,
                "skills": skills,
                "raw_text": ""
            }
            
        candidate_name = parsed_details.get("name", "Candidate")
        if candidate_name == "Candidate" and resume:
            # Try to get candidate name from file name if possible
            candidate_name = os.path.splitext(resume.filename)[0].replace("_", " ").title()
            parsed_details["name"] = candidate_name
            
        # Standardize seniority/role choice
        parsed_details["seniority"] = seniority
        parsed_details["role"] = role
        
        # 2. Plan Interview (MCQs, Coding Sandbox challenges, Verbal questions)
        logger.info("Question Planner Agent designing interview curriculum...")
        curriculum = ai_service.plan_interview(parsed_details)
        
        # 3. Create interview state session
        session_data = {
            "candidate_info": {
                "name": candidate_name,
                "email": parsed_details.get("email", ""),
                "phone": parsed_details.get("phone", ""),
                "seniority": seniority,
                "role": role,
                "skills": parsed_details.get("skills", skills)
            },
            "stage": "mcq",
            "mcqs": curriculum["mcqs"],
            "coding_challenges": curriculum["coding_challenges"],
            "initial_verbal_question": curriculum["initial_verbal_question"],
            "coding": [],
            "verbal": [],
            "scorecard": None
        }
        
        session_id = database.create_session(session_data)
        logger.info(f"Created interview session ID: {session_id}")
        
        # Hide correct options from payload for frontend
        mcq_payload = []
        for q in curriculum["mcqs"]:
            mcq_payload.append({
                "id": q["id"],
                "question": q["question"],
                "options": q["options"]
            })
            
        return {
            "session_id": session_id,
            "candidate_info": session_data["candidate_info"],
            "mcqs": mcq_payload,
            "coding_challenges": curriculum["coding_challenges"],
            "initial_verbal_question": curriculum["initial_verbal_question"]
        }
        
    except Exception as e:
        logger.error(f"Error in start_interview: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to initiate interview session: {str(e)}")


@app.post("/api/mcq/submit")
def submit_mcq(data: MCQSubmission):
    """
    Grades MCQ responses, logs outcomes, updates session stage to coding sandbox.
    """
    session = database.get_session(data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    mcqs = session.get("mcqs", [])
    correct_count = 0
    
    # Grade MCQs
    updated_mcqs = []
    for q in mcqs:
        q_id_str = str(q["id"])
        selected_index = data.answers.get(q_id_str, -1)
        q["selected_answer_index"] = selected_index
        if selected_index == q["correct_index"]:
            correct_count += 1
        updated_mcqs.append(q)
        
    mcq_score = int((correct_count / len(mcqs)) * 100) if mcqs else 0
    logger.info(f"Session {data.session_id} graded MCQs: {correct_count}/{len(mcqs)} Correct ({mcq_score}%)")
    
    # Save updates
    database.update_session(data.session_id, {
        "$set": {
            "mcqs": updated_mcqs,
            "stage": "coding",
            "mcq_final_score": mcq_score
        }
    })
    
    return {
        "success": True,
        "score": mcq_score,
        "correct_count": correct_count,
        "total_count": len(mcqs)
    }


@app.post("/api/code/run")
def run_code(data: CodeRunRequest):
    """
    Runs user code against predefined test cases.
    """
    session = database.get_session(data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    challenges = session.get("coding_challenges", [])
    problem = next((c for c in challenges if c["id"] == data.problem_id), None)
    if not problem:
        # Check standard bank if not in planned list
        problem = next((p for cat in problem_bank.PROBLEMS.values() for p in cat if p["id"] == data.problem_id), None)
        
    if not problem:
        raise HTTPException(status_code=404, detail="Coding problem challenge not found.")
        
    logger.info(f"Running code sandbox execute for problem {data.problem_id}")
    run_result = sandbox.execute_user_code(problem, data.code)
    return run_result


@app.post("/api/code/submit")
def submit_code(data: CodeSubmission):
    """
    Submits and registers coding stage codes, executes overall tests, and sets verbal stage active.
    """
    session = database.get_session(data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    challenges = session.get("coding_challenges", [])
    results_list = []
    
    for problem in challenges:
        p_id = problem["id"]
        user_code = data.submissions.get(p_id, "")
        
        # Run tests to check status
        logger.info(f"Evaluating final submission for problem {p_id}")
        evaluation = sandbox.execute_user_code(problem, user_code)
        
        results_list.append({
            "id": p_id,
            "title": problem["title"],
            "user_code": user_code,
            "passed": evaluation.get("passed", False),
            "test_results": evaluation.get("test_results", []),
            "error": evaluation.get("error", None)
        })
        
    # Save coding submission
    database.update_session(data.session_id, {
        "$set": {
            "coding": results_list,
            "stage": "verbal"
        }
    })
    
    return {
        "success": True,
        "results": [
            {"id": r["id"], "passed": r["passed"], "error": r["error"]} for r in results_list
        ]
    }


@app.post("/api/verbal/submit-answer")
def submit_verbal_answer(data: VerbalAnswerSubmission):
    """
    Adaptive Evaluator & Planning Agent.
    Submits transcript of verbal answer.
    Calculates score (0-10), generates bridge transition and selects next question (Easy/Medium/Hard).
    Pivots on Q5 to behavioral.
    """
    session = database.get_session(data.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    verbal_history = session.get("verbal", [])
    current_q_index = len(verbal_history)  # Count of answered questions (0 to 5)
    
    if current_q_index >= 6:
        raise HTTPException(status_code=400, detail="Verbal question phase already completed.")
        
    logger.info(f"Evaluating verbal response for question #{current_q_index + 1}...")
    evaluation, next_question = ai_service.evaluate_and_adapt_verbal(session, data.answer)
    
    # Save the feedback/evaluation for the answered question
    database.update_session(data.session_id, {
        "$push": {
            "verbal": evaluation
        }
    })
    
    finished = (current_q_index + 1) >= 6
    
    return {
        "finished": finished,
        "question_index": current_q_index + 1,
        "score": evaluation["score"],
        "feedback": evaluation["feedback"],
        "transition_tone": evaluation["transition_tone"],
        "next_question": "" if finished else next_question
    }


@app.post("/api/interview/finish")
def finish_interview(data: Dict[str, str]):
    """
    Ends interview, calls Synthesis & Evaluation Agent to aggregate results and create scorecard.
    """
    session_id = data.get("session_id")
    if not session_id:
         raise HTTPException(status_code=400, detail="session_id is required.")
         
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    logger.info(f"Synthesis Agent aggregating overall report scorecard for session {session_id}...")
    scorecard = ai_service.synthesize_final_report(session)
    
    database.update_session(session_id, {
        "$set": {
            "scorecard": scorecard,
            "stage": "scorecard"
        }
    })
    
    return {"success": True, "scorecard": scorecard}


@app.get("/api/report/{session_id}")
def get_report(session_id: str, public: bool = False):
    """
    Retrieves the final scorecard.
    """
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    scorecard = session.get("scorecard")
    if not scorecard:
         raise HTTPException(status_code=400, detail="Interview is not finalized yet.")
         
    return {
        "candidate_info": session["candidate_info"],
        "scorecard": scorecard,
        "public": public
    }


@app.post("/api/report/{session_id}/email")
def email_report(session_id: str, data: EmailDispatchRequest, background_tasks: BackgroundTasks):
    """
    Dispatches summary email of the scorecard.
    """
    session = database.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
        
    scorecard = session.get("scorecard")
    if not scorecard:
         raise HTTPException(status_code=400, detail="Scorecard has not been generated yet.")
         
    candidate_name = session["candidate_info"].get("name", "Candidate")
    
    # Run in background to return API immediately
    background_tasks.add_task(
        mailer.send_scorecard_email,
        data.email,
        candidate_name,
        scorecard
    )
    
    return {"success": True, "message": f"Scorecard email queued to send to {data.email}."}


# Serve static pages
@app.get("/", response_class=HTMLResponse)
def read_root():
    return FileResponse("static/index.html")

@app.get("/interview", response_class=HTMLResponse)
def read_interview():
    return FileResponse("static/interview.html")

@app.get("/scorecard", response_class=HTMLResponse)
def read_scorecard():
    return FileResponse("static/scorecard.html")


# Mount static resources (images, JS, CSS)
# Check if static directory exists first
if not os.path.exists("static"):
    os.makedirs("static")

app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=Config.HOST, port=Config.PORT, reload=True)
