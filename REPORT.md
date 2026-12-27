# AI Study Assistant report

## Design

The Streamlit interface keeps conversation and quiz state in the current browser session. Chroma stores local embeddings and chunk metadata. PDF text is extracted page by page, normalized and split into windows of up to 400 words with 50 words of overlap. TXT files use page 1. Repeated short lines at page edges are removed when they occur on at least 60% of pages in a PDF with three or more pages. This heuristic can remove legitimate repeated text.

```mermaid
flowchart LR
    U[Student] --> UI[Streamlit]
    UI --> A[Agent]
    A <--> L[Gemini]
    A --> T[Study tools]
    T --> C[Chroma]
    UI --> S[scores.json]
    T --> S
    UI --> C
```

## Tools and decisions

- search_notes returns chunks with source, page, topic and cosine distance. The default distance cutoff is 0.45 and needs calibration against real notes.
- make_quiz generates multiple-choice questions using retrieved chunks and records a source for each.
- check_answer compares the selected option with the stored key and displays its explanation.
- save_score records completed quizzes with UTC dates. get_weak_topics uses cumulative accuracy below 60%.
- The agent chooses search or progress lookup for up to five steps, then generates a grounded response. Quiz and score writes are explicit UI actions.
- Notes are passed as data with instructions to ignore instructions inside them. This reduces risk but does not guarantee resistance to malicious content. Citation IDs are validated against retrieved chunks, but entailment still needs human review.

## Evaluation

The bundled test set has 17 in-scope and 3 out-of-scope questions. Retrieval hit rate is the fraction of in-scope questions whose retrieved chunks contain the expected phrase from the example source. This is a simple proxy and can overstate quality on short notes. Refusal accuracy is the fraction of out-of-scope questions answered with the exact refusal. Run the commands in README.md to generate results.

Answer accuracy requires manual review of the live answers. Mark each of the 17 in-scope answers correct only if its claims match the notes and its citation points to the supporting page. Divide correct answers by 17. For five quizzes, review factual support, clarity, plausible distractors and exactly one correct option. Record the findings below after running the app.

| Metric | Result |
| --- | --- |
| Retrieval hit rate | 16/17 (94.1%) on bundled example |
| Answer accuracy | Pending live manual review |
| Refusal accuracy | Run evaluate.py --live |
| Quiz quality, 5 quizzes | Pending manual review |

The example was evaluated with the local Chroma model and the default 0.45 distance cutoff. The TLB abbreviation question missed its matching note. No Gemini key was supplied, so live answer accuracy, refusal accuracy and quiz quality remain unmeasured. The dashboard screenshot uses illustrative sample scores.

## Demo screenshots

![Chat](screenshots/chat.jpg)

![Quiz](screenshots/quiz.jpg)

![Dashboard with sample scores](screenshots/dashboard_sample.jpg)

## Limitations

Accuracy depends on note quality, extraction and chunking. Scanned PDFs need OCR. Similarity thresholds may reject relevant material or admit unrelated chunks. The default MiniLM model truncates long inputs, so later parts of a 400-word chunk may have limited influence on its embedding. Citation validation cannot establish that a claim is supported. Quiz answer keys can be wrong. Gemini free-tier rate limits can interrupt generation. Free-tier prompts may be used by Google to improve products, so avoid uploading private material and check current terms. Chat history is lost when the session ends. Score storage is intended for a single local user.
