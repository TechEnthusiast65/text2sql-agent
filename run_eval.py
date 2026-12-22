import argparse
import json
import time
import pandas as pd

from executor import run_sql
from pipeline import answer


def norm(value):
    """Make values comparable: numbers rounded to 2 decimals, everything else as text."""
    try:
        return str(round(float(value), 2))
    except (TypeError, ValueError):
        return str(value)


def column_values(df, i):
    return sorted(norm(v) for v in df.iloc[:, i])


def results_match(gold, pred):
    """Same number of rows, and every gold column appears in the prediction.

    Row order and extra columns are ignored.
    """
    if gold is None or pred is None or len(gold) != len(pred):
        return False
    pred_cols = [column_values(pred, i) for i in range(pred.shape[1])]
    return all(column_values(gold, i) in pred_cols for i in range(gold.shape[1]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="baseline", help="label for this run")
    parser.add_argument("--db", default="data/chinook.sqlite", help="database to query")
    parser.add_argument("--questions", default="eval/questions.json", help="test question file")
    parser.add_argument("--retries", type=int, default=2, help="self-correction retries")
    parser.add_argument("--samples", type=int, default=2, help="sample rows per table in the prompt")
    parser.add_argument("--nocomments", action="store_true", help="hide schema comments from the model")
    parser.add_argument("--pause", type=float, default=2.0, help="seconds between questions")
    args = parser.parse_args()

    with open(args.questions, encoding="utf-8") as f:
        questions = json.load(f)

    rows = []
    for q in questions:
        gold_df = run_sql(q["gold_sql"], db_path=args.db)
        start = time.time()
        result = answer(q["question"], db_path=args.db, sample_rows=args.samples,
                        max_retries=args.retries, strip_comments=args.nocomments)
        seconds = round(time.time() - start, 1)

        correct = result["success"] and results_match(gold_df, result["result"])
        last_error = result["attempts"][-1]["error"] if result["attempts"] else None
        rows.append({
            "id": q["id"],
            "difficulty": q["difficulty"],
            "question": q["question"],
            "success": result["success"],
            "correct": correct,
            "attempts": len(result["attempts"]),
            "model": result["model"],
            "seconds": seconds,
            "predicted_sql": (result["sql"] or "").replace("\n", " "),
            "error": last_error,
        })
        print(f"Q{q['id']:>2} [{q['difficulty']:<6}] correct={correct} "
              f"attempts={len(result['attempts'])} {seconds}s")
        time.sleep(args.pause)

    df = pd.DataFrame(rows)
    out_path = f"eval/results_{args.name}.csv"
    df.to_csv(out_path, index=False)

    print("\n=== SUMMARY:", args.name, "===")
    print(f"Execution accuracy: {df['correct'].mean() * 100:.1f}% ({df['correct'].sum()}/{len(df)})")
    print(df.groupby("difficulty")["correct"].mean().mul(100).round(1).to_string())
    print(f"Questions needing a retry: {(df['attempts'] > 1).mean() * 100:.1f}%")
    print(f"Average time per question: {df['seconds'].mean():.1f}s")
    print(f"Median time: {df['seconds'].median():.1f}s | 95th percentile: {df['seconds'].quantile(0.95):.1f}s")
    print(f"Details saved to {out_path}")


if __name__ == "__main__":
    main()