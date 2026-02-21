import os
import yt_dlp
import shutil
from typing import Tuple, Optional

class Downloader:
    """
    Handles downloading of YouTube videos and subtitles using yt-dlp.
    """

    def __init__(self, output_dir: str = "downloads"):
        """
        Initialize the downloader.
        
        Args:
            output_dir (str): Directory to save downloaded files.
        """
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def download_video_and_subtitle(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Download video and English subtitle from the given YouTube URL.

        Args:
            url (str): YouTube video URL.

        Returns:
            Tuple[Optional[str], Optional[str]]: Paths to the downloaded video file and subtitle file.
        """
        
        # Check for cookies file
        cookies_path = "cookies.txt"
        cookies_arg = None
        
        if os.path.exists(cookies_path):
            print(f"Using cookies from: {cookies_path}")
            cookies_arg = cookies_path
        else:
            print("No 'cookies.txt' found. YouTube may require authentication.")
            pass

        # Find node path
        node_path = shutil.which("node")
        
        ydl_opts = {
            # Try 'best' first to maximize compatibility if formats are missing
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
            'outtmpl': os.path.join(self.output_dir, '%(title)s.%(ext)s'),
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en'],
            'subtitlesformat': 'srt',
            'postprocessors': [
                {
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                },
                {
                    'key': 'FFmpegSubtitlesConvertor',
                    'format': 'srt',
                }
            ],
            'cookiefile': cookies_arg,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            
            # Enable remote components (needed for JS challenge solver)
            'remote_components': ['ejs:github'],
        }
        
        # Enable Node.js runtime to solve 'n' challenge
        if node_path:
             ydl_opts['js_runtimes'] = {
                 'node': {}
             }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first without downloading to check availability
                # But here we want to download.
                # The error "argument of type 'NoneType' is not iterable" likely comes from our code checking logic
                # or deep inside yt-dlp if something is missing.
                # Let's see...
                
                info = ydl.extract_info(url, download=True)
                
                if info is None:
                    print("Error: Failed to extract video info.")
                    return None, None
                    
                video_filename = ydl.prepare_filename(info)
                
                if ydl_opts.get('merge_output_format') == 'mp4':
                    base, _ = os.path.splitext(video_filename)
                    # When merging, yt-dlp might keep the original extension in prepare_filename
                    # but the actual file on disk will be .mp4.
                    # We need to be careful.
                    # Let's check if the mp4 exists, otherwise use the original.
                    possible_mp4 = f"{base}.mp4"
                    if os.path.exists(possible_mp4):
                        video_filename = possible_mp4
                
                # Check for subtitle file
                base_filename = os.path.splitext(video_filename)[0]
                subtitle_filename = f"{base_filename}.en.srt"

                # Check requested_subtitles in info dict
                if 'requested_subtitles' in info and info['requested_subtitles']:
                    # It seems 'requested_subtitles' can be None or empty if no subs downloaded
                    if 'en' in info['requested_subtitles']:
                         subtitle_filename = info['requested_subtitles']['en']['filepath']
                
                # Fallback check
                if not os.path.exists(subtitle_filename):
                    # Sometimes auto-subs have different naming or lang code
                    # Try finding any .srt file with the same base name
                    # or warn user.
                    pass

                if not os.path.exists(subtitle_filename):
                    print("Warning: No subtitle file found.")
                    subtitle_filename = None

                return video_filename, subtitle_filename

        except Exception as e:
            # The error "argument of type 'NoneType' is not iterable" happened here.
            # It's possible it happened in 'if "Sign in..." in str(e):' if str(e) returns something unexpected?
            # No, str(e) is safe.
            # It likely happened inside our code block.
            # Looking at the trace:
            # "There are missing subtitles languages because a PO token was not provided."
            # "[info] There are no subtitles for the requested languages"
            # It seems the download succeeded for video but failed for subtitles.
            # Then our code tried to access something?
            # Wait, the error "argument of type 'NoneType' is not iterable" is a TypeError.
            # In the previous code:
            # if 'requested_subtitles' in info and 'en' in info['requested_subtitles']:
            # Maybe info['requested_subtitles'] is None?
            # 'in' operator on None raises TypeError: argument of type 'NoneType' is not iterable.
            
            print(f"Error downloading video: {e}")
            if "Sign in to confirm you’re not a bot" in str(e):
                print("\n[!] YouTube requires authentication.")
                print("Please create a 'cookies.txt' file in the project root with your YouTube cookies.")
            return None, None
