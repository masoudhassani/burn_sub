import os
import sys
import glob
from dotenv import load_dotenv
from src.downloader import Downloader
from src.translator import Translator
from src.video_processor import VideoProcessor

# Map language codes to display names for the translator (Gemini understands both)
LANG_CODE_TO_NAME = {
    "fa": "Persian",
    "ar": "Arabic",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "ru": "Russian",
    "zh": "Chinese",
    "hi": "Hindi",
    "tr": "Turkish",
    "ja": "Japanese",
    "ko": "Korean",
}

def find_existing_files(output_dir: str = "downloads"):
    """
    Find existing video and subtitle files in the output directory.
    
    Returns:
        dict: Dictionary with 'videos', 'en_subs', 'fa_subs' lists.
    """
    if not os.path.exists(output_dir):
        return {'videos': [], 'en_subs': [], 'fa_subs': []}
    
    videos = glob.glob(os.path.join(output_dir, "*.mp4"))
    # Exclude already subtitled videos
    videos = [v for v in videos if not v.endswith("_subtitled.mp4")]
    
    en_subs = glob.glob(os.path.join(output_dir, "*.en.srt"))
    fa_subs = glob.glob(os.path.join(output_dir, "*.fa.srt"))
    
    return {'videos': videos, 'en_subs': en_subs, 'fa_subs': fa_subs}

def main():
    # Load environment variables
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not found in environment variables.")
        print("Please create a .env file with your API key.")
        sys.exit(1)

    print("=== Video Translator App ===")

    # Target language: input with default "fa"
    lang_prompt = input("Target language code (default: fa): ").strip().lower()
    target_lang_code = lang_prompt if lang_prompt else "fa"
    target_lang_name = LANG_CODE_TO_NAME.get(target_lang_code, target_lang_code)
    
    # Check for existing files
    existing = find_existing_files()
    
    video_path = None
    subtitle_path = None
    translated_subtitle_path = None
    
    # If we have existing files, offer to use them
    if existing['videos']:
        print("\nExisting video files found:")
        for i, v in enumerate(existing['videos']):
            print(f"  [{i+1}] {os.path.basename(v)}")
        print(f"  [0] Download a new video")
        
        choice = input("\nSelect an option (or press Enter for new download): ").strip()
        
        if choice and choice != "0":
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(existing['videos']):
                    video_path = existing['videos'][idx]
                    print(f"Using existing video: {video_path}")
                    
                    # Look for corresponding subtitle
                    base_name = os.path.splitext(video_path)[0]
                    potential_en_sub = f"{base_name}.en.srt"
                    potential_translated = f"{base_name}.{target_lang_code}.srt"
                    
                    if os.path.exists(potential_en_sub):
                        subtitle_path = potential_en_sub
                        print(f"Found English subtitle: {subtitle_path}")
                    
                    if os.path.exists(potential_translated):
                        translated_subtitle_path = potential_translated
                        print(f"Found translated subtitle: {translated_subtitle_path}")
            except ValueError:
                pass
    
    # Step 1: Download if needed
    if not video_path:
        youtube_url = input("\nEnter YouTube URL: ").strip()
        
        if not youtube_url:
            print("Error: URL cannot be empty.")
            sys.exit(1)

        print("\n--- Step 1: Downloading Video & Subtitles ---")
        downloader = Downloader()
        video_path, subtitle_path = downloader.download_video_and_subtitle(youtube_url)

        if not video_path:
            print("Error: Failed to download video.")
            sys.exit(1)
            
        if not subtitle_path:
            print("Error: No English subtitle found for this video.")
            sys.exit(1)

        print(f"Downloaded Video: {video_path}")
        print(f"Downloaded Subtitle: {subtitle_path}")
    else:
        print("\n--- Step 1: Using existing video ---")
        if not subtitle_path:
            print("Warning: No English subtitle found for this video.")
            # Try to find any .en.srt file with similar name
            base_name = os.path.splitext(video_path)[0]
            potential_sub = f"{base_name}.en.srt"
            if os.path.exists(potential_sub):
                subtitle_path = potential_sub
                print(f"Found subtitle: {subtitle_path}")
            else:
                print("Error: Cannot proceed without English subtitles.")
                sys.exit(1)

    # Step 2: Translate if needed
    base_name = os.path.splitext(subtitle_path)[0]
    if base_name.endswith('.en'):
        base_name = base_name[:-3]
    
    if not translated_subtitle_path:
        translated_subtitle_path = f"{base_name}.{target_lang_code}.srt"

    if os.path.exists(translated_subtitle_path):
        print(f"\n--- Step 2: Using existing translated subtitle ---")
        print(f"Translated subtitle already exists: {translated_subtitle_path}")

        retranslate = input("Do you want to re-translate? (y/N): ").strip().lower()
        if retranslate == "y":
            print("\n--- Step 2: Translating Subtitles ---")
            translator = Translator(api_key)
            try:
                translator.translate_subtitle(
                    subtitle_path, translated_subtitle_path, target_language=target_lang_name
                )
            except Exception as e:
                print(f"Translation failed: {e}")
                sys.exit(1)
    else:
        print("\n--- Step 2: Translating Subtitles ---")
        translator = Translator(api_key)
        try:
            translator.translate_subtitle(
                subtitle_path, translated_subtitle_path, target_language=target_lang_name
            )
        except Exception as e:
            print(f"Translation failed: {e}")
            sys.exit(1)

    # Step 3: Process Video (Burn Subtitles)
    video_base_name = os.path.splitext(video_path)[0]
    output_video_path = f"{video_base_name}_subtitled.mp4"
    
    if os.path.exists(output_video_path):
        print(f"\n--- Step 3: Output video already exists ---")
        print(f"Output video: {output_video_path}")
        
        # Ask if user wants to re-burn
        reburn = input("Do you want to re-burn subtitles? (y/N): ").strip().lower()
        if reburn != 'y':
            print("\n=== Process Completed (using existing files) ===")
            print(f"Final Video: {output_video_path}")
            return
    
    print("\n--- Step 3: Burning Subtitles ---")
    processor = VideoProcessor()
    
    try:
        processor.burn_subtitles(video_path, translated_subtitle_path, output_video_path)
        print("\n=== Process Completed Successfully! ===")
        print(f"Final Video: {output_video_path}")
    except Exception as e:
        print(f"Video processing failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
