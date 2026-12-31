<<<<<<< HEAD
# AI Product Review Analyzer
Intern: Sarvesh M

## Run
Install PostgreSQL, then create the database:

    createdb -U postgres reviews_db

Set the connection string, replacing YOUR_PASSWORD.

    # macOS / Linux
    export DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/reviews_db"
    # Windows PowerShell
    $env:DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/reviews_db"

Then install and start (the table is created automatically):

    pip install -r requirements.txt
    python app.py
Open http://localhost:5000, enter a product name and upload `sample_reviews.csv`.

## How it works
Flask backend, PostgreSQL storage (`reviews` table), HTML/JavaScript dashboard.
Sentiment uses VADER, a pre-built lexicon and rule-based NLP model (not a large language model).

## Reading the insights
- **Sentiment distribution:** share of positive, neutral and negative reviews. A score of 0.05 or more is positive, -0.05 or less is negative.
- **Feature frequency:** number of reviews praising or criticising each feature. Long red bars are the first things to fix.
- **Word clouds:** larger words appear more often in positive or negative clauses.
- **Summary:** built from the figures above using a sentence template.

## Limits
English only. Sarcasm and domain-specific phrases (such as "drains quickly") can be misread.
Features come from a fixed keyword list in `app.py`. Uploading to an existing product adds to it,
so uploading the same file twice counts its reviews twice.
=======
# review-analyzer
AI-powered Product Review Analyzer
>>>>>>> b2150cd8454d708f32c395f38a41abe8ebbf3cb6
