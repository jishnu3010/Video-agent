import argparse
import sys
from pathlib import Path

# Add parent directory to path to resolve imports if run from root
sys.path.append(str(Path(__file__).resolve().parent))

import config.settings as settings
from agents.orchestrator_agent import OrchestratorAgent

def main():
    parser = argparse.ArgumentParser(description="AI Video Agent Standalone Generator")
    parser.add_argument("--prompt", type=str, default="Explain Artificial Intelligence",
                        help="Text prompt/topic for the video")
    parser.add_argument("--mode", type=str, choices=["standard", "whiteboard", "animated"], default="standard",
                        help="Video style mode (standard, whiteboard, animated)")
    parser.add_argument("--language", type=str, default="English",
                        help="Language of the voiceover and subtitles")
    parser.add_argument("--ratio", type=str, choices=["16:9", "9:16", "1:1"], default="16:9",
                        help="Aspect ratio of output video")
    parser.add_argument("--voice", type=str, default="en-US-GuyNeural",
                        help="Voice name (e.g. en-US-GuyNeural, en-US-AriaNeural)")
    parser.add_argument("--llm", type=str, choices=["gemini", "openai", "groq", "mock"], default=None,
                        help="Override default LLM provider")
    parser.add_argument("--image", type=str, choices=["dalle", "local"], default=None,
                        help="Override default Image provider")
    parser.add_argument("--tts", type=str, choices=["elevenlabs", "edge"], default=None,
                        help="Override default TTS provider")
    parser.add_argument("--music", type=str, default=None,
                        help="Path to an MP3 background music file")
    parser.add_argument("--mock", action="store_true",
                        help="Force local offline mock run (ignores active API keys)")

    args = parser.parse_args()

    print("==================================================")
    print("           AI Video Agent Standalone CLI          ")
    print("==================================================")
    print(f"Prompt:       {args.prompt}")
    print(f"Mode:         {args.mode.upper()}")
    print(f"Language:     {args.language}")
    print(f"Aspect Ratio: {args.ratio}")
    print(f"Voice:        {args.voice}")
    print("==================================================")

    # Force mock mode by clearing API keys in memory if --mock is specified
    if args.mock:
        print("[MOCK MODE ACTIVATED] Overriding API providers to run offline.")
        settings.GEMINI_API_KEY = ""
        settings.OPENAI_API_KEY = ""
        settings.GROQ_API_KEY = ""
        settings.ELEVENLABS_API_KEY = ""
        llm = "mock"
        img = "local"
        tts = "edge"
    else:
        llm = args.llm
        img = args.image
        tts = args.tts

    # Initialize assets if missing
    from utils.asset_generator import generate_default_assets
    generate_default_assets(settings.ASSETS_DIR)

    # Instantiate Orchestrator
    orchestrator = OrchestratorAgent()

    # Logger callback to print live logs to standard output
    def console_logger(message: str, progress: float):
        print(f"[{progress*100:3.0f}%] {message}")

    try:
        result = orchestrator.generate_video(
            prompt=args.prompt,
            mode=args.mode,
            language=args.language,
            aspect_ratio=args.ratio,
            voice_name=args.voice,
            llm_provider=llm,
            image_provider=img,
            tts_provider=tts,
            bg_music_path=args.music,
            logger_callback=console_logger
        )
        print("\n==================================================")
        print("          GENERATION COMPLETE SUCCESSFULLY        ")
        print("==================================================")
        print(f"Title:         {result['title']}")
        print(f"Duration:      {result['duration']} seconds")
        print(f"Exported Path: {result['video_path']}")
        print(f"Time Taken:    {result['generation_time_sec']}s")
        print("==================================================")
    except Exception as e:
        print(f"\n[FATAL ERROR] Generation failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
