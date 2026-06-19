import smtplib
import logging
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Any
import httpx
from config import Config

logger = logging.getLogger("interviq.mailer")

def build_scorecard_html(candidate_name: str, scorecard: Dict[str, Any]) -> str:
    """Builds a beautiful HTML email scorecard."""
    overall_rating = scorecard.get("overall_rating", "N/A")
    mcq_score = scorecard.get("mcq_score", "N/A")
    coding_score = scorecard.get("coding_score", "N/A")
    verbal_score = scorecard.get("verbal_score", "N/A")
    strengths = scorecard.get("strengths", [])
    improvements = scorecard.get("improvements", [])
    recommendations = scorecard.get("recommendations", "")
    
    strengths_html = "".join([f"<li>{s}</li>" for s in strengths]) if strengths else "<li>No specific strengths recorded.</li>"
    improvements_html = "".join([f"<li>{i}</li>" for i in improvements]) if improvements else "<li>No specific areas of improvement recorded.</li>"
    
    return f"""
    <html>
    <head>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #333; line-height: 1.6; background-color: #f7f9fc; padding: 20px; }}
            .container {{ max-width: 600px; margin: 0 auto; background: #ffffff; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); overflow: hidden; border: 1px solid #e1e8ed; }}
            .header {{ background: linear-gradient(135deg, #1f1c2c, #928dab); color: #ffffff; padding: 30px 20px; text-align: center; }}
            .header h1 {{ margin: 0; font-size: 28px; letter-spacing: 1px; }}
            .content {{ padding: 30px 20px; }}
            .score-circle {{ display: inline-block; width: 80px; height: 80px; line-height: 80px; border-radius: 50%; background: #4a90e2; color: #fff; font-size: 24px; font-weight: bold; margin: 20px 0; text-align: center; }}
            .rating-label {{ font-size: 18px; font-weight: 600; color: #4a90e2; margin-top: -10px; }}
            .section {{ margin-bottom: 25px; }}
            .section-title {{ font-size: 18px; font-weight: bold; color: #1f1c2c; border-bottom: 2px solid #e1e8ed; padding-bottom: 8px; margin-bottom: 15px; }}
            .grid {{ display: flex; justify-content: space-between; gap: 10px; margin-bottom: 20px; }}
            .grid-item {{ flex: 1; background: #f0f4f8; padding: 12px; border-radius: 8px; text-align: center; font-size: 14px; font-weight: 600; }}
            .footer {{ background: #f0f4f8; padding: 15px; text-align: center; font-size: 12px; color: #7f8c8d; border-top: 1px solid #e1e8ed; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Interviq</h1>
                <p>AI-Powered Mock Interview Scorecard</p>
            </div>
            <div class="content" style="text-align: center;">
                <h2>Congratulations, {candidate_name}!</h2>
                <p>You have successfully completed your mock interview simulation. Here is your AI evaluation summary:</p>
                <div class="score-circle">{overall_rating}</div>
                <div class="rating-label">Overall Match Rating</div>
                
                <div style="text-align: left; margin-top: 30px;">
                    <div class="section-title">Stage Score Breakdown</div>
                    <div class="grid">
                        <div class="grid-item">MCQ<br/><span style="color:#2ecc71; font-size:18px;">{mcq_score}/100</span></div>
                        <div class="grid-item">Sandbox<br/><span style="color:#e67e22; font-size:18px;">{coding_score}/100</span></div>
                        <div class="grid-item">Verbal<br/><span style="color:#9b59b6; font-size:18px;">{verbal_score}/10</span></div>
                    </div>
                    
                    <div class="section">
                        <div class="section-title">Key Strengths</div>
                        <ul>{strengths_html}</ul>
                    </div>
                    
                    <div class="section">
                        <div class="section-title">Areas of Improvement</div>
                        <ul>{improvements_html}</ul>
                    </div>

                    <div class="section">
                        <div class="section-title">Actionable Recommendation</div>
                        <p>{recommendations}</p>
                    </div>
                </div>
            </div>
            <div class="footer">
                <p>Designed and Evaluated by Interviq Autonomous Orchestration Agents.</p>
                <p>&copy; 2026 Interviq. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """

def send_via_brevo(recipient: str, candidate_name: str, subject: str, html_content: str) -> bool:
    """Dispatches email using Brevo (Sendinblue) transactional email API."""
    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "api-key": Config.BREVO_API_KEY,
        "content-type": "application/json"
    }
    payload = {
        "sender": {"name": Config.BREVO_SENDER_NAME, "email": Config.BREVO_SENDER_EMAIL},
        "to": [{"email": recipient, "name": candidate_name}],
        "subject": subject,
        "htmlContent": html_content
    }
    
    try:
        response = httpx.post(url, headers=headers, json=payload, timeout=10.0)
        if response.status_code in (200, 201, 202):
            logger.info("Successfully sent email via Brevo API.")
            return True
        else:
            logger.error(f"Failed to send email via Brevo. Code: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        logger.error(f"Exception sending email via Brevo API: {e}")
        return False

def send_via_smtp(recipient: str, subject: str, html_content: str) -> bool:
    """Dispatches email using SMTP."""
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = Config.SMTP_FROM
        msg["To"] = recipient
        
        part = MIMEText(html_content, "html")
        msg.attach(part)
        
        # Connect to SMTP server
        server = smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=10)
        server.starttls()
        server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
        server.sendmail(Config.SMTP_FROM, recipient, msg.as_string())
        server.quit()
        logger.info("Successfully sent email via SMTP.")
        return True
    except Exception as e:
        logger.error(f"Failed to send email via SMTP: {e}")
        return False

def send_scorecard_email(recipient_email: str, candidate_name: str, scorecard: Dict[str, Any]) -> bool:
    """Orchestrates sending email. Prioritizes Brevo, falls back to SMTP, then logs to console."""
    subject = f"Your Interviq Evaluation Scorecard for {candidate_name}"
    html_content = build_scorecard_html(candidate_name, scorecard)
    
    if Config.has_brevo():
        logger.info("Attempting email dispatch via Brevo...")
        if send_via_brevo(recipient_email, candidate_name, subject, html_content):
            return True
        
    if Config.has_smtp():
        logger.info("Attempting email dispatch via SMTP...")
        if send_via_smtp(recipient_email, subject, html_content):
            return True
            
    # Mock fallback log
    logger.warning("Mail server configurations not available or failed. Scorecard output simulation logged below:")
    logger.info(f"MOCK EMAIL DISPATCH TO {recipient_email}:\nSubject: {subject}\nHTML Length: {len(html_content)} characters")
    return True
