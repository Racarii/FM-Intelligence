<div align="center">

<img src="docs/branding/banner.jpg" alt="FM27 Intelligence" width="100%">

[![Download for Windows](https://img.shields.io/badge/Download%20for%20Windows-x64%20Installer-10b981?style=for-the-badge)](https://github.com/Racarii/FM-Intelligence/releases/latest)

[![Latest Release](https://img.shields.io/github/v/release/Racarii/FM-Intelligence?label=release&color=10b981)](https://github.com/Racarii/FM-Intelligence/releases/latest)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-3b82f6)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011%20x64-0078d4)
![Football Manager 27](https://img.shields.io/badge/Football%20Manager-27-6366f1)
![UI](https://img.shields.io/badge/UI-RU%20%7C%20EN-8b5cf6)

**English** · [Русский](README.ru.md)

[What Problems It Solves](#what-problems-it-solves) ·
[Features](#features) ·
[How Ratings Work](#how-ratings-work) ·
[Installation](#installation-windows-10--11-x64) ·
[Credits](#research-sources--credits)

</div>

---

## What Problems It Solves

**FM27 Intelligence** reads your `.fm` save directly in read-only mode (100% offline, native Windows desktop app built on Edge WebView2) and addresses the everyday blind spots of squad building in Football Manager 27:

- **In-game star ratings obscure real match impact.** Coach stars shift with squad reputation and hide how strongly the FM27 match engine rewards specific physical, mental, and role attributes. FM27 Intelligence rates every player across three transparent, switchable empirical models and quantifies the expected `+GD` impact of each slot.
- **Lineup selection across In-Possession and Out-of-Possession roles is error-prone.** Balancing dual-phase roles and positional retraining by hand easily leaves rating points on the bench. The built-in Hungarian optimizer finds the strongest XI automatically and lets you test live swaps right on the pitch.
- **Scouting thousands of players wastes transfer windows.** Raw attribute filters miss transfer feasibility, wage structure, home-grown quotas, and role-critical thresholds. Clicking any slot on the pitch narrows the database to realistic candidates and curated Top Upgrades for that exact position.
- **Evaluating youth upside and hidden traits takes too many clicks.** Comparing current output, hidden consistency/mentality traits, club career history, and projected peak development is consolidated into a single FM27 Player Profile with an octagon radar.
- **Long-term saves lose momentum between clubs.** Scanning dozens of leagues manually for realistic managerial challenges is tedious; Save Ideas surfaces open vacancies, under-pressure managers, financial rescues, and fallen giants directly from your live save world.

---

## Features

- **Tactics & Live Save XI:** Displays your actual starting XI from the save on an interactive hybrid In-Possession / Out-of-Possession pitch, tactical unit interactions, and key team attributes.
- **Best XI & Interactive Pitch Swapper:** Calculates the optimal XI (Hungarian algorithm) for strict positions or realistic adjacent retraining. Click `⇄` on any player card on the pitch to swap in another squad player and see Rating & `+GD` deltas live.
- **Scouting & Top Upgrades:** Click any position on the tactical pitch to scout all matching candidates or jump directly to curated Top Upgrades for that exact slot, complete with Transfer Score, realistic interest, budget affordability, league registration checks, and role criteria guardrails.
- **FM27 Player Profile & Peak Projection:** Native FM27 attribute card (switching between RU and exact FM27 EN alphabetical layout), octagon radar comparison, consolidated club career history (pre-save + in-save), and optional peak development projection.
- **Save Ideas:** Scans your live save for compelling managerial challenges - open vacancies and managers under pressure in separate sub-tabs, financial crises, relegation rescues, fallen giants, and 100% dynamic club trophy history parsed directly from the save.
- **Bilingual UI (`RU | EN`):** Instant top-right language switcher translating all tabs, position & role abbreviations, dynamic tactical/career/job-market analyses, and the FM27 Player Card layout.

---

## How Ratings Work

Switch live between three transparent FM27 empirical weight models at any time (full attribute weights are inspectable inside the in-app **Help & Weights** tab):

- **Hybrid (Trinity + harvestgreen22):** FM27 isotonic 4-knot curves (`1 / 6 / 12 / 18`) combined with detailed role weights and mandatory role criteria checks.
- **DWRS FM27 (ElectroHugin):** Dynamic Weighted Role Score - `67%` visible harvestgreen22 curves (`×1.5` Key / `×1.2` Preferred) + `33%` role share; for goalkeepers - `80%` empirical FM27 goals-prevented weights (`Reflexes`, `Anticipation`, `Handling`, `Positioning` leading; `Eccentricity`, `Punching`, `Rushing Out` at `0%`) + `20%` role differentiators.
- **harvestgreen22 #78219 (Universal):** Universal FM27 match-engine physical and mental attribute hierarchy.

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
- **squirrel_plays** - [FM Attribute Weights Analysis (YouTube)](https://www.youtube.com/watch?v=BipeHsvOw2M)

---

## License

Licensed under the **GNU General Public License v3.0 (GPL-3.0)** - see [LICENSE](LICENSE).

This is an unofficial, open-source companion tool and is not affiliated with Sports Interactive or SEGA.
