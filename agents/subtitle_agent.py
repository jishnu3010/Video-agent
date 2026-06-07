import math
from pathlib import Path
from typing import List, Dict, Any

import config.settings as settings

class SubtitleAgent:
    def __init__(self):
        pass

    def generate_subtitles(self, scenes_with_timing: List[Dict[str, Any]], output_srt_path: Path) -> List[Dict[str, Any]]:
        """
        Takes a list of scene dictionaries containing 'narration_text', 'audio_path', 'start_time', and 'end_time'.
        Returns a list of fine-grained subtitle blocks with precise start, end, and text, and
        writes a standard .srt file to output_srt_path.
        
        Attempts to use AssemblyAI for word-level timing if API key is provided, 
        falling back to linear timeline distribution on failure or absence of API key.
        """
        subtitle_blocks = []
        use_assembly_ai = bool(settings.ASSEMBLYAI_API_KEY)

        for scene in scenes_with_timing:
            narration = scene.get("narration_text", "").strip()
            audio_path = scene.get("audio_path", "")
            start_time = scene.get("start_time", 0.0)
            end_time = scene.get("end_time", 0.0)
            duration = end_time - start_time
            
            if not narration:
                continue

            transcribed = False

            # Attempt AssemblyAI Transcription
            if use_assembly_ai and audio_path and Path(audio_path).exists():
                try:
                    import assemblyai as aai
                    aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
                    transcriber = aai.Transcriber()
                    
                    print(f"Subtitle Agent: Transcribing scene audio for precise timing via AssemblyAI: {Path(audio_path).name}")
                    transcript = transcriber.transcribe(str(audio_path))
                    
                    if transcript.status == aai.TranscriptStatus.completed and transcript.words:
                        words = list(transcript.words)
                        words_per_block = 5
                        for i in range(0, len(words), words_per_block):
                            block_words = words[i : i + words_per_block]
                            block_text = " ".join([w.text for w in block_words])
                            
                            # Convert milliseconds to seconds
                            b_start = start_time + (block_words[0].start / 1000.0)
                            b_end = start_time + (block_words[-1].end / 1000.0)
                            
                            # Boundary checking
                            b_start = max(start_time, min(b_start, end_time))
                            b_end = max(b_start + 0.5, min(b_end, end_time))
                            
                            subtitle_blocks.append({
                                "start": b_start,
                                "end": b_end,
                                "text": block_text
                            })
                        transcribed = True
                        print(f"Subtitle Agent: Successfully retrieved AssemblyAI word-level timings.")
                    else:
                        print(f"Subtitle Agent: AssemblyAI transcript status: {transcript.status}. Falling back to linear timing.")
                except Exception as e:
                    print(f"Subtitle Agent: AssemblyAI failed: {e}. Falling back to linear timing.")

            # Fallback: Linear Timing Splitter
            if not transcribed:
                # Split scene narration into smaller phrases (approx 4-6 words each)
                words = narration.split()
                words_per_block = 5
                total_blocks = math.ceil(len(words) / words_per_block)
                
                if total_blocks <= 1:
                    # Keep as single block
                    subtitle_blocks.append({
                        "start": start_time,
                        "end": end_time,
                        "text": narration
                    })
                else:
                    # Divide text and duration proportionally
                    block_duration = duration / total_blocks
                    for i in range(total_blocks):
                        block_words = words[i * words_per_block : (i + 1) * words_per_block]
                        block_text = " ".join(block_words)
                        b_start = start_time + (i * block_duration)
                        b_end = min(b_start + block_duration, end_time)
                        
                        subtitle_blocks.append({
                            "start": b_start,
                            "end": b_end,
                            "text": block_text
                        })

        # Save to SRT format file
        self._write_srt_file(subtitle_blocks, output_srt_path)
        return subtitle_blocks

    def _write_srt_file(self, blocks: List[Dict[str, Any]], path: Path):
        """Write subtitle blocks into standard SRT format."""
        try:
            with open(path, "w", encoding="utf-8") as f:
                for idx, block in enumerate(blocks, start=1):
                    start_str = self._format_timestamp(block["start"])
                    end_str = self._format_timestamp(block["end"])
                    text = block["text"]
                    
                    f.write(f"{idx}\n")
                    f.write(f"{start_str} --> {end_str}\n")
                    f.write(f"{text}\n\n")
            print(f"Subtitles written successfully to: {path}")
        except Exception as e:
            print(f"Error writing SRT file: {e}")

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds to HH:MM:SS,mmm format for SRT files."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
