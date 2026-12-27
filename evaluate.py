"""Run retrieval evaluation after seeding the demo. Optional live Gemini evaluation."""
import argparse
import json
from pathlib import Path
from src.notes import search_notes
from src.agent import grounded_answer

QUESTIONS = [
    ("What is a process?", "program in execution"),
    ("What is a thread?", "execution unit"),
    ("What does a context switch do?", "saves the state"),
    ("What does a scheduler select?", "ready process"),
    ("What is a semaphore?", "counter"),
    ("What is a mutex?", "mutual exclusion"),
    ("What is deadlock?", "wait indefinitely"),
    ("What does virtual memory map?", "virtual addresses"),
    ("What is a page?", "fixed-size block"),
    ("What is a page fault?", "not currently mapped"),
    ("What does a TLB cache?", "address translations"),
    ("What does a file system organize?", "files and directories"),
    ("What is a system call?", "service from the kernel"),
    ("How does round-robin scheduling work?", "time slice"),
    ("What is a race condition?", "timing of concurrent"),
    ("What do threads share?", "address space"),
    ("Who enters a critical section with a mutex?", "one owner"),
    ("What is the capital of Peru?", None),
    ("How do I bake sourdough?", None),
    ("What is the chemical formula of water?", None),
]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Send retrieved notes to Gemini")
    args = parser.parse_args()
    rows = []
    for question, expected in QUESTIONS:
        chunks = search_notes(question)
        hit = any(expected.lower() in c["text"].lower() and c["source"].startswith("example_os")
                  for c in chunks) if expected else None
        row = {"question": question, "expected_phrase": expected, "retrieval_hit": hit,
               "empty_retrieval": not chunks}
        if args.live:
            answer = grounded_answer(question, chunks)
            row.update(answer=answer, refused=answer["answer"] == "Not in your notes")
        rows.append(row)
    result = {"retrieval_hit_rate": sum(r["retrieval_hit"] is True for r in rows) / 17,
              "questions": rows}
    if args.live:
        result["refusal_accuracy"] = sum(r["refused"] for r in rows if r["expected_phrase"] is None) / 3
    path = Path("evaluation_results.json")
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("Results written to", path)
