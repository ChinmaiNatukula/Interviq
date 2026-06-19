import json
import logging
import random
from typing import Dict, Any, List, Tuple
from groq import Groq
from config import Config
import problem_bank

logger = logging.getLogger("interviq.ai_service")

# Initialize client only if key exists
_client = None
if Config.GROQ_API_KEY:
    try:
        _client = Groq(api_key=Config.GROQ_API_KEY)
    except Exception as e:
        logger.error(f"Failed to initialize Groq client: {e}")

def call_llm_with_fallback(system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
    """
    Resiliency & Fallback Agent:
    Attempts to call llama-3.3-70b-versatile. If rate limits (429), timeouts, or connections fail,
    it automatically falls back to llama-3.1-8b-instant.
    If no key is configured, raises a ValueError (handled by the caller to trigger mock responses).
    """
    if not _client:
        raise ValueError("Groq client not initialized (missing API key)")
        
    models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    
    for i, model in enumerate(models):
        try:
            logger.info(f"AI Service calling model: {model}")
            
            kwargs = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.3,
                "timeout": 15.0
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
                
            completion = _client.chat.completions.create(**kwargs)
            return completion.choices[0].message.content
            
        except Exception as e:
            logger.warning(f"Error calling {model}: {e}")
            if i < len(models) - 1:
                logger.info("Resiliency Agent active: Failing over to next model...")
            else:
                logger.error("All models failed.")
                raise e

# MOCK DATA GENERATORS (FOR OFFLINE / NO-KEY TESTING)
def generate_mock_mcqs(skills: List[str], seniority: str) -> List[Dict[str, Any]]:
    mcqs = []
    topics = skills if skills else ["Programming", "Software Engineering"]
    for i in range(8):
        topic = topics[i % len(topics)]
        mcqs.append({
            "id": i + 1,
            "question": f"Which of the following describes the best practice for '{topic}' in a {seniority} role?",
            "options": [
                f"Using default configurations and ignoring scalability factors.",
                f"Implementing modern design patterns and modular code structures tailored for {topic}.",
                f"Writing nested code blocks without proper styling or documentation.",
                f"Relying solely on external automated tools without custom configurations."
            ],
            "correct_index": 1,
            "explanation": f"Proper modular design and following style guides are core principles of professional {topic} deployment."
        })
    return mcqs

def generate_mock_scorecard(name: str, mcq_score: int, coding_score: int, verbal_score: float) -> Dict[str, Any]:
    score_percentage = round((mcq_score + coding_score + (verbal_score * 10)) / 3, 1)
    
    ratings = ["Associate", "Qualified Developer", "Distinguished Developer"]
    if score_percentage < 50:
        overall = "Not Match"
    elif score_percentage < 80:
        overall = f"Conditional Match ({ratings[1]})"
    else:
        overall = f"Strong Match ({ratings[2]})"
        
    return {
        "overall_rating": overall,
        "mcq_score": mcq_score,
        "coding_score": coding_score,
        "verbal_score": round(verbal_score, 1),
        "strengths": [
            "Demonstrates solid logical structure in development workflows.",
            "Adaptive understanding of modern tech stacks.",
            "Quick responsive behavior during verbal interviews."
        ],
        "improvements": [
            "Could enhance performance complexity optimization.",
            "Should focus more on advanced security compliance features."
        ],
        "recommendations": "Practice advanced algorithms and study design patterns like LRU cache, CQRS and scaling patterns.",
        "roadmap": [
            "Week 1: Focus on Python algorithms, data structural layouts.",
            "Week 2: Learn caching configurations (Redis, Memcached).",
            "Week 3: Deep dive into microservice synchronization."
        ]
    }


# MAIN AGENT INTERFACES

# 1. Question Planner Agent
def plan_interview(candidate_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Planner Agent: Generates 8 role-specific MCQs, automatically picks 2 tailored coding challenges,
    and devises the initial technical verbal question.
    """
    name = candidate_info.get("name", "Candidate")
    skills = candidate_info.get("skills", ["Python"])
    seniority = candidate_info.get("seniority", "Mid-Level")
    role = candidate_info.get("role", "Software Engineer")
    
    # Select 2 coding challenges from Problem Bank
    available_problems = problem_bank.get_problems_for_seniority(seniority)
    selected_problems = available_problems[:2] if len(available_problems) >= 2 else available_problems
    
    system_prompt = (
        "You are the Question Planner Agent. Your job is to plan an interview curriculum based on the candidate's skills and seniority.\n"
        "You must output a JSON object containing:\n"
        "1. 'mcqs': An array of EXACTLY 8 multiple-choice questions matching their profile.\n"
        "   Each MCQ must contain: 'id' (1-8), 'question', 'options' (array of 4 strings), 'correct_index' (0-3), and 'explanation'.\n"
        "2. 'initial_verbal_question': A solid technical starter question matching the candidate's skill set to initiate the verbal interview phase.\n"
        "Do not include any formatting other than clean, parsed JSON."
    )
    
    user_prompt = f"Candidate Details:\nName: {name}\nSeniority: {seniority}\nRole: {role}\nSkills: {', '.join(skills)}"
    
    try:
        response_text = call_llm_with_fallback(system_prompt, user_prompt, json_mode=True)
        data = json.loads(response_text)
        
        # Validate keys
        if "mcqs" not in data or len(data["mcqs"]) < 8:
            raise ValueError("Invalid MCQ count in LLM response")
            
        return {
            "mcqs": data["mcqs"],
            "coding_challenges": selected_problems,
            "initial_verbal_question": data.get("initial_verbal_question", f"Can you tell me about your experience working with {skills[0]}?")
        }
    except Exception as e:
        logger.warning(f"Planner Agent failed: {e}. Generating high-fidelity mock curriculum...")
        # Offline/Fallback mock generation
        mock_mcqs = generate_mock_mcqs(skills, seniority)
        return {
            "mcqs": mock_mcqs,
            "coding_challenges": selected_problems,
            "initial_verbal_question": f"Can you discuss a challenging technical project you worked on using {skills[0] if skills else 'Python'} and how you resolved its complexities?"
        }

# 2. Stateful Adaptive Evaluator & Planning Agent
def evaluate_and_adapt_verbal(
    session_state: Dict[str, Any], 
    last_response: str
) -> Tuple[Dict[str, Any], str]:
    """
    Guides the 6 verbal questions.
    Contains:
    - Grading Sub-Agent: scores the verbal response (0-10)
    - Planning Sub-Agent: shifts difficulty (Easy -> Medium -> Hard) and topics. Pivots to behavioral on Q5.
    - Tone Sub-Agent: generates spoken transition voice bridging responses.
    """
    verbal_history = session_state.get("verbal", [])
    current_q_index = len(verbal_history) # Index of question just answered (0 to 5)
    candidate_info = session_state.get("candidate_info", {})
    skills = candidate_info.get("skills", ["Python"])
    seniority = candidate_info.get("seniority", "Mid-Level")
    
    # Get current question text that candidate responded to
    current_question_text = ""
    current_difficulty = "Medium"
    if current_q_index == 0:
        current_question_text = session_state.get("initial_verbal_question", "")
    else:
        current_question_text = verbal_history[-1].get("question", "")
        current_difficulty = verbal_history[-1].get("difficulty_level", "Medium")
        
    system_prompt = (
        "You are the Stateful Adaptive Evaluator & Planning Agent.\n"
        "Analyze the candidate's speech-to-text response to the interview question.\n"
        "You represent three specialized sub-agents working together:\n"
        "1. **Grading Sub-Agent**: Score the response (0 to 10) on relevance, clarity, depth, and technical accuracy. Return the score as an integer.\n"
        "2. **Planning Sub-Agent**: Update the difficulty level ('Easy', 'Medium', 'Hard') based on the score:\n"
        "   - If score >= 8: Maintain or increase difficulty (Easy -> Medium -> Hard).\n"
        "   - If score < 5: Scale down difficulty (Hard -> Medium -> Easy) to check basic fundamentals.\n"
        "   - For the upcoming question index (this will be question number {next_q_num} of 6):\n"
        "     If next question is 6 (final question), you MUST pivot the topic to behavioral, scenario-based, or leadership questions.\n"
        "     Otherwise, pick a technical topic based on candidate skills: {skills}.\n"
        "3. **Tone Sub-Agent**: Generate a warm, spoken conversational transition (1-2 sentences) bridging the candidate's last answer to the new question in an interviewer's voice.\n"
        "\n"
        "You must return a JSON response matching this schema:\n"
        "{\n"
        "  \"score\": 8,\n"
        "  \"feedback\": \"Candidate explained the concept clearly, showing depth in database indexing.\",\n"
        "  \"next_difficulty\": \"Hard\",\n"
        "  \"transition_tone\": \"Excellent point on utilizing index metrics. Let's build on that with our next topic.\",\n"
        "  \"next_question\": \"How would you handle index fragmentation in a large scale production database?\"\n"
        "}"
    )
    
    next_q_num = current_q_index + 2  # 1-indexed next question (2 to 6)
    
    formatted_system = system_prompt.format(
        next_q_num=next_q_num,
        skills=", ".join(skills),
        seniority=seniority
    )
    
    user_prompt = (
        f"Question Asked: \"{current_question_text}\"\n"
        f"Candidate's Speech-to-Text Response: \"{last_response}\"\n"
        f"Current Difficulty Level: {current_difficulty}\n"
    )
    
    try:
        response_text = call_llm_with_fallback(formatted_system, user_prompt, json_mode=True)
        eval_data = json.loads(response_text)
        
        score = int(eval_data.get("score", 7))
        feedback = eval_data.get("feedback", "Completed response.")
        next_difficulty = eval_data.get("next_difficulty", current_difficulty)
        transition_tone = eval_data.get("transition_tone", "Thank you for that response. Let's move forward.")
        next_question = eval_data.get("next_question", "")
        
        if not next_question:
            raise ValueError("No next question generated")
            
        evaluation = {
            "question": current_question_text,
            "user_answer": last_response,
            "score": score,
            "feedback": feedback,
            "difficulty_level": current_difficulty,
            "transition_tone": transition_tone
        }
        
        return evaluation, next_question
        
    except Exception as e:
        logger.warning(f"Adaptive agent failed: {e}. Falling back to default heuristics...")
        # Default fallback grading heuristics
        words_count = len(last_response.split())
        score = 8 if words_count > 30 else (5 if words_count > 10 else 3)
        feedback = "Response received and evaluated automatically."
        
        # Difficulty adaptation
        if score >= 8:
            next_difficulty = "Hard" if current_difficulty == "Medium" else ("Medium" if current_difficulty == "Easy" else "Hard")
        elif score < 5:
            next_difficulty = "Easy" if current_difficulty == "Medium" else ("Medium" if current_difficulty == "Hard" else "Easy")
        else:
            next_difficulty = current_difficulty
            
        # Select next question based on index
        if next_q_num == 6:
            # Behavioral question shift
            next_question = "Tell me about a time you had to deal with a conflict in your team regarding a technical decision. How did you resolve it?"
            transition_tone = "That is a fair assessment. To finish the interview, let's pivot to a behavioral question."
        else:
            tech_topic = skills[min(next_q_num - 1, len(skills) - 1)] if skills else "software engineering"
            next_question = f"Could you explain how memory management and garbage collection works under the hood for {tech_topic} applications?"
            transition_tone = f"Interesting details. Let's explore how you handle {tech_topic} configurations next."
            
        evaluation = {
            "question": current_question_text,
            "user_answer": last_response,
            "score": score,
            "feedback": feedback,
            "difficulty_level": current_difficulty,
            "transition_tone": transition_tone
        }
        
        return evaluation, next_question

# 3. Synthesis & Evaluation Agent
def synthesize_final_report(session_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Lead panelist agent that aggregates MCQ scores, coding tests, and verbal transcripts.
    Generates a full qualitative evaluation.
    """
    candidate_info = session_state.get("candidate_info", {})
    name = candidate_info.get("name", "Candidate")
    role = candidate_info.get("role", "Software Engineer")
    seniority = candidate_info.get("seniority", "Mid-Level")
    
    # Aggregate MCQ score
    mcqs = session_state.get("mcqs", [])
    correct_mcqs = sum(1 for q in mcqs if q.get("selected_answer_index") == q.get("correct_index"))
    mcq_score = int((correct_mcqs / len(mcqs)) * 100) if mcqs else 0
    
    # Aggregate coding score
    coding_list = session_state.get("coding", [])
    passed_challenges = sum(1 for c in coding_list if c.get("passed", False))
    coding_score = int((passed_challenges / len(coding_list)) * 100) if coding_list else 0
    
    # Aggregate verbal score (average of the scores)
    verbal_list = session_state.get("verbal", [])
    verbal_scores = [v.get("score", 0) for v in verbal_list if "score" in v]
    avg_verbal_score = sum(verbal_scores) / len(verbal_scores) if verbal_scores else 0.0
    
    system_prompt = (
        "You are the Synthesis & Evaluation Agent. You act as the lead panelist.\n"
        "Generate a comprehensive, high-fidelity mock interview report by analyzing results from three stages:\n"
        "1. Multiple Choice Questions (MCQ)\n"
        "2. Code Sandbox Execution Tests\n"
        "3. Stateful Verbal Question transcripts\n\n"
        "Provide a professional matching assessment. You must return a JSON object with this schema:\n"
        "{\n"
        "  \"overall_rating\": \"Strong Match / Conditional Match / Not Match (Title)\",\n"
        "  \"mcq_score\": 90,\n"
        "  \"coding_score\": 100,\n"
        "  \"verbal_score\": 8.5,\n"
        "  \"strengths\": [\"Strength point 1\", \"Strength point 2\"],\n"
        "  \"improvements\": [\"Improvement point 1\", \"Improvement point 2\"],\n"
        "  \"recommendations\": \"Actionable career recommendations...\",\n"
        "  \"roadmap\": [\"Phase 1 details\", \"Phase 2 details\"]\n"
        "}\n"
        "Ensure all markdown elements in JSON values are properly escaped."
    )
    
    # Prepare detailed transcripts for LLM review
    verbal_transcript = ""
    for idx, v in enumerate(verbal_list):
        verbal_transcript += f"Q{idx+1}: {v.get('question')}\nAnswer: {v.get('user_answer')}\nScore: {v.get('score')}/10. Feedback: {v.get('feedback')}\n\n"
        
    user_prompt = (
        f"Candidate: {name}\nRole: {role}\nSeniority: {seniority}\n"
        f"MCQ Stats: {correct_mcqs} correct out of {len(mcqs)} questions.\n"
        f"Coding Sandbox Stats: {passed_challenges} coding challenges completed successfully out of {len(coding_list)}.\n"
        f"Verbal Phase Transcript:\n{verbal_transcript}"
    )
    
    try:
        response_text = call_llm_with_fallback(system_prompt, user_prompt, json_mode=True)
        report = json.loads(response_text)
        # Ensure scores are integers / floats representing math
        report["mcq_score"] = mcq_score
        report["coding_score"] = coding_score
        report["verbal_score"] = round(avg_verbal_score, 1)
        return report
    except Exception as e:
        logger.warning(f"Synthesis Agent failed: {e}. Generating mock feedback scorecard...")
        return generate_mock_scorecard(name, mcq_score, coding_score, avg_verbal_score)
