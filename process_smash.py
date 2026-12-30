import os
import re
import json
import subprocess
import time
from faster_whisper import WhisperModel
from tqdm import tqdm

HISTORY_FILE = "processed_history.json"
PRO_PLAYERS_FILE = "pro_players.json"

def load_pro_players():
    """Loads pro players from an external JSON file with fallback defaults."""
    default_players = ["mkleo", "sparg0", "acola", "sonix", "shuton", "miya", "light", "glutonny", "tweek", "dabuz"]
    if os.path.exists(PRO_PLAYERS_FILE):
        try:
            with open(PRO_PLAYERS_FILE, "r", encoding="utf-8") as f:
                players = json.load(f)
                if isinstance(players, list):
                    print(f"-> [Config] Loaded {len(players)} pro players from '{PRO_PLAYERS_FILE}'.")
                    return [p.lower().strip() for p in players if isinstance(p, str)]
        except Exception as e:
            print(f"\n[Warning] Could not read '{PRO_PLAYERS_FILE}': {e}. Using default list.")
    else:
        try:
            with open(PRO_PLAYERS_FILE, "w", encoding="utf-8") as f:
                json.dump(default_players, f, indent=4)
            print(f"-> [Config] Created template file '{PRO_PLAYERS_FILE}' with default players.")
        except Exception:
            pass
    return [p.lower() for p in default_players]

# Load pro players dynamically on script startup
PRO_PLAYERS = load_pro_players()

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    return set()
                return set(json.loads(content))
        except json.JSONDecodeError as e:
            print(f"\n[Warning] Your '{HISTORY_FILE}' had a formatting error: {e}")
            print("Backing up corrupted history and starting fresh to prevent crashes.")
            try:
                os.rename(HISTORY_FILE, HISTORY_FILE + ".bak")
            except Exception:
                pass
            return set()
        except Exception:
            return set()
    return set()

def save_history(history_set):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(list(history_set), f, indent=4)
    except Exception as e:
        print(f"[Warning] Could not save history file: {e}")

def normalize_input_url(user_input):
    user_input = user_input.strip()
    if re.match(r'^[a-zA-Z0-9_-]{11}$', user_input):
        return f"https://www.youtube.com/watch?v={user_input}"
    return user_input

def get_processing_mode():
    print("\n==================================================")
    print(" STEP 1: SELECT PROCESSING SPEED & AI DEPTH")
    print("==================================================")
    print("  [1] Fastest (Comments Only) - Skips AI transcription entirely. Relies strictly on community comment timestamps.")
    print("  [2] Balanced (Mix of Both)  - Community comments + Fast tiny.en Whisper AI (Recommended)")
    print("  [3] Slower (Deep Scan)      - Community comments + Thorough base Whisper AI (Maximum keyword accuracy)")
    
    while True:
        choice = input("Enter mode option [1/2/3] (Press Enter for #2): ").strip()
        if not choice:
            print("-> Defaulting to [2] Balanced (Mix of Both).")
            return "balanced"
        if choice == '1':
            print("-> Selected Mode: Fastest (Comments Only)")
            return "comments_only"
        elif choice == '2':
            print("-> Selected Mode: Balanced (Mix of Both)")
            return "balanced"
        elif choice == '3':
            print("-> Selected Mode: Slower (Deep Scan)")
            return "deep_scan"
        print("Invalid choice. Please enter 1, 2, or 3.")

