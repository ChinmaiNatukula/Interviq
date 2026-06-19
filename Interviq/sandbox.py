import sys
import json
import subprocess
import tempfile
import os
import re
import logging
from typing import Dict, Any, List

logger = logging.getLogger("interviq.sandbox")

# Security blacklists
DANGEROUS_PATTERNS = [
    r"\bimport\b\s+(?:os|sys|subprocess|shutil|socket|urllib|requests|pty|platform|builtins)\b",
    r"\bfrom\s+(?:os|sys|subprocess|shutil|socket|urllib|requests|pty|platform|builtins)\b",
    r"\beval\s*\(",
    r"\bexec\s*\(",
    r"\bopen\s*\(",
    r"__subclasses__",
    r"__builtins__",
    r"__globals__",
    r"\bos\s*\.",
    r"\bsys\s*\.",
    r"\bsubprocess\s*\."
]

def check_security(code: str) -> bool:
    """Returns True if code is secure (doesn't contain blacklisted patterns), False otherwise."""
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, code):
            logger.warning(f"Security Alert: Dangerous pattern matched: '{pattern}'")
            return False
    return True

def execute_user_code(problem: Dict[str, Any], user_code: str) -> Dict[str, Any]:
    """
    Executes user code against the problem's test cases in an isolated subprocess.
    Returns test suite details and overall success status.
    """
    # 1. Security scan
    if not check_security(user_code):
        return {
            "passed": False,
            "error": "Security Restriction: The use of system modules (os, sys, subprocess, open, eval, exec) is prohibited.",
            "test_results": []
        }

    entry_point = problem.get("entry_point")
    test_cases = problem.get("test_cases", [])
    
    # 2. Build the runner script
    # We will serialize inputs/expected outputs as JSON, pass them to a runner script.
    # The runner script will output results in a specific JSON format.
    runner_template = f"""
import json
import sys

# Candidates code
{user_code}

test_cases = {repr(test_cases)}
results = []
all_passed = True

for idx, tc in enumerate(test_cases):
    args = tc['input']
    expected = tc['expected']
    
    try:
        # Call the user function
        result = {entry_point}(*args)
        
        # Simple equivalence matching
        passed = result == expected
        if not passed:
            all_passed = False
            
        results.append({{
            "case": idx + 1,
            "passed": passed,
            "input": str(args),
            "expected": str(expected),
            "got": str(result),
            "error": None
        }})
    except Exception as e:
        all_passed = False
        results.append({{
            "case": idx + 1,
            "passed": False,
            "input": str(args),
            "expected": str(expected),
            "got": None,
            "error": f"{{type(e).__name__}}: {{str(e)}}"
        }})

print(json.dumps({{"passed": all_passed, "test_results": results}}))
"""

    # Write to a temp file and execute
    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False, mode="w", encoding="utf-8") as temp_file:
            temp_file.write(runner_template)
            temp_file_path = temp_file.name

        # Run with timeout limits (e.g. 2 seconds)
        # Use sys.executable to run with the current python interpreter
        result = subprocess.run(
            [sys.executable, temp_file_path],
            capture_output=True,
            text=True,
            timeout=2.0
        )
        
        if result.returncode != 0:
            # Code execution crashed (e.g., SyntaxError or similar base issue)
            # Format stderr nicely for candidates
            clean_error = result.stderr.strip()
            # Strip file paths from standard traceback for cleaner UI
            clean_error = re.sub(r'File ".*?", line', 'Line', clean_error)
            return {
                "passed": False,
                "error": f"Execution Error:\n{clean_error}",
                "test_results": []
            }
            
        # Parse output JSON
        output_json = json.loads(result.stdout.strip())
        return output_json
        
    except subprocess.TimeoutExpired:
        return {
            "passed": False,
            "error": "TimeLimitExceeded: Your code took too long to run (Limit: 2s). Ensure there are no infinite loops.",
            "test_results": []
        }
    except Exception as e:
        logger.error(f"Sandbox runtime execution failed: {e}")
        return {
            "passed": False,
            "error": f"Unexpected Sandbox Failure: {str(e)}",
            "test_results": []
        }
    finally:
        # Clean up temp file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.remove(temp_file_path)
            except Exception as e:
                logger.warning(f"Could not delete temp sandbox file {temp_file_path}: {e}")
