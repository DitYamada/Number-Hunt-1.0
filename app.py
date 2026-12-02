"""NUMBER HUNT — Premium number guessing game built with Streamlit.

Architecture
------------
* CONFIG        : difficulty presets, messages, constants.
* STATE         : three independent slices in ``st.session_state``:
                  - ``game``        -> the current round (secret, guesses, status)
                  - ``stats``       -> lifetime statistics for this browser session
                  - ``leaderboard`` -> best wins for this browser session
* GAME LOGIC    : pure-ish functions (validation, hints, scoring, finishing a game).
* CALLBACKS     : functions wired to widgets (``on_click`` / ``on_change``).
                  They run BEFORE the script reruns, so every guess is processed
                  exactly once.
* UI            : small render_* functions, one per page section.
* STYLES        : custom CSS injected once through ``st.markdown``.
"""

from __future__ import annotations

import random
import uuid
from datetime import datetime

import streamlit as st

# =============================================================================
# CONFIG
# =============================================================================

APP_NAME = "NUMBER HUNT"
TAGLINE = "Think Smart. Guess Right. Beat the Odds."

# multiplier -> harder levels are worth more points.
DIFFICULTIES: dict[str, dict] = {
    "EASY": {"icon": "🟢", "low": 1, "high": 50, "max_attempts": 10, "multiplier": 1},
    "NORMAL": {"icon": "🟡", "low": 1, "high": 100, "max_attempts": 7, "multiplier": 2},
    "HARD": {"icon": "🔴", "low": 1, "high": 500, "max_attempts": 5, "multiplier": 4},
}
DEFAULT_DIFFICULTY = "NORMAL"

BASE_SCORE = 100  # points every win is worth (before multiplier)
BONUS_PER_REMAINING_ATTEMPT = 50
LEADERBOARD_SIZE = 5

MOTIVATIONS = [
    "Pikirkan rentang yang tersisa, lalu tebak di tengah-tengahnya. 🎯",
    "Setiap tebakan membawamu lebih dekat. Jangan menyerah! 💪",
    "Strategi pencarian biner tidak pernah mengecewakan. 🧠",
    "Tenang, fokus, dan percaya pada logikamu. ✨",
    "Pemburu angka sejati selalu membaca petunjuk dengan teliti. 🔍",
    "Kamu sudah selangkah lebih dekat ke angka rahasia! 🚀",
    "Satu tebakan cerdas lebih berharga daripada tiga tebakan asal. 💡",
]

WIN_MESSAGES = [
    "Luar biasa! Insting dan logikamu tak terkalahkan.",
    "Tepat sasaran! Kamu memang Pemburu Angka sejati.",
    "Brilian! Angka rahasia tidak punya tempat bersembunyi.",
]

LOSE_MESSAGES = [
    "Jangan khawatir, setiap kekalahan adalah latihan. Coba lagi!",
    "Hampir saja! Ronde berikutnya pasti milikmu.",
    "Angka itu licin, tapi kamu pasti bisa menangkapnya lain kali.",
]

STATUS_VIEW = {
    "active": ("pill-active", "GAME AKTIF"),
    "won": ("pill-won", "MENANG"),
    "lost": ("pill-lost", "GAME OVER"),
}

# =============================================================================
# STYLES
# =============================================================================

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&family=Poppins:wght@400;500;600;700&display=swap');

:root {
  --bg-1: #0a0e1f;
  --bg-2: #12172e;
  --purple: #8b5cf6;
  --cyan: #22d3ee;
  --text: #e8ecff;
  --muted: #94a3c8;
  --ok: #34d399;
  --warn: #fbbf24;
  --bad: #f87171;
  --glass: rgba(255, 255, 255, 0.05);
  --glass-border: rgba(255, 255, 255, 0.10);
}