def preview_and_confirm_threshold(raw_input):
    url = normalize_input_url(raw_input)
    
    print("\n==================================================")
    print(" STEP 2: FETCHING PLAYLIST METADATA & PREVIEWING")
    print("==================================================")
    print(f"Target URL: {url}")
    print("Connecting to YouTube via yt-dlp to extract playlist structure...")
    
    try:
        flat_cmd = ["yt-dlp", "--flat-playlist", "--print", "%(id)s|%(view_count)s|%(title)s", url]
        result = subprocess.run(flat_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    except Exception as e:
        print(f"[Error] Could not fetch playlist metadata: {e}")
        return 3000, []
        
    video_data = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("|", 2)
        vid = parts[0]
        views_str = parts[1] if len(parts) > 1 else "0"
        title = parts[2] if len(parts) > 2 else "Untitled Match"
        
        try:
            views = int(views_str)
        except ValueError:
            views = 0
            
        video_data.append((vid, views, title))
        
    total_videos = len(video_data)
    if total_videos == 0:
        print("[Error] No videos found in this URL/playlist.")
        return 3000, []

    print(f"-> Successfully indexed {total_videos} video(s) from the playlist.")

    thresholds = {
        'L':  (500,   "Locals / Unranked (500+ views)"),
        'C':  (1000,  "C-Tier (1k+ views)"),
        'B':  (3000,  "B-Tier (3k+ views) [Default]"),
        'A':  (7000,  "A-Tier / Majors (7k+ views)"),
        'S':  (20000, "S-Tier / Supermajors (20k+ views)"),
        'P':  (50000, "Historic Supermajor (50k+ views)")
    }
    
    while True:
        print("\n--------------------------------------------------")
        print(" SELECT TOURNAMENT SCALE / VIEW COUNT FILTER")
        print("--------------------------------------------------")
        print("  [L]  Locals / Unranked    - 500 views")
        print("  [C]  C-Tier               - 1k views")
        print("  [B]  B-Tier               - 3k views (Default)")
        print("  [A]  A-Tier / Majors      - 7k views")
        print("  [S]  S-Tier / Supermajors - 20k views")
        print("  [P]  Historic Supermajor  - 50k views")
        
        choice = input("Enter tournament scale option [L/C/B/A/S/P] (Press Enter for B): ").strip().upper()
        if not choice:
            choice = 'B'
            
        if choice in thresholds:
            limit, name = thresholds[choice]
            
            view_qualified_count = 0
            pro_override_count = 0
            
            for vid, views, title in video_data:
                title_lower = title.lower()
                pro_matches = sum(1 for player in PRO_PLAYERS if player in title_lower)
                
                meets_views = views >= limit
                meets_pro = pro_matches >= 2
                
                if meets_views or meets_pro:
                    if not meets_views and meets_pro:
                        pro_override_count += 1
                    else:
                        view_qualified_count += 1
            
            total_qualified = view_qualified_count + pro_override_count
            
            print(f"\n[Preview Results for {name}]")
            print(f"  • Total playlist videos scanned: {total_videos}")
            print(f"  • Qualified videos to process:   {total_qualified} out of {total_videos}")
            print(f"    - Met view threshold ({limit:,}+ views): {view_qualified_count}")
            print(f"    - Rescued by Pro Player ruleset (2+ pros): {pro_override_count}")
            
            confirm = input(f"\nConfirm using this tier and begin processing? [Y]es / [N]o to reselect: ").strip().upper()
            if confirm in ['Y', '']:
                print(f"-> Threshold locked: {limit:,} views. Proceeding to pipeline...")
                return limit, video_data
            else:
                print("\nLet's re-select your tournament scale.")
        else:
            print("Invalid choice. Please enter L, C, B, A, S, or P.")

def process_playlist(video_data, min_views_threshold):
    print("\n==================================================")
    print(" STEP 3: FILTERING, LEDGER CHECK & QUEUE SETUP")
    print("==================================================")
    
    cleaned_count = 0
    for f in os.listdir("."):
        if f.startswith("match_video_") or f.endswith(".info.json"):
            try:
                os.remove(f)
                cleaned_count += 1
            except Exception:
                pass
    if cleaned_count > 0:
        print(f"-> Cleaned up {cleaned_count} leftover local temporary file(s) from previous sessions.")

    processed_ids = load_history()
    print(f"-> Loaded history ledger. {len(processed_ids)} video(s) previously logged as processed.")
    
    all_video_ids = []
    pro_pulled_tally = 0
    view_pulled_tally = 0

    print("\nEvaluating video filters and Pro Player overrides:")
    for vid, views, title in video_data:
        title_lower = title.lower()
        pro_matches = sum(1 for player in PRO_PLAYERS if player in title_lower)
        
        if pro_matches >= 2 and views < min_views_threshold:
            print(f"  [PRO OVERRIDE] ID: {vid} | Views: {views:,} (< {min_views_threshold:,}) | Title: '{title}'")
            print(f"    -> Matched {pro_matches} pro players! Bypassing view limit.")
            all_video_ids.append(vid)
            pro_pulled_tally += 1
        elif views < min_views_threshold:
            print(f"  [SKIPPED]      ID: {vid} | Views: {views:,} (< {min_views_threshold:,}) | Title: '{title}'")
            continue
        else:
            print(f"  [ACCEPTED]     ID: {vid} | Views: {views:,} (>= {min_views_threshold:,}) | Title: '{title}'")
            all_video_ids.append(vid)
            view_pulled_tally += 1

    print(f"\n📊 Filter Breakdown: {view_pulled_tally} accepted via views, and {pro_pulled_tally} rescued via Pro Player ruleset.")

    videos_to_process = []
    mode_choice = None

    for vid in all_video_ids:
        if vid not in processed_ids:
            videos_to_process.append(vid)
        else:
            if mode_choice == 'A':
                videos_to_process.append(vid)
            elif mode_choice == 'I':
                continue
            else:
                print(f"\n[Cache Match] Video ID '{vid}' is already marked as processed in your history ledger.")
                while True:
                    choice = input("Rescan this video? [Y]es / [N]o / [I]gnore all cached / [A]ccept all cached: ").strip().upper()
                    if choice in ['Y', 'N', 'I', 'A']:
                        if choice == 'Y':
                            videos_to_process.append(vid)
                        elif choice == 'N':
                            pass
                        elif choice == 'I':
                            mode_choice = 'I'
                        elif choice == 'A':
                            mode_choice = 'A'
                            videos_to_process.append(vid)
                        break
                    else:
                        print("Invalid choice. Please enter Y, N, I, or A.")

    if not videos_to_process:
        print("\n🎉 No new or un-cached videos selected for processing. Exiting workflow.")
        return [], processed_ids

    print(f"\n==================================================")
    print(f" STEP 4: DOWNLOADING {len(videos_to_process)} VIDEO(S) & COMMENTS")
    print("==================================================")
    print("💡 Expect roughly 15 to 45 seconds per video download depending on your internet connection speed.")

    for i, vid in enumerate(videos_to_process, 1):
        video_url = f"https://www.youtube.com/watch?v={vid}"
        print(f"\n[{i}/{len(videos_to_process)}] Downloading video ID: {vid}...")
        print(f"URL: {video_url}")
        
        download_cmd = [
            "yt-dlp",
            "-f", "bv*[height<=1080]+ba/b / b[height<=1080] / bv+ba",
            "--merge-output-format", "mp4",
            "--write-comments",
            "--output", f"match_video_{vid}.%(ext)s",
            video_url
        ]
        
        start_time = time.time()
        subprocess.run(download_cmd, check=True)
        elapsed = time.time() - start_time
        print(f"-> Download complete for {vid} in {elapsed:.1f} seconds.")

    return videos_to_process, processed_ids

def extract_comment_timestamps(json_filename, min_mentions=1, window_seconds=8):
    if not os.path.exists(json_filename):
        return []

    print(f"-> Scanning comment metadata in '{json_filename}' for verified explanatory timestamps...")
    try:
        with open(json_filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"[Warning] Could not read comment JSON: {e}")
        return []

    comments = data.get("comments", [])
    if not comments:
        print("-> No comments found in metadata file.")
        return []

    timestamp_pattern = re.compile(r'\b(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\b')
    parsed_entries = []
    spam_filtered_count = 0

    for comment in comments:
        text = comment.get("text", "").strip()
        
        # SPAM CHECK: Remove all detected timestamps from the text
        stripped_text = timestamp_pattern.sub('', text)
        # Remove typical punctuation, bullets, and whitespace to check remaining explanation length
        cleaned_text = re.sub(r'[\s\-•|,./]+', '', stripped_text)
        
        # If there are fewer than 3 letters/characters left after stripping timestamps, it's just raw timestamps (Spam)
        if len(cleaned_text) < 3:
            spam_filtered_count += 1
            continue

        matches = timestamp_pattern.findall(text)
        if matches:
            for match in matches:
                hours, minutes, seconds = match
                total_sec = int(seconds) + int(minutes) * 60
                if hours:
                    total_sec += int(hours) * 3600
                parsed_entries.append((total_sec, text))

    if spam_filtered_count > 0:
        print(f"-> Filtered out {spam_filtered_count} spam comment(s) containing raw timestamps without explanations.")

    if not parsed_entries:
        print("-> Comments parsed, but no valid explanatory timestamp markers remained.")
        return []

    parsed_entries.sort(key=lambda x: x[0])
    clusters = []
    
    current_cluster = [parsed_entries[0]]
    for entry in parsed_entries[1:]:
        if entry[0] - current_cluster[-1][0] <= window_seconds:
            current_cluster.append(entry)
        else:
            clusters.append(current_cluster)
            current_cluster = [entry]
    clusters.append(current_cluster)

    community_highlights = []
    for cluster in clusters:
        if len(cluster) >= min_mentions:
            center_time = sum(item[0] for item in cluster) / len(cluster)
            start_clip = max(0, center_time - 15)
            end_clip = center_time + 35
            quotes = [f'"{item[1]}"' for item in cluster[:3]]
            quote_summary = " | ".join(quotes)
            mention_text = f"Comment Quote(s): {quote_summary}"
            community_highlights.append((start_clip, end_clip, mention_text, "comment timestamp", center_time))

    print(f"-> Discovered {len(community_highlights)} verified explanatory timestamp cluster(s).")
    return community_highlights

def merge_overlapping_intervals(intervals, min_gap=15):
    if not intervals:
        return []
    
    sorted_intervals = sorted(intervals, key=lambda x: x[1])
    merged = []
    
    for current in sorted_intervals:
        v_file, start, end, text, keyword, exact_target = current
        if not merged:
            merged.append(current)
        else:
            prev_v_file, prev_start, prev_end, prev_text, prev_kw, prev_target = merged[-1]
            if prev_v_file == v_file and start <= (prev_end + min_gap):
                new_end = max(prev_end, end)
                merged[-1] = (prev_v_file, prev_start, new_end, f"{prev_text} / {text}", f"{prev_kw}, {keyword}", prev_target)
            else:
                merged.append(current)
                
    return merged

def transcribe_and_clip(target_video_ids, processed_ids, processing_mode):
    if not target_video_ids:
        return

    print("\n==================================================")
    print(" STEP 5: AUDIO PROCESSING, AI SCAN & HIGHLIGHT EXTRACTION")
    print("==================================================")
    
    all_raw_highlights = []
    model = None
    
    if processing_mode != "comments_only":
        model_size = "tiny.en" if processing_mode == "balanced" else "base"
        beam_size = 1 if processing_mode == "balanced" else 5
        print(f"-> Initializing Whisper model ({model_size}, beam_size={beam_size}, CPU int8 mode)...")
        model_start = time.time()
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        print(f"-> Whisper model loaded in {time.time() - model_start:.1f}s.")

    keywords = ["game 4", "game 5", "zero to death", "comeback", "let's go", "amazing", "read", "like a book", "spike"]
    
    for idx, vid in enumerate(target_video_ids, 1):
        v_file = f"match_video_{vid}.mp4"
        j_file = f"match_video_{vid}.info.json"
        
        print(f"\n--- Processing Video {idx} of {len(target_video_ids)} (ID: {vid}) ---")
        
        # 1. Extract comment timestamps with spam filtering
        if os.path.exists(j_file):
            comm_highlights = extract_comment_timestamps(j_file, min_mentions=1, window_seconds=8)
            for start, end, text, kw, exact_target in comm_highlights:
                all_raw_highlights.append((v_file, start, end, text, kw, exact_target))

        # 2. Run Whisper transcription if mode is not comments_only
        if processing_mode != "comments_only" and os.path.exists(v_file):
            print(f"-> Running local AI audio transcription on '{v_file}'...")
            try:
                trans_start = time.time()
                segments_generator, info = model.transcribe(v_file, beam_size=beam_size)
                total_duration = info.duration
                
                print(f"   Audio Track Duration: {total_duration / 60:.1f} minutes ({total_duration:.1f}s). Transcribing...")
                
                segments = []
                with tqdm(total=total_duration, unit="s", desc=f"   Transcribing [{vid}]") as pbar:
                    last_end = 0
                    for segment in segments_generator:
                        segments.append(segment)
                        progress_delta = segment.end - last_end
                        pbar.update(max(0, progress_delta))
                        last_end = segment.end
                    pbar.n = total_duration
                    pbar.refresh()
                
                print(f"-> Transcription finished in {time.time() - trans_start:.1f}s. Scanning for keyword matches...")
                
                match_count = 0
                for segment in segments:
                    text_lower = segment.text.lower()
                    for kw in keywords:
                        pattern = r'\b' + re.escape(kw) + r'\b'
                        if re.search(pattern, text_lower):
                            start_clip = max(0, segment.start - 15)
                            end_clip = segment.end + 35
                            exact_target = segment.start
                            all_raw_highlights.append((v_file, start_clip, end_clip, segment.text.strip(), kw, exact_target))
                            match_count += 1
                            break
                print(f"-> Found {match_count} keyword match(es) from audio analysis.")
            except Exception as e:
                print(f"[Error] Failed during transcription of {v_file}: {e}")

    clean_highlights = merge_overlapping_intervals(all_raw_highlights, min_gap=20)
    
    print("\n==================================================")
    print(f" STEP 6: RENDERING & EXPORTING {len(clean_highlights)} CLIPS")
    print("==================================================")
    print("-> Slicing clips using FFmpeg (ultrafast preset)...")
    
    os.makedirs("clips", exist_ok=True)
    for idx, (source_vid, start, end, trigger_text, matched_keyword, exact_target) in enumerate(clean_highlights, 1):
        output_name = f"clips/short_{idx}.mp4"
        duration = end - start
        offset_into_clip = exact_target - start
        
        print(f"\n[Clip {idx}/{len(clean_highlights)}] Rendering export...")
        print(f"  • Source File:     {source_vid}")
        print(f"  • Trigger Reason:  '{matched_keyword.upper()}' ({trigger_text})")
        print(f"  • Clip Window:     {start:.1f}s to {end:.1f}s (Length: {duration:.1f}s)")
        print(f"  • Exact Target:    {offset_into_clip:.1f}s into this output clip")
        
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-ss", str(start),
            "-i", source_vid,
            "-to", str(duration),
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "18",
            "-c:a", "aac",
            "-avoid_negative_ts", "make_zero",
            output_name
        ]
        
        render_start = time.time()
        result = subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        render_time = time.time() - render_start
        
        if result.returncode != 0:
            print(f"[Error] FFmpeg failed on clip {idx}:\n{result.stderr}")
        else:
            print(f"  ✅ Saved successfully to: '{output_name}' (Rendered in {render_time:.1f}s)")

    for vid in target_video_ids:
        processed_ids.add(vid)
    save_history(processed_ids)
    
    print("\n==================================================")
    print(" WORKFLOW COMPLETE! 🎉")
    print("==================================================")
    print(f"-> History ledger updated successfully.")
    print(f"-> All exported clips are ready for review inside your local folder: ./clips/")
    print("==================================================")

if __name__ == "__main__":
    print("==================================================")
    print(" SMASH ULTIMATE AUTOMATED CLIPPER (SPAM-FILTERED)")
    print("==================================================")
    user_url = input("Enter the YouTube Video ID or Playlist URL: ").strip()
    
    if user_url:
        mode = get_processing_mode()
        min_views, video_data = preview_and_confirm_threshold(user_url)
        if video_data:
            target_vids, history = process_playlist(video_data, min_views)
            transcribe_and_clip(target_vids, history, mode)
    else:
        print("[Error] No URL provided. Exiting application.")