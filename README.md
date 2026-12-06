<div align="center">

<img src="docs/branding/banner.jpg" alt="FM27 Intelligence — Tactics, Best XI, Scouting & Save Ideas for Football Manager 27" width="100%">

### Stop guessing who should play — or who to sign. See the numbers.

The free, offline Windows desktop companion for **Football Manager 27** that reads your `.fm` save directly and turns your squad and database into clear, actionable answers: your provably optimal Best XI, the real weak spots in your tactic, the exact signings that upgrade each position, and your next great managerial save idea.

[![Download for Windows](https://img.shields.io/badge/%E2%AC%87%20Download%20for%20Windows-Free%20%28x64%29-10b981?style=for-the-badge)](https://github.com/Racarii/FM-Intelligence/releases/latest)

[![Latest Release](https://img.shields.io/github/v/release/Racarii/FM-Intelligence?label=release&color=10b981)](https://github.com/Racarii/FM-Intelligence/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Racarii/FM-Intelligence/total?label=downloads&color=0ea5e9)](https://github.com/Racarii/FM-Intelligence/releases)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-3b82f6)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011%20x64-0078d4)
![Football Manager 27](https://img.shields.io/badge/Football%20Manager-27-6366f1)
![Languages](https://img.shields.io/badge/UI-RU%20%7C%20EN-8b5cf6)

**🇬🇧 English** · [🇷🇺 Русский](README.ru.md)

[Why you'll want it](#-why-youll-want-it) ·
[Feature tour](#-feature-tour) ·
[How the rating works](#-how-the-rating-works) ·
[Quick start](#-get-started-in-2-minutes) ·
[Credits](#-research-sources--credits)

</div>

---

## 🔥 Why you'll want it

You know how FM feels: 60 players across your squads, tens of thousands of players in the database, and the game's star ratings call half of them *"3½ stars"*. Who is **actually** your strongest player in an In-Possession / Out-of-Possession role? Which position is quietly dragging your starting XI down? Did you spend €40M on a player who doesn't even meet the role's key mental thresholds?

**FM27 Intelligence** replaces guesswork with **empirical FM27 match-engine math** — reading your `.fm` save file directly, with zero manual CSV/HTML exports.

| Problem you face in FM27 | How FM27 Intelligence solves it |
|---|---|
| *"Star ratings lie — who actually fits this exact role?"* | Computes an objective **0–100 role-fit rating** and **`+GD` impact** across **3 live-switchable FM27 empirical models** (Hybrid, DWRS FM27, harvestgreen22 Universal). |
| *"What is my mathematically strongest XI?"* | Solves the **provably optimal Best XI** using the Hungarian algorithm — for strict natural positions or realistic adjacent retraining — plus lets you click `⇄` on any pitch card to test swaps with live Rating & `+GD` deltas. |
| *"Which position needs an upgrade, and who can I actually sign?"* | Click any position on your tactical pitch to browse all matching players or switch straight to **Top Upgrades** for that exact slot — filtered by **Transfer Score, realistic interest, budget affordability, league registration rules, and role criteria guardrails**. |
| *"Is this youngster worth developing or just fools' gold?"* | Full **FM27 Player Profile** with octagon radar comparison, consolidated pre-save + in-save career stats, hidden mentality/consistency indicators, and **Peak Development Projection**. |
| *"My save feels stale — which club should I manage next?"* | **Save Ideas** scans your live save world for fresh storylines: **Open Vacancies** vs **Managers Under Pressure**, financial crises, relegation rescues, fallen giants, and 100% live club trophy histories. |

**Built to stay fast, safe, and respectful of your PC:**

- 🆓 **Free & Open Source (GPL-3.0):** No ads, no accounts, no paywalls.
- 🔌 **100% Offline:** Never sends your save or data anywhere — everything runs locally on your machine.
- 🛡️ **Strictly Read-Only:** Reads `.fm` save files directly without ever modifying or touching them.
- ⚡ **Lightweight Native Windows App:** Uses Windows' built-in **Edge WebView2** (no bloated Electron/Chromium bundle — **~17 MB installer**, ~580 MB RAM on full multi-league saves, **0% idle CPU**).
- 🌍 **Instant Bilingual UI (`RU | EN`):** Switch between Russian and English anytime — including the exact FM27 English alphabetical Player Card layout.

---

## 🎬 Feature Tour

### ⚽ Tactics & Live Save XI
Reads your current starting XI and tactical setup straight from the save onto an interactive **Hybrid / In-Possession / Out-of-Possession** pitch, showing tactical unit interactions and key team attributes at a glance.

### 🏆 Provably Optimal Best XI & Interactive Pitch Swapper
Instead of greedy position-by-position guesses, FM27 Intelligence runs the **Hungarian assignment algorithm** across your squad to find the mathematically highest-rated XI for your formation and roles.
- Toggle between **strict natural positions** and **realistic adjacent retraining**.
- Click **`⇄`** on any player card right on the pitch to compare alternative squad options and immediately see the **Rating** and **`+GD`** delta for the whole XI.

### 🔎 Scouting & Slot-Focused Top Upgrades
Click any position on the pitch to scout the entire database for that exact role — then toggle seamlessly between:
- **All Candidates:** Full filterable table (price, wage, budget, age, pace/jumping thresholds, contract expiry, HGN/HGC registration rules, realistic interest, role criteria compliance, CSV export).
- **Top Upgrades:** Curated high-impact signings ranked specifically for the **clicked pitch position**, highlighting exact **`+GD` gain** over your current starter and flagging mandatory role criteria gaps.

### 🃏 FM27 Player Profile, Radar & Peak Projection
Click any player anywhere in the app to inspect:
- Authentic **FM27 attribute card** (switching cleanly between Russian layout and exact FM27 English alphabetical **Technical + Set Pieces / Mental / Physical** layout with official color tiers).
- **Octagon Radar** comparing the player directly against your current starter or target benchmark.
- **Consolidated Club Career History** combining pre-save history with live in-save seasons.
- **Peak Projection** estimating how young prospects project once developed.

### 💡 Save Ideas & Live Managerial Job Market
Looking for a new club mid-save? The Save Ideas engine analyzes every club in your loaded `.fm` file to surface:
- Separate **Open Vacancies** and **Managers Under Pressure** sub-tabs.
- **Fallen Giants**, **Financial Crises**, **Relegation Rescues**, and underperforming squads — complete with 100% dynamically parsed club trophy cabinets.

---

## 🧠 How the Rating Works

No black box: FM27 Intelligence lets you switch live between **three transparent, community-researched FM27 weight models** (and inspect every weight right inside the in-app **Help & Weights** tab):

| Model | Best for | Core Formula |
|---|---|---|
| **Hybrid (Trinity + harvestgreen22)** *(Default)* | Balanced squad building & role authenticity | FM27 4-knot isotonic attribute curves (`1 / 6 / 12 / 18`) combined with detailed role weights and mandatory role criteria guardrails. |
| **DWRS FM27 (ElectroHugin)** | Pure role-adjusted match-engine output | Outfield: **67%** visible FM27 isotonic curves (`×1.5` Key / `×1.2` Preferred) + **33%** role share. Goalkeepers: **80%** empirical FM27 goals-prevented weights + **20%** role differentiators. |
| **harvestgreen22 #78219 (Universal)** | Pure physical/mental match-engine meta | Universal FM27 match-engine hierarchy driven by Pace, Acceleration, Jumping Reach, Agility, Anticipation, Balance, Concentration, and Finishing. |

<details>
<summary><b>📐 Inside the FM27 curves & Goalkeeper empirical model</b></summary>

<br>

- **4-Knot Isotonic FM27 Curves (`1 / 6 / 12 / 18`):** Rather than assuming every +1 attribute point is linear, attributes follow empirical FM27 diminishing/accelerating curves calibrated from `harvestgreen22` match-engine testing (`Sortitoutsi #78219`).
- **Role Priority Multipliers (DWRS):** In the DWRS FM27 model, attributes marked **Key** for a role are multiplied by `×1.5` and **Preferred** attributes by `×1.2`, while **33%** of the final score comes directly from role-defining skills so a Ball-Playing Defender is never scored identically to a Poacher.
- **Empirical FM27 Goalkeeper Weights:** Calibrated from ElectroHugin's FM27 goals-prevented (`xGP/90`) research — prioritizing **Reflexes**, **Anticipation**, **Handling**, and **Positioning** at the top, while setting erratic tendencies (**Eccentricity**, **Punching**, **Rushing Out**) to `0%` base weight so reliable shot-stoppers aren't penalized or artificially inflated.
- **Normalised 0–100 Scale & `+GD`:** Every player-role pair is scored on a comparable `0–100` scale alongside an estimated **`+GD`** delta showing how much a signing or swap improves your team relative to the current starter.

</details>

---

## 🚀 Get Started in 2 Minutes

### Option 1 — Windows Installer (Recommended)
1. Download **`FM27-Intelligence-x.y.z-Windows-x64-Setup.exe`** from the [Releases](https://github.com/Racarii/FM-Intelligence/releases/latest) page.
2. Run the installer (supports English & Russian; uses Windows' built-in Edge WebView2).
   > *Note: The release binary is currently unsigned, so Windows SmartScreen may prompt on first run — click **More info → Run anyway**.*
3. Launch **FM27 Intelligence** from the Start Menu or Desktop and select your `.fm` save file.

### Option 2 — Portable ZIP
Download **`FM27-Intelligence-x.y.z-Windows-x64-Portable.zip`**, extract anywhere, and run **`FM27Intelligence.exe`**.

> Your personal data (shortlist, custom roles, custom tactics) is stored in `%LOCALAPPDATA%\FM27Intelligence` and automatically preserved across updates.

---

<details>
<summary><b>🛠️ For Developers: Run from Source & Build Installer</b></summary>

<br>

**Requirements:** Windows 10/11 (x64), Python 3.11–3.13, and [Inno Setup 6](https://jrsoftware.org/isinfo.php) (only needed to compile the `.exe` installer).

```powershell
# 1. Create virtual environment and install dependencies
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-build.txt

# 2. Run as local web server (dev mode)
.\.venv\Scripts\python run.py

# 3. Run as native Windows WebView2 desktop app
.\.venv\Scripts\python desktop_app.py

# 4. Build standalone .exe, Portable ZIP, and Inno Setup installer
.\scripts\build_windows.ps1
```

| Path | Purpose |
|---|---|
| `backend/` | FastAPI server, `.fm` save parser (`fmsave`), Hungarian Best XI optimizer, scoring & weight models, Save Ideas engine |
| `frontend/` | Zero-framework dark-mode UI (vanilla HTML/CSS/JS) with instant `RU \| EN` i18n |
| `desktop_app.py` | Native Edge WebView2 window wrapper (`pywebview`) with clean lifecycle & port management |
| `installer/setup.iss` | Bilingual Inno Setup 6 installer script |
| `.github/workflows/release.yml` | Automated Windows build & GitHub Release pipeline on `v*` tags |

</details>

---

## 🙏 Research Sources & Credits

FM27 Intelligence builds directly on the analytical work of the Football Manager community:

- **harvestgreen22** — [FM27 Attribute Test, Tactical Understanding & Training System (Sortitoutsi #78219)](https://sortitoutsi.net/content/78219/fm27-attribute-test-tactical-understanding-training-system-preset-tactics-ai-reverse-engineering-engine-for-test)
- **ElectroHugin** — [FM-Player-Analyzer (DWRS FM27 curves, 67/33 role share & FM27 GK goals-prevented analysis)](https://github.com/ElectroHugin/FM-Player-Analyzer/tree/main#-how-the-rating-works-dwrs)
- **u/florin133** — [A Not So Short Guide to Meta Player Attributes (Reddit)](https://www.reddit.com/r/footballmanagergames/comments/16fuksi/a_not_so_short_guide_to_meta_player_attributes/)
- **Video Breakdown** — [FM Attribute Weights Analysis (YouTube)](https://www.youtube.com/watch?v=BipeHsvOw2M)

Found a bug or have a feature idea? [Open an issue](https://github.com/Racarii/FM-Intelligence/issues) — and if FM27 Intelligence helps your save, a ⭐ on GitHub is always appreciated!

---

## 📄 License & Disclaimer

Licensed under the **GNU General Public License v3.0 (GPL-3.0)** — see [LICENSE](LICENSE).

This is an unofficial, open-source companion tool and is not endorsed by or affiliated with Sports Interactive or SEGA. *Football Manager* and Sports Interactive are trademarks of Sports Interactive Limited; SEGA is a trademark of SEGA Corporation. All in-game data belongs to its respective owners.
