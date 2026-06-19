import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("interviq.db")

class InMemoryDB:
    """Fallback in-memory store for session documents."""
    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}
        logger.info("Initializing Interviq in-memory database fallback...")

    def create_session(self, session_data: Dict[str, Any]) -> str:
        session_id = str(uuid.uuid4())
        session_data["_id"] = session_id
        session_data["session_id"] = session_id
        session_data["created_at"] = datetime.utcnow()
        self._sessions[session_id] = session_data
        return session_id

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._sessions.get(session_id)

    def update_session(self, session_id: str, updates: Dict[str, Any]) -> bool:
        if session_id not in self._sessions:
            return False
        
        # Handle operators like $set or $push if needed, otherwise merge
        # To keep it simple, we do standard dict updates.
        # Check if keys are operators or normal updates
        if any(k.startswith('$') for k in updates.keys()):
            for op, val in updates.items():
                if op == "$set":
                    self._sessions[session_id].update(val)
                elif op == "$push":
                    for field, item in val.items():
                        if field not in self._sessions[session_id]:
                            self._sessions[session_id][field] = []
                        self._sessions[session_id][field].append(item)
        else:
            self._sessions[session_id].update(updates)
        return True


# DB Client Selection Logic
_mongo_client: Optional[MongoClient] = None
_db = None
_use_fallback = False

if Config.MONGODB_URI:
    try:
        # Short timeout (2 seconds) to avoid freezing startup
        _mongo_client = MongoClient(Config.MONGODB_URI, serverSelectionTimeoutMS=2000)
        # Trigger an operations check
        _mongo_client.admin.command('ping')
        _db = _mongo_client[Config.DB_NAME]
        logger.info("Successfully connected to MongoDB.")
    except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
        logger.warning(f"Failed to connect to MongoDB at {Config.MONGODB_URI}: {e}. Falling back to In-Memory DB.")
        _use_fallback = True
else:
    logger.info("No MongoDB URI configured. Falling back to In-Memory DB.")
    _use_fallback = True

if _use_fallback:
    db_store = InMemoryDB()
else:
    db_store = None


def create_session(session_data: Dict[str, Any]) -> str:
    """Creates a new interview session and returns its ID."""
    if _use_fallback:
        return db_store.create_session(session_data)
    
    session_id = str(uuid.uuid4())
    session_data["_id"] = session_id
    session_data["session_id"] = session_id
    session_data["created_at"] = datetime.utcnow()
    _db.sessions.insert_one(session_data)
    return session_id


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Retrieves an interview session by ID."""
    if _use_fallback:
        return db_store.get_session(session_id)
    
    return _db.sessions.find_one({"_id": session_id})


def update_session(session_id: str, updates: Dict[str, Any]) -> bool:
    """Updates fields of an interview session."""
    if _use_fallback:
        return db_store.update_session(session_id, updates)
    
    result = _db.sessions.update_one({"_id": session_id}, updates)
    return result.modified_count > 0 or result.matched_count > 0
