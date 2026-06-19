import unittest
import database
import resume_parser
import problem_bank
import sandbox
import ai_service

class TestInterviqSystem(unittest.TestCase):

    def test_resume_parser_heuristics(self):
        """Test the regex parser parses skills and seniority level correctly."""
        text = """
        John Doe
        Email: john@doe.com
        Phone: +1 555-0199
        Experience: Senior Software Engineer with 8 years of building applications.
        Skills: Python, Javascript, React, FastAPI, AWS, Docker.
        """
        parsed = resume_parser.parse_resume(text.encode('utf-8'), "resume.txt")
        self.assertEqual(parsed["name"], "John Doe")
        self.assertEqual(parsed["email"], "john@doe.com")
        self.assertEqual(parsed["seniority"], "Senior")
        self.assertIn("Python", parsed["skills"])
        self.assertIn("Fastapi", parsed["skills"])

    def test_sandbox_success_execution(self):
        """Test executing valid code against a problem succeeds."""
        problem = {
            "id": "fizzbuzz_list",
            "entry_point": "fizzbuzz",
            "test_cases": [
                {"input": [5], "expected": ["1", "2", "Fizz", "4", "Buzz"]}
            ]
        }
        user_code = (
            "def fizzbuzz(n):\n"
            "    res = []\n"
            "    for i in range(1, n + 1):\n"
            "        if i % 3 == 0:\n"
            "            res.append('Fizz')\n"
            "        elif i % 5 == 0:\n"
            "            res.append('Buzz')\n"
            "        else:\n"
            "            res.append(str(i))\n"
            "    return res\n"
        )
        result = sandbox.execute_user_code(problem, user_code)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["test_results"]), 1)
        self.assertTrue(result["test_results"][0]["passed"])

    def test_sandbox_wrong_output(self):
        """Test code that produces wrong output gets correctly marked failed."""
        problem = {
            "id": "fizzbuzz_list",
            "entry_point": "fizzbuzz",
            "test_cases": [
                {"input": [5], "expected": ["1", "2", "Fizz", "4", "Buzz"]}
            ]
        }
        # Returns [1, 2, 3...] instead of string formatting
        user_code = "def fizzbuzz(n): return list(range(1, n+1))"
        result = sandbox.execute_user_code(problem, user_code)
        self.assertFalse(result["passed"])
        self.assertFalse(result["test_results"][0]["passed"])

    def test_sandbox_security_blocks(self):
        """Test sandbox blocklists dangerous libraries."""
        problem = {
            "id": "two_sum",
            "entry_point": "two_sum",
            "test_cases": [{"input": [[1, 2], 3], "expected": [0, 1]}]
        }
        # Attempt standard file read
        user_code = (
            "import os\n"
            "def two_sum(nums, target):\n"
            "    os.system('echo hacking')\n"
            "    return [0, 1]\n"
        )
        result = sandbox.execute_user_code(problem, user_code)
        self.assertFalse(result["passed"])
        self.assertIn("Security Restriction", result["error"])

    def test_in_memory_database(self):
        """Test database operation works with transparent memory fallback."""
        session_id = database.create_session({"test_key": "initial_value"})
        self.assertIsNotNone(session_id)
        
        session = database.get_session(session_id)
        self.assertEqual(session["test_key"], "initial_value")
        
        updated = database.update_session(session_id, {"$set": {"test_key": "updated_value"}})
        self.assertTrue(updated)
        
        session = database.get_session(session_id)
        self.assertEqual(session["test_key"], "updated_value")

if __name__ == "__main__":
    unittest.main()
