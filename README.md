# Burn Sub: Video Translator App

Burn Sub is a Python application that downloads YouTube videos, translates their English subtitles to a target language (default: Persian), and burns the translated subtitles into the video.

## Features

- **Download**: Fetches YouTube videos and English subtitles using `yt-dlp`.
- **Translate**: Translates subtitles using Google's Gemini API (batch mode).
- **Burn Subtitles**: Hardcodes the translated subtitles into the video using FFmpeg (single line per cue, no overlap).

## Prerequisites

### System-wide installations

You must install these on your system before running Burn Sub.

1. **Python 3.11+**
   - Ubuntu/Debian: `sudo apt install python3.11` (or use pyenv/uv)
   - macOS: `brew install python@3.11` or use the official installer
   - Windows: Download from [python.org](https://www.python.org/downloads/)

2. **FFmpeg** (required for burning subtitles)
   - Ubuntu/Debian: `sudo apt install ffmpeg`
   - macOS: `brew install ffmpeg`
   - Windows: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add the `bin` folder to your PATH.

3. **Node.js 20+** (optional but recommended for YouTube)
   - Needed by `yt-dlp` to solve YouTube's JavaScript challenges. Without it, many videos will fail to download.
   - Ubuntu/Debian: `sudo apt install nodejs` or use [nvm](https://github.com/nvm-sh/nvm)
   - macOS: `brew install node`
   - Windows: Download from [nodejs.org](https://nodejs.org/)

4. **Google Gemini API Key**
   - Get one from [Google AI Studio](https://aistudio.google.com/).

### YouTube authentication (cookies.txt)

YouTube often blocks automated downloads. To avoid "Sign in to confirm you're not a bot" errors:

1. Install a browser extension that exports cookies in Netscape format, for example **"Get cookies.txt LOCALLY"** (Chrome/Firefox).
2. In your browser, log in to YouTube.
3. Use the extension to export cookies and save the file as `cookies.txt`.
4. Place `cookies.txt` in the **project root** (same folder as `main.py`). The app will use it automatically when present.
5. Do not commit `cookies.txt` to version control; it contains session data. It is listed in `.gitignore`.

If you do not provide `cookies.txt`, downloads may fail for many videos.

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/burn_sub.git
   cd burn_sub
   ```

2. Install Python dependencies with `uv` (recommended) or `pip`:
   ```bash
   # Using uv
   uv sync

   # Or using pip (with venv active)
   pip install -e .
   ```

3. Configure environment variables:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and set at least:
     - `GEMINI_API_KEY` – your Gemini API key (required)
     - Optionally: `GEMINI_MODEL`, `TRANSLATION_BATCH_SIZE` (see `.env.example`).

## Usage

Run:

```bash
uv run main.py
# or
python main.py
```

You will be prompted for:

1. **Existing video or new download**: If there are already videos in `downloads/`, you can pick one or enter a new YouTube URL.
2. **Target language** (default: `fa`): Language code for translation (e.g. `fa` = Persian, `ar` = Arabic). Press Enter to use the default.
3. **Re-translate / Re-burn**: If translated subtitles or the final video already exist, you can skip or re-run those steps.

Outputs are written to the `downloads/` directory (video, `.en.srt`, `.<lang>.srt`, and the final subtitled video).

## Environment variables

| Variable | Description | Default |
|----------|-------------|--------|
| `GEMINI_API_KEY` | Google Gemini API key | (required) |
| `GEMINI_MODEL` | Model name (e.g. `gemini-2.5-flash`) | Tries 2.5-flash, 2.0-flash, etc. |
| `TRANSLATION_BATCH_SIZE` | Number of subtitle lines per API call | 50 |

## Output

- Downloaded video: `downloads/<title>.mp4`
- English subtitles: `downloads/<title>.en.srt`
- Translated subtitles: `downloads/<title>.<lang>.srt` (e.g. `.fa.srt` for Persian)
- Final video with burned subtitles: `downloads/<title>_subtitled.mp4`

## Project structure

- `src/downloader.py`: YouTube video and subtitle download (yt-dlp).
- `src/translator.py`: Subtitle translation (Gemini, batched).
- `src/video_processor.py`: Burn subtitles into video (FFmpeg).
- `main.py`: Entry point and workflow.

## License

MIT
