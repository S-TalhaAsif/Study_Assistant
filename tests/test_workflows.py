import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import agent, scores

class TestWorkflows(unittest.TestCase):
    def test_score_persistence_and_weak_threshold(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(scores, "DATA", Path(folder)):
            scores.save_score("Memory", 2, 5)
            scores.save_score("Processes", 3, 5)
            self.assertEqual(len(scores.load_scores()), 2)
            self.assertEqual(scores.get_weak_topics(), [{"topic": "Memory", "accuracy": 0.4}])

    def test_invalid_score(self):
        with self.assertRaises(ValueError):
            scores.save_score("Memory", 6, 5)

    def test_no_match_needs_no_api_key(self):
        with patch.object(agent, "search_notes", return_value=[]), patch.object(agent, "ask_json") as ask:
            self.assertEqual(agent.run_agent("Unrelated", [])["answer"], "Not in your notes")
            ask.assert_not_called()

    def test_citation_validation(self):
        chunks = [{"text": "A mutex provides mutual exclusion.", "source": "os.pdf", "page": 2}]
        with patch.object(agent, "ask_json", return_value={"answer": "A mutex excludes others.", "citations": [0]}):
            result = agent.grounded_answer("What is a mutex?", chunks)
            self.assertEqual(result["sources"], [{"source": "os.pdf", "page": 2}])
        with patch.object(agent, "ask_json", return_value={"answer": "Unsupported", "citations": [9]}):
            self.assertEqual(agent.grounded_answer("Question", chunks)["answer"], "Not in your notes")
