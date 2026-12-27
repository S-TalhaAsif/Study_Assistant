from pathlib import Path
from src.notes import ingest, collection

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    lines = (root / "data" / "example_os.txt").read_text(encoding="utf-8-sig").splitlines()
    # Replace the earlier bundled, single-chunk demo index.
    collection().delete(where={"source": "example_os.txt"})
    for i, line in enumerate(filter(str.strip, lines), 1):
        print(f"Indexed example {i}", ingest(line.encode("utf-8"),
              f"example_os_{i:02d}.txt", "Operating systems"), "chunks")
