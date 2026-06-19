import io
import re
import logging
from typing import Dict, Any
from pypdf import PdfReader

logger = logging.getLogger("interviq.resume_parser")

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extracts text content from PDF file bytes using pypdf."""
    try:
        pdf_file = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise ValueError(f"Could not parse PDF content: {str(e)}")

def extract_text_from_txt(txt_bytes: bytes) -> str:
    """Decodes plain text bytes to string."""
    for encoding in ("utf-8", "latin-1", "utf-16"):
        try:
            return txt_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode text file bytes using standard encodings.")

def heuristic_parse(text: str) -> Dict[str, Any]:
    """Fallback heuristic parser if AI key is missing or fails."""
    # Basic regex extractors
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    email = email_match.group(0) if email_match else ""
    
    phone_match = re.search(r'\+?\d[\d -]{8,12}\d', text)
    phone = phone_match.group(0) if phone_match else ""
    
    # Try to guess name from first line
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    name = lines[0] if lines else "Candidate"
    if len(name) > 50 or "@" in name or ":" in name:
        name = "Candidate"
        
    # Guess seniority
    text_lower = text.lower()
    seniority = "Mid-Level"
    if any(keyword in text_lower for keyword in ["senior", "lead", "architect", "principal", "sr."]):
        seniority = "Senior"
    elif any(keyword in text_lower for keyword in ["junior", "entry", "intern", "associate", "jr."]):
        seniority = "Junior"
        
    # Standard technical skill list matching
    skill_keywords = [
        "python", "javascript", "typescript", "java", "c++", "c#", "go", "golang", "rust",
        "react", "vue", "angular", "node.js", "node", "express", "fastapi", "django", "flask",
        "spring", "docker", "kubernetes", "aws", "gcp", "azure", "mongodb", "postgres", "postgresql",
        "sql", "nosql", "redis", "html", "css", "machine learning", "deep learning", "ai", "git",
        "graphql", "rest api", "microservices"
    ]
    
    found_skills = []
    for skill in skill_keywords:
        # Match word boundaries for short acronyms/names
        pattern = rf'\b{re.escape(skill)}\b'
        if re.search(pattern, text_lower):
            # Format nicely
            formatted = skill.upper() if len(skill) <= 3 or skill in ["go", "aws", "gcp", "sql", "git"] else skill.title()
            if skill == "golang":
                formatted = "Go"
            elif skill == "node.js" or skill == "node":
                formatted = "Node.js"
            if formatted not in found_skills:
                found_skills.append(formatted)
                
    # Fallback default skills if none found
    if not found_skills:
        found_skills = ["Software Engineering", "Problem Solving", "Web Development"]
        
    return {
        "name": name,
        "email": email,
        "phone": phone,
        "seniority": seniority,
        "skills": found_skills[:8], # limit to 8
        "raw_text_length": len(text)
    }

def parse_resume(file_bytes: bytes, file_name: str) -> Dict[str, Any]:
    """Main resume parser. Returns structural info of the candidate."""
    if file_name.lower().endswith(".pdf"):
        text = extract_text_from_pdf(file_bytes)
    else:
        text = extract_text_from_txt(file_bytes)
        
    if not text.strip():
        raise ValueError("Resume file appears to have no readable text content.")
        
    # Generate structural data
    parsed_info = heuristic_parse(text)
    parsed_info["raw_text"] = text
    return parsed_info
