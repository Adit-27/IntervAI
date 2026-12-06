import unittest

from utils.llm import (
    LLMError,
    _extract_json,
    validate_evaluation_response,
    validate_question_response,
    validate_report_response,
)


class LLMResponseValidationTests(unittest.TestCase):
    def test_extract_json_rejects_non_object_response(self):
        with self.assertRaises(LLMError):
            _extract_json("[1, 2]")

    def test_question_requires_nonempty_text(self):
        with self.assertRaises(LLMError):
            validate_question_response({"question": " "})

    def test_evaluation_rejects_out_of_range_score(self):
        evaluation = {
            "overall_score": 11,
            "relevance": 8,
            "technical_accuracy": 8,
            "completeness": 8,
            "clarity": 8,
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
            "improved_answer": "Improved response",
        }
        with self.assertRaises(LLMError):
            validate_evaluation_response(evaluation)

    def test_report_rejects_invalid_category_score(self):
        report = {
            "overall_score": 75,
            "category_scores": {"communication": "high"},
            "strong_areas": [],
            "weak_areas": [],
            "recommendations": [],
            "summary": "Summary",
            "practice_topics": [],
        }
        with self.assertRaises(LLMError):
            validate_report_response(report)


if __name__ == "__main__":
    unittest.main()
