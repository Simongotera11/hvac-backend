"""Run labeled HVAC retrieval and answer evaluations against the configured Azure services."""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR.parent))

from app.config import Config
from app.services.openai_service import OpenAIService
from app.services.passages import manual_name, select_passages
from app.services.search_service import SearchService


def run_case(case, output_dir):
    dest = output_dir / (case["id"] + ".json")
    if dest.exists():
        saved = json.loads(dest.read_text(encoding="utf-8"))
        if any(saved.get(key) != value for key, value in case.items()):
            raise ValueError(f"Case changed: {case['id']}. Choose a fresh output directory.")
        print(f"{case['id']} already saved", flush=True)
        return

    question = case["question"]
    results = SearchService().search_documents(question, 5)
    pages = [(manual_name(result), result.get("page")) for result in results]
    target = (case["source_pdf"], case["page"])
    rank = pages.index(target) + 1 if target in pages else None
    record = {**case, "results": pages, "rank": rank}

    if rank is not None:
        sources = select_passages(results, question, question, Config.MAX_CONTEXT_LENGTH)
        context = "\n\n".join(f"[{s['id']}]\n{s['content']}" for s in sources)
        answer, usage, cost = OpenAIService().generate_answer(question, context, [])
        record.update(sources=sources, answer=answer, usage=usage, cost=str(cost))

    pending = dest.with_suffix(".tmp")
    pending.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    pending.replace(dest)
    print(f"{case['id']} rank={rank}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=EVAL_DIR / "cases.jsonl",
                        help="Labeled questions in JSONL format (default: bundled 30 cases)")
    parser.add_argument("--output-dir", type=Path, default=EVAL_DIR / "results",
                        help="Directory for resumable per-case results (default: evals/results)")
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r"[\w-]+", name) for name in ids):
        parser.error("Case IDs must be unique and contain only letters, digits, underscores or hyphens.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(partial(run_case, output_dir=args.output_dir), cases))


if __name__ == "__main__":
    main()
