import os
from dotenv import load_dotenv

# Load variables from .env if present
load_dotenv()

class Config:
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
    MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
    DB_NAME = os.getenv("DB_NAME", "interviq_db").strip()
    
    # SMTP Config
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587").strip())
    SMTP_USER = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM = os.getenv("SMTP_FROM", "noreply@interviq.ai").strip()
    
    # Brevo Config
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
    BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "noreply@interviq.ai").strip()
    BREVO_SENDER_NAME = os.getenv("BREVO_SENDER_NAME", "Interviq AI").strip()
    
    # Run config
    PORT = int(os.getenv("PORT", "8000"))
    HOST = os.getenv("HOST", "127.0.0.1")

    @classmethod
    def has_groq(cls) -> bool:
        return bool(cls.GROQ_API_KEY)

    @classmethod
    def has_mongodb(cls) -> bool:
        return bool(cls.MONGODB_URI)

    @classmethod
    def has_smtp(cls) -> bool:
        return bool(cls.SMTP_USER and cls.SMTP_PASSWORD)

    @classmethod
    def has_brevo(cls) -> bool:
        return bool(cls.BREVO_API_KEY)
