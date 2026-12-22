# Text-to-SQL Analyst

Ask a database questions in plain English. The app writes the SQL, checks that it is safe, runs it on a read-only connection, and shows the query, a table, a chart and a short explanation.

**Live demo:** _add your link here after deploying_ | **Built with:** Python, Gemini API (free tier), SQLite, sqlglot, Streamlit

<!-- Add a screenshot here, for example: ![App screenshot](docs/screenshot.png) -->

## Why this project

Most text-to-SQL demos stop at "it generated a query". I wanted to answer harder questions: how often is it actually right, what happens on a messy database it has never seen, and can it be stopped from doing damage? So the project has a safety layer, a repair loop, and a measured evaluation with the failures left in.

## How it works

```mermaid
flowchart TD
    A[User question] --> B[Prompt builder: schema + rules]
    B --> C[LLM with fallback models]
    C --> D{SQL validator}
    D -- not a single SELECT --> X[Refuse]
    D -- ok --> E[Read-only executor: row limit, 5s timeout]
    E -- error --> F[Repair prompt, max 2 retries] --> C
    E -- success --> G[Table, chart, explanation]
```

1. **Schema reader** (`schema.py`) pulls the `CREATE TABLE` statements, including foreign keys, comments and optional sample rows, so the model knows what exists.
2. **Prompt builder and pipeline** (`pipeline.py`) asks the model for one SQLite `SELECT`.
3. **Validator** (`safety.py`) parses the SQL with `sqlglot`. It must be exactly one `SELECT` or `WITH` query. Anything else is refused, and so is a reply that is not SQL at all.
4. **Executor** (`executor.py`) opens the database with `mode=ro` (read-only), reads at most 200 rows, and aborts queries that run longer than 5 seconds.
5. **Repair loop** sends the failed SQL and the exact error back to the model, up to 2 times.
6. **LLM client** (`llm.py`) tries a chain of models with retries and a timeout, because free-tier models are sometimes overloaded or retired.

### Safety design

Two independent layers protect the data. The validator blocks anything that is not a single `SELECT` before it reaches the database. Even if a bad statement slipped through, SQLite itself rejects writes on the read-only connection. I tested this with requests like "Delete all the artists": the model's `DELETE` is blocked and nothing is changed. The system does not try to "repair" an unsafe request into something else.

## Evaluation

Accuracy is **execution accuracy**: I run a hand-written "gold" query and the model's query, then compare what they return. Row order and extra columns are ignored, numbers are rounded to 2 decimals. I checked the scorer with deliberate wrong answers (`check_scorer.py`) to confirm it can fail.

I tested on two databases, 30 questions each, with difficulty levels from easy to expert:

- **Chinook**, a well-known music store sample database.
- **A messy shop database** I generated (`make_shop_db.py`) with cryptic names (`cust_nm`, `ord_hdr`), status codes (`S`/`C`/`P`/`R`), prices in cents, NULL discounts and order-level discounts. It is less likely to resemble anything the model has seen.

| Database | Schema given to the model | Accuracy |
|---|---|---|
| Chinook | Schema + sample rows | **100%** (30/30) |
| Shop | Schema + code comments + sample rows | **96.7%** (29/30) |
| Shop | Code comments hidden, sample rows shown | 93.3% (28/30) |
| Shop | Comments and sample rows both hidden | **40.0%** (12/30) |

Typical speed was around 1 to 2 seconds per question (median), with occasional 30 to 45 second spikes when the free API was busy.

### What I learned

**1. Documentation mattered more than anything else.** On the shop database, accuracy fell from about 95% to 40% when the model could see neither the code explanations nor example rows. Either one alone was enough to keep accuracy high, because the example rows revealed values like `'S'` and `'IN'`.

**2. The failures were silent.** With no documentation, the model guessed that codes would be words: it wrote `status_cd = 'CANCELLED'` (real value `'C'`), `tier_cd = 'gold'` (`'G'`), `ctry_cd = 'India'` (`'IN'`) and `reason_cd = 'defective'` (`'D'`). These queries are valid SQL, so they ran without errors and returned `0`.

**3. The repair loop did not help on this data, and I could not make it help.** It fixes queries that fail (for example a misspelled column, which I demonstrate by injecting one). It did nothing for queries that run and return wrong answers, which were all of the real failures. Retries stayed at 0% in every evaluation run.

**4. A classic logic error.** For "How many customers have never had an order returned?" the model wrote a `LEFT JOIN ... WHERE return IS NULL` query. That finds customers with at least one unreturned order, so it returned 200 instead of the correct 90. I kept this failure in the test set as a documented example. (In a later run the same question happened to pass, so model output varies between runs.)

### Limitations

- **Small test sets.** 30 questions per database; one question is about 3 percentage points. Each configuration was run once, and I saw the same question flip between runs, so small differences are within noise. Only the 40% result is clearly outside it.
- **I wrote the test questions and gold queries myself**, so they reflect my idea of a correct answer. Some questions have more than one defensible reading.
- **Chinook is widely published**, so a strong score there says little. The shop database is the more informative test.
- **Not tested:** ambiguous questions, multi-turn conversations, other SQL dialects, large databases, or non-English questions.
- **Free-tier constraints:** rate limits and model availability change, and a few models returned "retired" or "overloaded" errors during development. The fallback chain handles this, but the demo can be slow when the API is busy.
- **The explanation text is generated by the model** from the first 10 result rows only, so it should be checked against the table.

### Ideas for next steps

- Automatically add the distinct values of low-cardinality columns (like `status_cd`) to the prompt, to fix the "guessed code" failures without manual documentation.
- Treat suspicious results (zero rows, or "all customers") as a signal to retry with the real column values.
- Run each configuration several times and report averages.
- Add a refusal test set for unsafe and ambiguous questions.

## Run it yourself

Requires Python 3.10+ and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/YOUR_USERNAME/text2sql-agent.git
cd text2sql-agent
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Create a file named `.env` in the project folder:

```
GEMINI_API_KEY=your_key_here
```

Newer Google keys start with `AQ.` and work with the native `google-genai` library used here. Never commit `.env`; it is listed in `.gitignore`.

```bash
python make_shop_db.py         # generates data/shop.sqlite (optional)
streamlit run app.py           # starts the web app
```

### Reproduce the evaluation

```bash
python run_eval.py --name chinook_baseline
python run_eval.py --name shop_baseline --db data/shop.sqlite --questions eval/shop_questions.json
python run_eval.py --name shop_nocomments --nocomments --db data/shop.sqlite --questions eval/shop_questions.json
python run_eval.py --name shop_bare --nocomments --samples 0 --db data/shop.sqlite --questions eval/shop_questions.json
python check_scorer.py         # confirms the scorer rejects wrong answers
```

Results are saved to `eval/results_<name>.csv` with the generated SQL for every question. Because model output varies, your numbers may differ slightly.

## Project structure

```
app.py                Streamlit interface
pipeline.py           prompt -> SQL -> validate -> run -> repair loop
llm.py                Gemini client with model fallback, retries and timeout
schema.py             schema reader (comments and sample rows optional)
safety.py             SQL validator (sqlglot)
executor.py           read-only execution with row limit and timeout
run_eval.py           evaluation runner and scorer
check_scorer.py       sanity check that the scorer can fail
check_fail.py         compare a failed query with its gold query
make_shop_db.py       generates the messy shop database
data/                 chinook.sqlite (and shop.sqlite once generated)
eval/                 test questions and results
```
