# 🎯 NUMBER HUNT

> **Think Smart. Guess Right. Beat the Odds.**

A premium dark-mode number guessing game built with **Python** and **Streamlit**. The interface is in Indonesian. Guess the secret number before your attempts run out, climb the session leaderboard, and track your stats.

## Features

- Three difficulty levels: **EASY** (1–50, 10 attempts), **NORMAL** (1–100, 7 attempts), **HARD** (1–500, 5 attempts)
- Hints after every wrong guess (too small / too big), remaining attempts, and a hot/cold proximity hint
- Live range tracker that narrows down where the secret number can be
- Score system, statistics (played, wins, losses, win rate, best score), guess history, and a session leaderboard
- Attempts progress bar and live status indicator
- Glassmorphism dark UI with purple and cyan accents, responsive on desktop and mobile

## Game rules and fairness

- The secret number is created once per game and only revealed when the game ends.
- Every valid, new guess uses exactly one attempt.
- Empty, non-integer, out-of-range, and duplicate guesses do **not** use an attempt.
- Changing difficulty starts a fresh game. Restarting mid-game asks for confirmation.
- Unfinished (restarted) games are not counted in the statistics.
- The proximity hint is deliberately coarse. An exact numeric difference combined with the too-high/too-low direction would reveal the secret number.

### Scoring

```
score = difficulty multiplier × (100 + 50 × remaining attempts)
```

Multipliers: EASY ×1, NORMAL ×2, HARD ×4. A loss scores 0. Example: winning on NORMAL with 5 attempts left gives 2 × (100 + 250) = 700.

## Project structure

```
number-hunt/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .streamlit/
│   └── config.toml
└── assets/
    └── .gitkeep
```

## Run locally

Requires Python 3.9 or newer.

```bash
git clone https://github.com/<your-username>/number-hunt.git
cd number-hunt

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

## Upload to GitHub

1. Create a new empty repository on GitHub named `number-hunt` (no README, no .gitignore).
2. In the project folder, run:

```bash
git init
git add .
git commit -m "Initial commit: NUMBER HUNT"
git branch -M main
git remote add origin https://github.com/<your-username>/number-hunt.git
git push -u origin main
```

## Deploy to Streamlit Community Cloud

1. Sign in at https://share.streamlit.io with your GitHub account.
2. Click **Create app** and choose **Deploy a public app from GitHub**.
3. Select your repository, the `main` branch, and set the main file path to `app.py`.
4. Click **Deploy**. The first build takes a minute or two.
5. Every `git push` to `main` redeploys the app automatically.

No secrets or API keys are needed.

## Troubleshooting

- **`streamlit: command not found`**: activate your virtual environment, or run `python -m streamlit run app.py`.
- **Old Streamlit version errors**: run `pip install --upgrade streamlit`.

---

Created with Python & Streamlit.
