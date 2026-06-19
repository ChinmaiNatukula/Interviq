from typing import List, Dict, Any

PROBLEMS: Dict[str, List[Dict[str, Any]]] = {
    "Junior": [
        {
            "id": "fizzbuzz_list",
            "title": "FizzBuzz List Generator",
            "difficulty": "Easy",
            "description": (
                "Write a function `fizzbuzz(n: int) -> list` that returns a list of strings from 1 to `n`.\n\n"
                "For multiples of three, the list should contain 'Fizz' instead of the number.\n"
                "For multiples of five, it should contain 'Buzz'.\n"
                "For numbers which are multiples of both three and five, it should contain 'FizzBuzz'.\n\n"
                "**Example:**\n"
                "`fizzbuzz(5)` -> `['1', '2', 'Fizz', '4', 'Buzz']`"
            ),
            "initial_code": "def fizzbuzz(n: int) -> list:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": [5], "expected": ["1", "2", "Fizz", "4", "Buzz"]},
                {"input": [15], "expected": ["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8", "Fizz", "Buzz", "11", "Fizz", "13", "14", "FizzBuzz"]}
            ],
            "entry_point": "fizzbuzz"
        },
        {
            "id": "is_palindrome",
            "title": "Valid Palindrome",
            "difficulty": "Easy",
            "description": (
                "Write a function `is_palindrome(s: str) -> bool` that returns `True` if the string `s` is a palindrome, "
                "ignoring case and non-alphanumeric characters, and `False` otherwise.\n\n"
                "**Example:**\n"
                "`is_palindrome('A man, a plan, a canal: Panama')` -> `True`\n"
                "`is_palindrome('race a car')` -> `False`"
            ),
            "initial_code": "def is_palindrome(s: str) -> bool:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": ["A man, a plan, a canal: Panama"], "expected": True},
                {"input": ["race a car"], "expected": False},
                {"input": [" "], "expected": True}
            ],
            "entry_point": "is_palindrome"
        }
    ],
    "Mid-Level": [
        {
            "id": "two_sum",
            "title": "Two Sum Indices",
            "difficulty": "Medium",
            "description": (
                "Write a function `two_sum(nums: list, target: int) -> list` that returns indices of the two numbers "
                "such that they add up to `target`.\n\n"
                "You may assume that each input would have exactly one solution, and you may not use the same element twice.\n"
                "You can return the answer in any order.\n\n"
                "**Example:**\n"
                "`two_sum([2, 7, 11, 15], 9)` -> `[0, 1]`"
            ),
            "initial_code": "def two_sum(nums: list, target: int) -> list:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": [[2, 7, 11, 15], 9], "expected": [0, 1]},
                {"input": [[3, 2, 4], 6], "expected": [1, 2]},
                {"input": [[3, 3], 6], "expected": [0, 1]}
            ],
            "entry_point": "two_sum"
        },
        {
            "id": "valid_parentheses",
            "title": "Valid Parentheses Checker",
            "difficulty": "Medium",
            "description": (
                "Write a function `is_valid(s: str) -> bool` that determines if an input string containing "
                "brackets `(`, `)`, `{`, `}`, `[` and `]` is valid.\n\n"
                "An input string is valid if:\n"
                "1. Open brackets must be closed by the same type of brackets.\n"
                "2. Open brackets must be closed in the correct order.\n\n"
                "**Example:**\n"
                "`is_valid('()[]{}')` -> `True`\n"
                "`is_valid('(]')` -> `False`"
            ),
            "initial_code": "def is_valid(s: str) -> bool:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": ["()[]{}"], "expected": True},
                {"input": ["(]"], "expected": False},
                {"input": ["([{}])"], "expected": True},
                {"input": ["["], "expected": False}
            ],
            "entry_point": "is_valid"
        }
    ],
    "Senior": [
        {
            "id": "merge_intervals",
            "title": "Merge Overlapping Intervals",
            "difficulty": "Hard",
            "description": (
                "Write a function `merge_intervals(intervals: list) -> list` that merges all overlapping intervals, "
                "and returns an array of the non-overlapping intervals that cover all the intervals in the input.\n\n"
                "**Example:**\n"
                "`merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]])` -> `[[1, 6], [8, 10], [15, 18]]`"
            ),
            "initial_code": "def merge_intervals(intervals: list) -> list:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]]},
                {"input": [[[1, 4], [4, 5]]], "expected": [[1, 5]]},
                {"input": [[[1, 4], [2, 3]]], "expected": [[1, 4]]}
            ],
            "entry_point": "merge_intervals"
        },
        {
            "id": "longest_consecutive",
            "title": "Longest Consecutive Sequence",
            "difficulty": "Hard",
            "description": (
                "Write a function `longest_consecutive(nums: list) -> int` that returns the length of the longest "
                "consecutive elements sequence from an unsorted array of integers.\n\n"
                "Your algorithm should run in $O(n)$ time complexity.\n\n"
                "**Example:**\n"
                "`longest_consecutive([100, 4, 200, 1, 3, 2])` -> `4` (the sequence is `[1, 2, 3, 4]`)"
            ),
            "initial_code": "def longest_consecutive(nums: list) -> int:\n    # Write your Python code here\n    pass\n",
            "test_cases": [
                {"input": [[100, 4, 200, 1, 3, 2]], "expected": 4},
                {"input": [[0, 3, 7, 2, 5, 8, 4, 6, 0, 1]], "expected": 9},
                {"input": [[]], "expected": 0}
            ],
            "entry_point": "longest_consecutive"
        }
    ]
}

def get_problems_for_seniority(seniority: str) -> List[Dict[str, Any]]:
    """Returns the problems matching the candidate's seniority level, defaulting to Mid-Level if unspecified."""
    level = seniority if seniority in PROBLEMS else "Mid-Level"
    return PROBLEMS[level]