.stApp {
  background:
    radial-gradient(1000px 600px at 8% -10%, rgba(139, 92, 246, 0.28), transparent 60%),
    radial-gradient(900px 500px at 100% 0%, rgba(34, 211, 238, 0.18), transparent 55%),
    linear-gradient(160deg, var(--bg-1), var(--bg-2));
  color: var(--text);
  font-family: 'Poppins', 'Segoe UI', sans-serif;
}
#MainMenu, footer { visibility: hidden; }
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1080px; padding-top: 2rem; padding-bottom: 3rem; }

/* ---------- Header ---------- */
.nh-header {
  display: flex; align-items: center; justify-content: space-between;
  gap: 1rem; flex-wrap: wrap; margin-bottom: 1.6rem;
}
.nh-logo {
  font-family: 'Orbitron', sans-serif; font-weight: 900; font-size: 1.9rem;
  letter-spacing: 0.06em; line-height: 1.1;
  background: linear-gradient(90deg, var(--purple), var(--cyan));
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.nh-tagline { color: var(--muted); font-size: 0.9rem; margin-top: 0.2rem; }

.nh-pill {
  display: inline-flex; align-items: center; gap: 0.5rem;
  padding: 0.4rem 0.9rem; border-radius: 999px; font-size: 0.78rem;
  font-weight: 600; letter-spacing: 0.08em;
  background: var(--glass); border: 1px solid var(--glass-border);
}
.nh-dot { width: 9px; height: 9px; border-radius: 50%; background: currentColor; }
.pill-active { color: var(--ok); }
.pill-active .nh-dot { animation: nh-pulse 1.6s ease-in-out infinite; }
.pill-won { color: var(--cyan); }
.pill-lost { color: var(--bad); }
@keyframes nh-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.7); }
  50% { box-shadow: 0 0 0 7px rgba(52, 211, 153, 0); }
}

/* ---------- Glass cards ---------- */
.glass, [data-testid="stForm"] {
  background: var(--glass);
  border: 1px solid var(--glass-border);
  border-radius: 20px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.35);
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
}
.glass { padding: 1.3rem 1.5rem; margin-bottom: 1rem; }
[data-testid="stForm"] { padding: 1.3rem 1.5rem; margin-bottom: 1rem; }

/* ---------- Hero ---------- */
.nh-hero h1 {
  font-family: 'Orbitron', sans-serif; font-size: 2.3rem; line-height: 1.15;
  margin: 0 0 0.6rem 0; color: var(--text);
}
.nh-hero p { color: var(--muted); margin: 0.2rem 0; max-width: 62ch; line-height: 1.6; }
.nh-levels { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.7rem; margin-top: 1rem; }
.nh-level {
  border: 1px solid var(--glass-border); border-radius: 14px; padding: 0.7rem 0.8rem;
  background: rgba(255, 255, 255, 0.03); color: var(--muted); font-size: 0.8rem;
}
.nh-level strong { display: block; color: var(--text); font-size: 0.95rem; margin-bottom: 0.15rem; }
.nh-level.on {
  border-color: var(--cyan); background: rgba(34, 211, 238, 0.08);
  box-shadow: 0 0 24px rgba(34, 211, 238, 0.15);
}

/* ---------- Section titles ---------- */
.nh-section { font-size: 1.15rem; font-weight: 600; margin: 1.8rem 0 0.8rem 0; color: var(--text); }

