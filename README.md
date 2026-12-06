# FM27 Intelligence

**Offline Tactical Analyzer, Best XI Optimizer, Scouting Suite & Save Ideas Engine for Football Manager 27.**

Reads your `.fm` save files directly in read-only mode (never modifies saves, works 100% offline, native Windows 10/11 desktop app using built-in Edge WebView2).

---

## Features

- **Tactics & Live Save XI:** Displays your actual starting XI from the save on an interactive hybrid In-Possession / Out-of-Possession pitch, tactical unit interactions, and key team attributes.
- **Best XI & Interactive Pitch Swapper:** Calculates the optimal XI (Hungarian algorithm) for strict positions or realistic adjacent retraining. Click `⇄` on any player card on the pitch to swap in another squad player and see Rating & `+GD` deltas live.
- **Scouting & Top Upgrades:** Click any position on the tactical pitch to scout all matching candidates or jump directly to curated Top Upgrades for that exact slot, complete with Transfer Score, realistic interest, budget affordability, league registration checks, and role criteria guardrails.
- **FM27 Player Profile & Peak Projection:** Native FM27 attribute card (switching between RU and exact FM27 EN alphabetical layout), octagon radar comparison, consolidated club career history (pre-save + in-save), and optional peak development projection.
- **Three Empirical Weight Models (switchable live):**
  - **Hybrid (Trinity + harvestgreen22):** FM27 isotonic 4-knot curves (`1 / 6 / 12 / 18`) combined with detailed role weights.
  - **DWRS FM27 (ElectroHugin):** Exact Dynamic Weighted Role Score - `67%` visible harvestgreen22 curves (`×1.5` Key / `×1.2` Pref) + `33%` role share; for goalkeepers - `80%` empirical FM27 goals-prevented weights + `20%` role differentiators.
  - **harvestgreen22 #78219 (Universal):** Universal FM27 match-engine physical & mental hierarchy.
- **Save Ideas:** Scans your live save for compelling managerial challenges - open vacancies and managers under pressure in separate sub-tabs, financial crises, relegation rescues, fallen giants, and 100% dynamic club trophy history parsed directly from the save.
- **Bilingual UI (`RU | EN`):** Instant top-right language switcher translating all tabs, position & role abbreviations, dynamic tactical/career/job-market analyses, and the FM27 Player Card layout.

---

## Installation (Windows 10 / 11 x64)

1. Download **`FM27-Intelligence-x.y.z-Windows-x64-Setup.exe`** (or the Portable `.zip`) from the [Releases](https://github.com/Racarii/FM-Intelligence/releases) page.
2. Run the installer (uses Windows' built-in Edge WebView2 - no bundled Chromium).
3. Launch **FM27 Intelligence** from Start Menu or Desktop.

User data (shortlist, custom roles, custom tactics) is stored in `%LOCALAPPDATA%\FM27Intelligence` and preserved across updates.

---

## Running from Source / Building Installer

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-build.txt

# Run as web server (dev mode):
.\.venv\Scripts\python run.py

# Run as native desktop window:
.\.venv\Scripts\python desktop_app.py

# Build Windows .exe, Portable ZIP, and Inno Setup installer:
.\scripts\build_windows.ps1
```

---

## Research Sources & Credits

- **harvestgreen22** - [FM27 Attribute Test, Tactical Understanding & Training System (Sortitoutsi #78219)](https://sortitoutsi.net/content/78219/fm27-attribute-test-tactical-understanding-training-system-preset-tactics-ai-reverse-engineering-engine-for-test)
- **ElectroHugin** - [FM-Player-Analyzer (DWRS FM27 curves, 67/33 role share & FM27 GK goals-prevented analysis)](https://github.com/ElectroHugin/FM-Player-Analyzer/tree/main#-how-the-rating-works-dwrs)
- **u/florin133** - [A Not So Short Guide to Meta Player Attributes (Reddit)](https://www.reddit.com/r/footballmanagergames/comments/16fuksi/a_not_so_short_guide_to_meta_player_attributes/)
- **Video Breakdown** - [FM Attribute Weights Analysis (YouTube)](https://www.youtube.com/watch?v=BipeHsvOw2M)

---

## License

Licensed under the **GNU General Public License v3.0 (GPL-3.0)** - see [LICENSE](LICENSE).

This is an unofficial, open-source companion tool and is not affiliated with Sports Interactive or SEGA.
