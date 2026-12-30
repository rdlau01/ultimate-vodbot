# Smash Ultimate Automated Clipper

An automated Python pipeline that downloads, filters, transcribes, and slices *Super Smash Bros. Ultimate* tournament VODs from YouTube into highlight clips using `yt-dlp`, `faster-whisper`, and `ffmpeg`.

Designed to cut through large tournament playlists by combining tiered view-count filters, a pro-player override roster, spam-filtered comment timestamp mining, local audio transcription, descriptive output naming, and a JSON clip manifest.

## Features

* **Tiered Tournament View Filters (`L`–`P`):** Preview how many videos qualify before downloading anything, from local sets (500+ views) up to historic supermajors (50k+ views).
* **Pro Player Override Ruleset (`pro_players.json`):** Automatically rescues sets featuring **2 or more pro players** in the title (such as early pools or upsets), bypassing the view-count threshold.
* **Spam-Filtered Comment Mining:** Scans YouTube comment metadata for community timestamps and filters out raw timestamp-only spam by requiring accompanying explanatory text.
* **Three Processing Modes:** Choose between comments-only speed or local CPU Whisper transcription (`tiny.en` or `base`).
* **CLI Flags & Interactive Prompts:** Run hands-free with `--url`, `--mode`, `--tier`, and `--yes`, or omit flags for guided interactive prompts.
* **Duplicate Tracking (`processed_history.json`):** Tracks previously processed video IDs with options to skip, rescan, ignore all cached, or accept all cached videos.
* **Descriptive Clip Naming & Manifest:** Merges overlapping intervals, slices MP4s via FFmpeg (`libx264`, `ultrafast`, `crf 18`), names files using match/timestamp/ID slugs, and writes metadata to `clips/clips_manifest.json`.

## Prerequisites

* **Python 3.10+**
* **yt-dlp** (available in your environment or system `PATH`)
* **FFmpeg** (available in your system `PATH`)

## Setup

1. Clone the repository:
```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```


2. Create and activate a virtual environment:
* **Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```


* **macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```




3. Install Python dependencies:
```bash
pip install faster-whisper tqdm yt-dlp
```


*(Or `pip install -r requirements.txt` for ease.)*

## Usage

### Interactive Mode

```powershell
python process_smash.py
```

### Hands-Free CLI Mode

```powershell
python process_smash.py --url "https://www.youtube.com/playlist?list=..." --mode balanced --tier B --yes
```

* `--url`: YouTube video ID or playlist URL.
* `--mode`: `1` / `comments_only`, `2` / `balanced`, or `3` / `deep_scan`.
* `--tier`: `L`, `C`, `B`, `A`, `S`, or `P`.
* `--yes`: Auto-confirms the tier preview and auto-accepts cached videos.

### Processing Modes

| Option / Flag | Mode | Description |
| --- | --- | --- |
| `1` / `comments_only` | Fastest (Comments Only) | Skips AI transcription; uses verified community comment timestamps only. |
| `2` / `balanced` | Balanced (Mix of Both) | Comment timestamps plus fast `tiny.en` Whisper model (default). |
| `3` / `deep_scan` | Slower (Deep Scan) | Comment timestamps plus thorough `base` Whisper model. |

### Tournament Scale Tiers

| Key | Tier | Minimum Views |
| --- | --- | --- |
| `L` | Locals / Unranked | 500 |
| `C` | C-Tier | 1,000 |
| `B` | B-Tier (default) | 3,000 |
| `A` | A-Tier / Majors | 7,000 |
| `S` | S-Tier / Supermajors | 20,000 |
| `P` | Historic Supermajor | 50,000 |

Before downloading begins, the preview reports how many videos met the view threshold versus how many were explicitly pulled by the pro-player ruleset.

## Customizing the Pro Player Roster

Edit `pro_players.json` next to `process_smash.py` with a JSON array of player tags (case-insensitive matching):

```json
[
    "mkleo",
    "sparg0",
    "acola",
    "sonix",
    "shuton",
    "miya",
    "light",
    "glutonny",
    "tweek",
    "dabuz"
]
```

If `pro_players.json` is missing, the script creates a starter template on startup.

## Output & Local Files

* Exported clips are written to `clips/` as `<match_slug>_<timestamp>_<video_id>.mp4` (with duplicate-suffix protection).
* Clip metadata—including source URL, title, window, offset into the clip, trigger keyword/quote, and render timestamp—is recorded in `clips/clips_manifest.json`.
* `venv/`, `clips/`, downloaded source VODs, `.info.json` files, and `processed_history.json` are excluded via `.gitignore`.

## License

See the [LICENSE](https://www.google.com/search?q=LICENSE) file for details.