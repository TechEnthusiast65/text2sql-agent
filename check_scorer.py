from executor import run_sql
from run_eval import results_match

gold = run_sql("SELECT COUNT(*) FROM Customer")
gold_names = run_sql("SELECT Name FROM Genre")

print("same result, expect True:      ", results_match(gold, run_sql("SELECT COUNT(*) FROM [Customer]")))
print("wrong count, expect False:     ", results_match(gold, run_sql("SELECT COUNT(*) FROM Artist")))
print("same row count, wrong names:   ", results_match(gold_names, run_sql("SELECT Name FROM Artist LIMIT 25")), "(expect False)")
print("extra column, expect True:     ", results_match(gold_names, run_sql("SELECT Name, GenreId FROM Genre")))
print("too few rows, expect False:    ", results_match(gold_names, run_sql("SELECT Name FROM Genre LIMIT 5")))