/* ---------- Attempts / progress ---------- */
.nh-row { display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; flex-wrap: wrap; }
.nh-row span { color: var(--muted); font-size: 0.9rem; }
.nh-row strong { font-family: 'Orbitron', sans-serif; font-size: 1.3rem; }
.nh-bar { height: 12px; border-radius: 999px; background: rgba(255, 255, 255, 0.08); overflow: hidden; margin: 0.7rem 0 0.6rem 0; }
.nh-bar-fill { height: 100%; border-radius: 999px; transition: width 0.5s ease; }
.tone-high { background: linear-gradient(90deg, var(--purple), var(--cyan)); }
.tone-mid { background: linear-gradient(90deg, #f59e0b, var(--warn)); }
.tone-low { background: linear-gradient(90deg, #ef4444, var(--bad)); }
.nh-range { color: var(--muted); font-size: 0.85rem; }
.nh-range b { color: var(--cyan); }

/* ---------- Notices ---------- */
.nh-notice { border-radius: 16px; padding: 1rem 1.2rem; margin-bottom: 1rem; border: 1px solid var(--glass-border); line-height: 1.55; }
.nh-notice-title { font-weight: 700; font-size: 1.05rem; margin-bottom: 0.25rem; }
.nh-notice small { color: var(--muted); display: block; margin-top: 0.3rem; }
.nh-info { background: rgba(139, 92, 246, 0.12); border-color: rgba(139, 92, 246, 0.4); }
.nh-hint { background: rgba(34, 211, 238, 0.10); border-color: rgba(34, 211, 238, 0.4); }
.nh-error { background: rgba(248, 113, 113, 0.12); border-color: rgba(248, 113, 113, 0.5); }
.nh-warn { background: rgba(251, 191, 36, 0.12); border-color: rgba(251, 191, 36, 0.5); }

/* ---------- Result card ---------- */
.nh-result { text-align: center; padding: 2rem 1.2rem; }
.nh-result h2 { font-family: 'Orbitron', sans-serif; margin: 0 0 0.3rem 0; font-size: 1.7rem; }
.nh-result .msg { color: var(--muted); margin-bottom: 1.2rem; }
.nh-secret {
  font-family: 'Orbitron', sans-serif; font-size: 4.2rem; font-weight: 900; line-height: 1;
  background: linear-gradient(90deg, var(--purple), var(--cyan));
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.nh-secret-label { color: var(--muted); font-size: 0.85rem; margin-bottom: 0.3rem; }
.nh-result-grid { display: flex; justify-content: center; gap: 2rem; flex-wrap: wrap; margin-top: 1.3rem; }
.nh-result-grid div { color: var(--muted); font-size: 0.8rem; }
.nh-result-grid strong { display: block; color: var(--text); font-size: 1.3rem; }
.win-glow { border-color: rgba(34, 211, 238, 0.6); box-shadow: 0 0 60px rgba(34, 211, 238, 0.25), 0 10px 40px rgba(0, 0, 0, 0.35); }
.lose-glow { border-color: rgba(248, 113, 113, 0.5); box-shadow: 0 0 60px rgba(248, 113, 113, 0.18), 0 10px 40px rgba(0, 0, 0, 0.35); }

/* ---------- Stats ---------- */
.nh-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.9rem; }
.nh-stat { text-align: center; padding: 1.1rem 0.6rem; margin: 0; }
.nh-stat .v { font-family: 'Orbitron', sans-serif; font-size: 1.7rem; font-weight: 700; }
.nh-stat .l { color: var(--muted); font-size: 0.8rem; margin-top: 0.2rem; }

/* ---------- Tables ---------- */
.nh-table-wrap { overflow-x: auto; }
.nh-table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
.nh-table th { text-align: left; color: var(--muted); font-weight: 500; padding: 0.5rem 0.7rem; border-bottom: 1px solid var(--glass-border); }
.nh-table td { padding: 0.6rem 0.7rem; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
.nh-table tr:last-child td { border-bottom: none; }
.badge { display: inline-block; padding: 0.15rem 0.6rem; border-radius: 999px; font-size: 0.78rem; font-weight: 600; }
.badge-low { background: rgba(34, 211, 238, 0.15); color: var(--cyan); }
.badge-high { background: rgba(139, 92, 246, 0.2); color: #c4b5fd; }
.badge-correct { background: rgba(52, 211, 153, 0.18); color: var(--ok); }
.nh-empty { color: var(--muted); text-align: center; padding: 0.6rem 0; }

/* ---------- Streamlit widgets ---------- */
[data-testid="stNumberInput"] input {
  font-family: 'Orbitron', sans-serif; font-size: 1.7rem; text-align: center;
  padding: 0.7rem 0.5rem; border-radius: 14px;
}
[data-testid="stNumberInput"] label p { color: var(--muted); }
[data-testid="stNumberInput"] > div > div { border-radius: 14px; }

.stButton > button,
[data-testid="stFormSubmitButton"] > button {
  width: 100%; border-radius: 14px; font-weight: 700; letter-spacing: 0.05em;
  padding: 0.7rem 1rem; border: 1px solid var(--glass-border);
  background: var(--glass); color: var(--text); transition: transform 0.15s ease, box-shadow 0.15s ease;
}
.stButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
  transform: translateY(-2px); border-color: var(--cyan); color: var(--text);
  box-shadow: 0 8px 24px rgba(34, 211, 238, 0.2);
}
button[kind="primary"], button[kind="primaryFormSubmit"],
button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
  background: linear-gradient(90deg, var(--purple), var(--cyan)) !important;
  border: none !important; color: #0a0e1f !important; font-size: 1.05rem !important;
  box-shadow: 0 8px 28px rgba(139, 92, 246, 0.4);
}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover,
button[data-testid="stBaseButton-primary"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
  box-shadow: 0 10px 34px rgba(34, 211, 238, 0.45) !important; color: #0a0e1f !important;
}

[data-testid="stRadio"] label p { font-weight: 600; }
[data-testid="stRadio"] > label p { color: var(--muted); font-weight: 400; }

/* ---------- Footer ---------- */
.nh-footer { text-align: center; color: var(--muted); font-size: 0.85rem; margin-top: 3rem; padding-top: 1.5rem; border-top: 1px solid var(--glass-border); }
.nh-footer strong { color: var(--text); }

/* ---------- Responsive ---------- */
@media (max-width: 640px) {
  .block-container { padding-left: 1rem; padding-right: 1rem; }
  .nh-header { flex-direction: column; align-items: flex-start; }
  .nh-logo { font-size: 1.5rem; }
  .nh-hero h1 { font-size: 1.6rem; }
  .nh-levels { grid-template-columns: 1fr; }
  .nh-secret { font-size: 3.2rem; }
  .nh-stat .v { font-size: 1.4rem; }
}
@media (prefers-reduced-motion: reduce) {
  .pill-active .nh-dot, .nh-bar-fill { animation: none; transition: none; }
}
</style>
"""

# =============================================================================
# HELPERS
# =============================================================================


def render_html(markup: str) -> None:
    """Render an HTML snippet safely through Streamlit.

    Markdown treats indented lines as code blocks and blank lines as paragraph
    breaks, so every line is stripped and joined into a single line first.
    """
    flat = " ".join(line.strip() for line in markup.strip().splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


def input_key(game: dict) -> str:
    """Widget key for the guess input. Changes with every new game so the field is fresh."""
    return f"guess_input_{game['id']}"


# =============================================================================
# STATE
# =============================================================================


def create_game(difficulty: str) -> dict:
    """Create a brand-new round. The secret number lives ONLY here."""
    cfg = DIFFICULTIES[difficulty]
    return {
        "id": uuid.uuid4().hex[:8],
        "difficulty": difficulty,
        "low": cfg["low"],
        "high": cfg["high"],
        "max_attempts": cfg["max_attempts"],
        "secret": random.randint(cfg["low"], cfg["high"]),
        "guesses": [],  # list of {"attempt": int, "value": int, "result": "low"|"high"|"correct"}
        "status": "active",  # "active" | "won" | "lost"
        "score": 0,
        "new_record": False,
        "recorded": False,  # guards against recording stats twice
        "end_message": "",
        "notice": {
            "kind": "info",
            "title": "Permainan baru dimulai!",
            "detail": f"Tebak angka rahasia antara {cfg['low']} dan {cfg['high']}.",
        },
    }


def init_state() -> None:
    """Initialise session state once. Gameplay and statistics are separate slices."""
    ss = st.session_state
    if "difficulty" not in ss:
        ss.difficulty = DEFAULT_DIFFICULTY
    if "stats" not in ss:
        ss.stats = {"played": 0, "wins": 0, "losses": 0, "best_score": 0}
    if "leaderboard" not in ss:
        ss.leaderboard = []
    if "confirm_restart" not in ss:
        ss.confirm_restart = False
    if "game" not in ss:
        ss.game = create_game(ss.difficulty)


# =============================================================================
# GAME LOGIC
# =============================================================================


def validate_guess(raw: object, game: dict) -> tuple[int | None, str | None]:
    """Return ``(value, None)`` for a valid guess or ``(None, error_message)``."""
    if raw is None:
        return None, "Kolom tebakan masih kosong. Masukkan sebuah angka."
    if isinstance(raw, bool):
        return None, "Input tidak valid. Masukkan angka bulat."
    try:
        number = float(raw)
    except (TypeError, ValueError):
        return None, "Input tidak valid. Masukkan angka bulat."
    if number != number or number in (float("inf"), float("-inf")):
        return None, "Input tidak valid. Masukkan angka bulat."
    if number != int(number):
        return None, "Gunakan angka bulat, tanpa desimal."
    value = int(number)
    if not game["low"] <= value <= game["high"]:
        return None, f"Angka harus berada di antara {game['low']} dan {game['high']}."
    return value, None


def proximity_label(diff: int, span: int) -> str:
    """Rough 'hot/cold' hint.

    A coarse band is used on purpose: showing the exact difference together with
    the high/low direction would let the player calculate the secret number.
    """
    ratio = diff / span
    if ratio <= 0.02:
        return "🔥 Sangat panas — kamu hampir menemukannya!"
    if ratio <= 0.06:
        return "♨️ Panas — sudah sangat dekat."
    if ratio <= 0.15:
        return "🌤️ Hangat — kamu di jalur yang benar."
    if ratio <= 0.35:
        return "❄️ Dingin — masih cukup jauh."
    return "🧊 Sangat dingin — jauh dari angka rahasia."


def compute_score(difficulty: str, max_attempts: int, attempts_used: int) -> int:
    """Score = multiplier x (100 + 50 x remaining attempts). A loss scores 0."""
    remaining = max_attempts - attempts_used
    multiplier = DIFFICULTIES[difficulty]["multiplier"]
    return multiplier * (BASE_SCORE + BONUS_PER_REMAINING_ATTEMPT * remaining)


def possible_range(game: dict) -> tuple[int, int]:
    """Narrowest range the secret can still be in, derived from earlier hints."""
    low, high = game["low"], game["high"]
    for g in game["guesses"]:
        if g["result"] == "low":
            low = max(low, g["value"] + 1)
        elif g["result"] == "high":
            high = min(high, g["value"] - 1)
    return low, high


def finish_game(game: dict, won: bool) -> None:
    """Close the round and update statistics exactly once."""
    if game["recorded"]:
        return
    stats = st.session_state.stats
    stats["played"] += 1
    if won:
        stats["wins"] += 1
        game["status"] = "won"
        game["score"] = compute_score(game["difficulty"], game["max_attempts"], len(game["guesses"]))
        game["end_message"] = random.choice(WIN_MESSAGES)
        if game["score"] > stats["best_score"]:
            stats["best_score"] = game["score"]
            game["new_record"] = True
        add_to_leaderboard(game)
    else:
        stats["losses"] += 1
        game["status"] = "lost"
        game["score"] = 0
        game["end_message"] = random.choice(LOSE_MESSAGES)
    game["recorded"] = True


def add_to_leaderboard(game: dict) -> None:
    board = st.session_state.leaderboard
    board.append(
        {
            "score": game["score"],
            "difficulty": game["difficulty"],
            "attempts": len(game["guesses"]),
            "max_attempts": game["max_attempts"],
            "time": datetime.now().strftime("%H:%M"),
        }
    )
    board.sort(key=lambda row: row["score"], reverse=True)
    del board[LEADERBOARD_SIZE:]


# =============================================================================
# CALLBACKS (run before the script reruns)
# =============================================================================


def on_difficulty_change() -> None:
    """Changing difficulty always starts a fresh game."""
    st.session_state.game = create_game(st.session_state.difficulty)
    st.session_state.confirm_restart = False
    st.toast(f"Tingkat {st.session_state.difficulty} dipilih. Game baru dimulai!", icon="🎮")


def start_new_game() -> None:
    """Start a new round at the current difficulty (play again / restart)."""
    st.session_state.game = create_game(st.session_state.difficulty)
    st.session_state.confirm_restart = False
    st.toast("Game baru dimulai. Semoga beruntung!", icon="🚀")


def request_restart() -> None:
    """Restart immediately if nothing was guessed yet, otherwise ask for confirmation."""
    if st.session_state.game["guesses"] and st.session_state.game["status"] == "active":
        st.session_state.confirm_restart = True
    else:
        start_new_game()


def cancel_restart() -> None:
    st.session_state.confirm_restart = False


def submit_guess() -> None:
    """Process one guess. Invalid or duplicate guesses never consume an attempt."""
    game = st.session_state.game

    # Fairness guard: no guesses after the game has ended.
    if game["status"] != "active":
        return

    value, error = validate_guess(st.session_state.get(input_key(game)), game)
    if error:
        game["notice"] = {"kind": "error", "title": "Tebakan tidak valid", "detail": error}
        return

    # Duplicate guard: the same number twice is ignored (no attempt used).
    if any(g["value"] == value for g in game["guesses"]):
        game["notice"] = {
            "kind": "warn",
            "title": f"Kamu sudah menebak {value}",
            "detail": "Tebakan yang sama tidak mengurangi percobaan. Coba angka lain!",
        }
        return

    attempt_no = len(game["guesses"]) + 1
    secret = game["secret"]

    if value == secret:
        game["guesses"].append({"attempt": attempt_no, "value": value, "result": "correct"})
        finish_game(game, won=True)
        return

    result = "low" if value < secret else "high"
    game["guesses"].append({"attempt": attempt_no, "value": value, "result": result})

    if attempt_no >= game["max_attempts"]:
        finish_game(game, won=False)
        return

    remaining = game["max_attempts"] - attempt_no
    span = game["high"] - game["low"] + 1
    headline = (
        "Terlalu kecil! Angka rahasia lebih besar."
        if result == "low"
        else "Terlalu besar! Angka rahasia lebih kecil."
    )
    game["notice"] = {
        "kind": "hint",
        "title": ("📈 " if result == "low" else "📉 ") + headline,
        "detail": (
            f"Sisa percobaan: <b>{remaining}</b> &nbsp;·&nbsp; "
            f"{proximity_label(abs(value - secret), span)}"
            f"<small>{random.choice(MOTIVATIONS)}</small>"
        ),
    }


# =============================================================================
# UI SECTIONS
# =============================================================================


def render_header() -> None:
    css_class, label = STATUS_VIEW[st.session_state.game["status"]]
    render_html(
        f"""
        <div class="nh-header">
          <div>
            <div class="nh-logo">🎯 {APP_NAME}</div>
            <div class="nh-tagline">{TAGLINE}</div>
          </div>
          <div class="nh-pill {css_class}"><span class="nh-dot"></span>{label}</div>
        </div>
        """
    )


def render_hero() -> None:
    current = st.session_state.difficulty
    cards = "".join(
        f"""<div class="nh-level {'on' if name == current else ''}">
              <strong>{cfg['icon']} {name}</strong>
              Angka {cfg['low']}–{cfg['high']}, {cfg['max_attempts']} percobaan, skor x{cfg['multiplier']}
            </div>"""
        for name, cfg in DIFFICULTIES.items()
    )
    render_html(
        f"""
        <div class="glass nh-hero">
          <h1>Selamat datang, Pemburu Angka!</h1>
          <p>Komputer menyimpan satu angka rahasia. Tebak angka itu sebelum percobaanmu habis.
          Setelah setiap tebakan yang salah, kamu mendapat petunjuk apakah tebakanmu terlalu
          kecil atau terlalu besar, serta seberapa dekat kamu dengan angka rahasia.</p>
          <p>Menang dengan sisa percobaan lebih banyak untuk skor lebih tinggi.</p>
          <div class="nh-levels">{cards}</div>
        </div>
        """
    )
    st.radio(
        "Pilih tingkat kesulitan (mengubahnya akan memulai game baru)",
        options=list(DIFFICULTIES),
        key="difficulty",
        horizontal=True,
        format_func=lambda name: f"{DIFFICULTIES[name]['icon']} {name}",
        on_change=on_difficulty_change,
    )


def render_attempts(game: dict) -> None:
    used = len(game["guesses"])
    remaining = game["max_attempts"] - used
    pct = max(0, round(remaining / game["max_attempts"] * 100))
    tone = "tone-high" if pct > 50 else "tone-mid" if pct > 25 else "tone-low"
    low, high = possible_range(game)
    render_html(
        f"""
        <div class="glass">
          <div class="nh-row"><span>Sisa percobaan</span><strong>{remaining} / {game['max_attempts']}</strong></div>
          <div class="nh-bar"><div class="nh-bar-fill {tone}" style="width:{pct}%"></div></div>
          <div class="nh-range">Angka rahasia ada di antara <b>{low}</b> dan <b>{high}</b></div>
        </div>
        """
    )


def render_notice(notice: dict) -> None:
    render_html(
        f"""
        <div class="nh-notice nh-{notice['kind']}">
          <div class="nh-notice-title">{notice['title']}</div>
          <div>{notice['detail']}</div>
        </div>
        """
    )


def render_result(game: dict) -> None:
    """Victory / game-over card. The only place the secret number is revealed."""
    used = len(game["guesses"])
    remaining = game["max_attempts"] - used
    if game["status"] == "won":
        record = "<div class='nh-notice-title' style='margin-top:1rem'>🌟 Rekor skor baru!</div>" if game["new_record"] else ""
        render_html(
            f"""
            <div class="glass nh-result win-glow">
              <h2>🏆 KAMU MENANG!</h2>
              <div class="msg">{game['end_message']}</div>
              <div class="nh-secret-label">Angka rahasia</div>
              <div class="nh-secret">{game['secret']}</div>
              <div class="nh-result-grid">
                <div><strong>{used}</strong>percobaan dipakai</div>
                <div><strong>{remaining}</strong>percobaan tersisa</div>
                <div><strong>+{game['score']}</strong>skor</div>
              </div>
              {record}
            </div>
            """
        )
    else:
        render_html(
            f"""
            <div class="glass nh-result lose-glow">
              <h2>💀 GAME OVER</h2>
              <div class="msg">Percobaanmu sudah habis. {game['end_message']}</div>
              <div class="nh-secret-label">Angka rahasianya adalah</div>
              <div class="nh-secret">{game['secret']}</div>
              <div class="nh-result-grid">
                <div><strong>{used}</strong>percobaan dipakai</div>
                <div><strong>0</strong>skor</div>
              </div>
            </div>
            """
        )
    label = "MAIN LAGI" if game["status"] == "won" else "COBA LAGI"
    st.button(label, type="primary", on_click=start_new_game, key="play_again")


def render_guess_form(game: dict) -> None:
    # The form submits on button click or Enter, and fires the callback exactly once.
    with st.form(key=f"guess_form_{game['id']}", clear_on_submit=True):
        st.number_input(
            "Masukkan tebakanmu",
            min_value=game["low"],
            max_value=game["high"],
            value=None,
            step=1,
            format="%d",
            placeholder=f"Ketik angka {game['low']}–{game['high']}",
            key=input_key(game),
        )
        st.form_submit_button("TEBAK ANGKA", type="primary", on_click=submit_guess)

    if st.session_state.confirm_restart:
        render_html(
            """
            <div class="nh-notice nh-warn">
              <div class="nh-notice-title">Mulai ulang game?</div>
              <div>Tebakan dan percobaan saat ini akan dihapus, dan angka rahasia baru dibuat.
              Game yang belum selesai tidak dihitung di statistik.</div>
            </div>
            """
        )
        col_yes, col_no = st.columns(2)
        col_yes.button("YA, MULAI ULANG", on_click=start_new_game, key="restart_yes")
        col_no.button("BATAL", on_click=cancel_restart, key="restart_no")
    else:
        st.button("MULAI ULANG", on_click=request_restart, key="restart")


def render_game() -> None:
    game = st.session_state.game
    render_html('<div class="nh-section">🎮 Arena Permainan</div>')
    render_attempts(game)
    if game["status"] == "active":
        render_notice(game["notice"])
        render_guess_form(game)
    else:
        render_result(game)


def render_stats() -> None:
    stats = st.session_state.stats
    win_rate = f"{stats['wins'] / stats['played'] * 100:.0f}%" if stats["played"] else "0%"
    best = str(stats["best_score"]) if stats["best_score"] else "—"
    items = [
        ("🎲", stats["played"], "Game dimainkan"),
        ("✅", stats["wins"], "Menang"),
        ("❌", stats["losses"], "Kalah"),
        ("📊", win_rate, "Rasio menang"),
        ("⭐", best, "Skor terbaik"),
    ]
    cards = "".join(
        f'<div class="glass nh-stat"><div class="v">{icon} {value}</div><div class="l">{label}</div></div>'
        for icon, value, label in items
    )
    render_html(f'<div class="nh-section">📈 Statistik</div><div class="nh-stats">{cards}</div>')


def render_history() -> None:
    game = st.session_state.game
    render_html('<div class="nh-section">🕘 Riwayat Tebakan</div>')
    if not game["guesses"]:
        render_html('<div class="glass nh-empty">Belum ada tebakan. Mulai dengan angka favoritmu!</div>')
        return
    labels = {
        "low": ("badge-low", "▲ Terlalu kecil"),
        "high": ("badge-high", "▼ Terlalu besar"),
        "correct": ("badge-correct", "✓ Benar!"),
    }
    rows = "".join(
        f"<tr><td>{g['attempt']}</td><td><b>{g['value']}</b></td>"
        f"<td><span class='badge {labels[g['result']][0]}'>{labels[g['result']][1]}</span></td></tr>"
        for g in reversed(game["guesses"])  # newest first
    )
    render_html(
        f"""
        <div class="glass nh-table-wrap">
          <table class="nh-table">
            <thead><tr><th>Percobaan</th><th>Tebakan</th><th>Hasil</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        """
    )


def render_leaderboard() -> None:
    board = st.session_state.leaderboard
    render_html('<div class="nh-section">🏅 Papan Peringkat Sesi Ini</div>')
    if not board:
        render_html('<div class="glass nh-empty">Belum ada kemenangan. Menangkan satu game untuk masuk papan peringkat!</div>')
        return
    medals = ["🥇", "🥈", "🥉"]
    rows = "".join(
        f"<tr><td>{medals[i] if i < 3 else i + 1}</td><td><b>{row['score']}</b></td>"
        f"<td>{row['difficulty']}</td><td>{row['attempts']}/{row['max_attempts']}</td><td>{row['time']}</td></tr>"
        for i, row in enumerate(board)
    )
    render_html(
        f"""
        <div class="glass nh-table-wrap">
          <table class="nh-table">
            <thead><tr><th>#</th><th>Skor</th><th>Level</th><th>Percobaan</th><th>Waktu</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
        """
    )


def render_footer() -> None:
    render_html(
        f"""
        <div class="nh-footer">
          <strong>{APP_NAME}</strong> — {TAGLINE}<br>
          Created with Python &amp; Streamlit.
        </div>
        """
    )


# =============================================================================
# MAIN
# =============================================================================


def main() -> None:
    st.set_page_config(page_title=f"{APP_NAME} — Game Tebak Angka", page_icon="🎯", layout="centered")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    init_state()

    render_header()
    render_hero()
    render_game()
    render_stats()
    render_history()
    render_leaderboard()
    render_footer()


if __name__ == "__main__":
    main()
