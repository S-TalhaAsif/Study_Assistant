import unittest
from src.notes import clean_text, chunk_text, read_pages
from src.agent import grounded_answer, check_answer

class TestNotes(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(clean_text("Page 2\n  Hello   world\n3"), "Hello world")

    def test_overlap(self):
        chunks = chunk_text(" ".join(str(i) for i in range(9)), size=5, overlap=2)
        self.assertEqual(chunks, ["0 1 2 3 4", "3 4 5 6 7", "6 7 8"])

    def test_text_page(self):
        self.assertEqual(read_pages(b"hello", "a.txt"), [(1, "hello")])

    def test_no_evidence(self):
        self.assertEqual(grounded_answer("question", [])["answer"], "Not in your notes")

    def test_grade(self):
        self.assertTrue(check_answer({"correct_index": 1, "explanation": "yes"}, 1)["correct"])

if __name__ == "__main__":
    unittest.main()
