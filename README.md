# Smash Ultimate Automated Clipper

An automated Python pipeline that downloads, filters, transcribes, and slices *Super Smash Bros. Ultimate* tournament VODs from YouTube into highlight clips using `yt-dlp`, `faster-whisper`, and `ffmpeg`.

It was designed to cut through large tournament playlists by combining a tiered view-count filtering, a customizable pro-player override roster, spam-filtered comment timestamp mining, and local CPU-based audio transcription.

## Features

* **Tiered Tournament View Filters (`L`–`P`):** Preview how many videos in a playlist qualify before downloading anything, from local sets (500+ views) up to historic supermajors (50k+ views).


* **Pro Player Override Ruleset (`pro_players.json`):** Automatically rescues sets featuring **2 or more pro players** in the title (such as early pools or upsets), bypassing the view-count threshold.


* **Spam-Filtered Comment Mining:** Scans YouTube comment metadata for community timestamps and filters out raw timestamp-only spam by requiring at least 3 characters of accompanying explanatory text.


* **Three Processing Modes:** Choose between comments-only speed or local CPU Whisper transcription (`tiny.en` or `base`).


* **Duplicate Tracking (`processed_history.json`):** Remembers previously processed video IDs and prompts you to skip, rescan, ignore all cached, or accept all cached videos.


* **Smart Clip Merging:** Merges overlapping highlight intervals and slices clean MP4 clips via FFmpeg (`libx264`, `ultrafast`, `crf 18`).



## Prerequisites

* **Python 3.10+**
* **yt-dlp** (installed in your environment or available in your system `PATH`)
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


*(You can also run `pip install -r requirements.txt`.)*

## Usage

Run the script from the project root with your virtual environment activated:

```powershell
python process_smash.py
```

The interactive prompt walks you through three steps:

1. **YouTube URL or Video ID:** Paste a YouTube video ID or a full tournament playlist URL.
2. **Processing Mode:** Choose whichever filter suits you best
3. **Tournament Scale / View Threshold:** Choose whichever filter suits you best

### Processing Modes

| Option | Mode | Description |
| :--- | :--- | :--- |
| `[1]` | Fastest (Comments Only) | Skips AI transcription; uses verified community comment timestamps only. |
| `[2]` | Balanced (Mix of Both) | Comment timestamps plus fast `tiny.en` Whisper model (default). |
| `[3]` | Slower (Deep Scan) | Comment timestamps plus thorough `base` Whisper model for max accuracy. |

### Tournament Scale Tiers

| Key | Tier | Minimum Views |
| :--- | :--- | :--- |
| `[L]` | Locals / Unranked | 500 |
| `[C]` | C-Tier | 1,000 |
| `[B]` | B-Tier (default) | 3,000 |
| `[A]` | A-Tier / Majors | 7,000 |
| `[S]` | S-Tier / Supermajors | 20,000 |
| `[P]` | Historic Supermajor | 50,000 |

Before downloading begins, the preview reports how many videos met the view threshold versus how many were explicitly pulled via the **Pro Player ruleset**.

## Customizing the Pro Player Roster

Edit `pro_players.json` (in the same directory as `process_smash.py`) with a JSON array of player tags using case-insensitive matching:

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

If `pro_players.json` is missing, the script automatically generates a starter template on startup.

## Output & Local Files

* Exported highlight clips are saved to `./clips/` as `short_1.mp4`, `short_2.mp4`, etc..


* For each clip, the console logs the source file, trigger keyword or comment quote, clip window, and the exact second offset where the highlighted moment occurs.


* `venv/`, `clips/`, downloaded source VODs (`match_video_*`), `.info.json` metadata files, and `processed_history.json` (and `.bak` backups) are excluded via `.gitignore`.



## License

See the [LICENSE](https://www.google.com/search?q=LICENSE) file for details.

---