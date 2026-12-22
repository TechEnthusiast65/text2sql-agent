import json
import sys
import pandas as pd
from executor import run_sql

run, qfile, db, qid = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
row = pd.read_csv(f"eval/results_{run}.csv").query("id == @qid").iloc[0]
with open(qfile, encoding="utf-8") as f:
    gold_sql = next(q["gold_sql"] for q in json.load(f) if q["id"] == qid)

print("QUESTION:", row["question"])
print("\nPREDICTED SQL:\n", row["predicted_sql"])
print(run_sql(row["predicted_sql"], db_path=db))
print("\nGOLD SQL:\n", gold_sql)
print(run_sql(gold_sql, db_path=db))