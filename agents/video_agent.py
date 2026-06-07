import os
from pathlib import Path
from typing import List, Dict, Any, Tuple
# Multi-level robust imports for MoviePy v1.x and v2.x
try:
    from moviepy.editor import (
        ImageClip,
        AudioFileClip,
        VideoFileClip,
        concatenate_videoclips,
        CompositeAudioClip,
        ColorClip
    )
except ImportError:
    try:
        from moviepy import (
            ImageClip,
            AudioFileClip,
            VideoFileClip,
            concatenate_videoclips,
            CompositeAudioClip,
            ColorClip
        )
    except ImportError as e:
        raise ImportError(
            f"Failed to import MoviePy core classes. Please check MoviePy installation. Error: {e}"
        )

# MoviePy v1/v2 compatibility wrappers
def resize_clip(clip, size):
    if hasattr(clip, "resized"):
        return clip.resized(size)
    elif hasattr(clip, "resize"):
        return clip.resize(size)
    return clip

def fade_clip(clip, duration):
    if hasattr(clip, "faded_in"):
        clip = clip.faded_in(duration)
    elif hasattr(clip, "fadein"):
        clip = clip.fadein(duration)
    if hasattr(clip, "faded_out"):
        clip = clip.faded_out(duration)
    elif hasattr(clip, "fadeout"):
        clip = clip.fadeout(duration)
    return clip

def loop_clip(clip, duration):
    if hasattr(clip, "looped"):
        return clip.looped(duration=duration)
    elif hasattr(clip, "loop"):
        return clip.loop(duration=duration)
    return clip

def scale_volume(clip, factor):
    if hasattr(clip, "multiply_volume"):
        return clip.multiply_volume(factor)
    elif hasattr(clip, "volume_factor"):
        return clip.volume_factor(factor)
    elif hasattr(clip, "volumex"):
        return clip.volumex(factor)
    return clip

def set_clip_duration(clip, duration):
    if hasattr(clip, "with_duration"):
        return clip.with_duration(duration)
    elif hasattr(clip, "set_duration"):
        return clip.set_duration(duration)
    return clip

def set_clip_audio(clip, audio):
    if hasattr(clip, "with_audio"):
        return clip.with_audio(audio)
    elif hasattr(clip, "set_audio"):
        return clip.set_audio(audio)
    return clip

def filter_clip(clip, filter_fn):
    if hasattr(clip, "filtered"):
        return clip.filtered(filter_fn)
    elif hasattr(clip, "fl"):
        return clip.fl(filter_fn)
    return clip
from PIL import Image, ImageDraw, ImageFont
import numpy as np

import config.settings as settings

class VideoAgent:
    def __init__(self):
        pass

    def assemble_video(self, scenes_data: List[Dict[str, Any]], subtitles: List[Dict[str, Any]], 
                       bg_music_path: str = None, aspect_ratio: str = "16:9", 
                       output_path: Path = None) -> str:
        """
        Assemble scene visuals, scene voiceovers, transitions, background music,
        and burn subtitles. Returns the absolute path to the output video.
        """
        if not output_path:
            output_path = settings.OUTPUT_DIR / f"final_video_{hash(str(scenes_data)) & 0xffffffff}.mp4"

        width, height = self._get_dimensions(aspect_ratio)
        clips = []
        
        print("Video Agent: Assembling scene video clips...")

        # 1. Load each scene visual and set its narration audio
        for i, scene in enumerate(scenes_data):
            audio_path = scene["audio_path"]
            visual_path = scene["visual_path"]
            duration = scene["audio_duration"]

            # Load audio narration
            audio_clip = AudioFileClip(str(audio_path))
            
            # Load visual content based on extension (images for Standard, videos for Whiteboard/Animation)
            if visual_path.endswith((".png", ".jpg", ".jpeg")):
                # Image clip (Standard AI Video)
                visual_clip = ImageClip(str(visual_path))
                visual_clip = set_clip_duration(visual_clip, duration)
                # Ensure the image clip matches requested width/height
                visual_clip = resize_clip(visual_clip, (width, height))
            elif visual_path.endswith((".mp4", ".avi", ".mov")):
                # Video scene clip (Whiteboard or Animated)
                visual_clip = VideoFileClip(str(visual_path))
                # Ensure video duration matches audio duration
                visual_clip = set_clip_duration(visual_clip, duration)
                if visual_clip.size != (width, height):
                    visual_clip = resize_clip(visual_clip, (width, height))
            else:
                # Fallback blank clip
                visual_clip = ColorClip((width, height), color=(15, 23, 42))
                visual_clip = set_clip_duration(visual_clip, duration)

            # Bind narration audio to visual clip
            visual_clip = set_clip_audio(visual_clip, audio_clip)
            clips.append(visual_clip)

        # 2. Add transition effects (crossfades)
        # Apply a subtle 0.4s fade-in/fade-out to each clip to avoid sudden cuts
        processed_clips = []
        for idx, clip in enumerate(clips):
            processed_clip = fade_clip(clip, 0.3)
            processed_clips.append(processed_clip)

        # Concatenate all clips
        final_clip = concatenate_videoclips(processed_clips, method="compose")

        # 3. Burn Subtitles on top using a custom MoviePy Pillow filter (no ImageMagick required)
        if subtitles:
            print("Video Agent: Burning subtitle overlays onto frames...")
            # Detect system fonts for subtitles
            font_paths = [
                "C:/Windows/Fonts/segoeuib.ttf",
                "C:/Windows/Fonts/calibrib.ttf",
                "C:/Windows/Fonts/arialbd.ttf"
            ]
            
            sub_font_path = None
            for fp in font_paths:
                if Path(fp).exists():
                    sub_font_path = fp
                    break
            
            # Calculate subtitle font size based on height
            font_size = int(height * 0.04)
            
            # Apply frame processor filter
            filter_fn = self._make_subtitle_filter(subtitles, width, height, sub_font_path, font_size)
            final_clip = filter_clip(final_clip, filter_fn)

        # 4. Integrate ambient Background Music
        if bg_music_path and Path(bg_music_path).exists():
            try:
                print(f"Video Agent: Mixing ambient background music: {bg_music_path}")
                music_clip = AudioFileClip(str(bg_music_path))
                
                # Loop the music to cover the video duration
                music_clip = loop_clip(music_clip, final_clip.duration)
                # Soft volume (12% volume of narration)
                music_clip = scale_volume(music_clip, 0.12)
                
                # Combine original narration audio track and background music
                combined_audio = CompositeAudioClip([final_clip.audio, music_clip])
                final_clip = set_clip_audio(final_clip, combined_audio)
            except Exception as e:
                print(f"Failed to mix background music: {e}. Outputting with narration only.")

        # 5. Export final video
        print(f"Video Agent: Exporting final video to {output_path}...")
        
        # Write video to file
        # We specify thread count, preset (ultrafast/medium), and logger
        final_clip.write_videofile(
            str(output_path),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            temp_audiofile=str(settings.OUTPUT_DIR / "temp_audio.m4a"),
            remove_temp=True
        )

        # Close clips to release file locks
        final_clip.close()
        for c in clips:
            c.close()
            
        print("Video Agent: Assembly completed.")
        return str(output_path)

    def _make_subtitle_filter(self, subtitles: List[Dict[str, Any]], width: int, height: int, 
                              font_path: str, font_size: int):
        """Create a frame filter function that overlays subtitles on the fly."""
        # Load subtitle font (fallback to default if necessary)
        if font_path:
            try:
                font = ImageFont.truetype(font_path, font_size)
            except Exception:
                font = ImageFont.load_default()
        else:
            font = ImageFont.load_default()

        # Temporary drawing surface for wrapping calculations
        calc_img = Image.new("RGBA", (1, 1))
        calc_draw = ImageDraw.Draw(calc_img)

        def filter_frame(get_frame, t):
            # Fetch base frame from video sequence at time t
            frame = get_frame(t)
            
            # Find active subtitle text at timestamp t
            active_text = ""
            for sub in subtitles:
                if sub["start"] <= t <= sub["end"]:
                    active_text = sub["text"]
                    break
            
            if not active_text:
                return frame
            
            # Convert frame (numpy array) to PIL Image
            pil_img = Image.fromarray(frame).convert("RGBA")
            draw = ImageDraw.Draw(pil_img)

            # Break text into wrapped lines fitting within 80% screen width
            max_w = int(width * 0.8)
            words = active_text.split()
            lines = []
            curr_line = []
            
            for w in words:
                test_line = " ".join(curr_line + [w])
                bbox = calc_draw.textbbox((0, 0), test_line, font=font)
                if bbox[2] - bbox[0] <= max_w:
                    curr_line.append(w)
                else:
                    if curr_line:
                        lines.append(" ".join(curr_line))
                    curr_line = [w]
            if curr_line:
                lines.append(" ".join(curr_line))

            # Draw semi-transparent subtitle backplate block for visual contrast
            line_h = font_size + 8
            total_h = len(lines) * line_h
            
            # Positioned at the bottom third
            center_y = int(height * 0.82)
            bg_y1 = center_y - total_h//2 - 6
            bg_y2 = center_y + total_h//2 + 6
            
            # Draw rounded card backdrop
            draw.rounded_rectangle(
                [int(width * 0.08), bg_y1, int(width * 0.92), bg_y2], 
                radius=8, 
                fill=(0, 0, 0, 160)
            )

            # Draw text lines centered horizontally
            curr_y = bg_y1 + 6
            for line in lines:
                bbox = draw.textbbox((0, 0), line, font=font)
                tw = bbox[2] - bbox[0]
                tx = (width - tw) // 2
                
                # Text drop shadow for maximum crispness
                draw.text((tx + 1, curr_y + 1), line, font=font, fill=(0, 0, 0, 255))
                # Text content
                draw.text((tx, curr_y), line, font=font, fill=(255, 255, 255, 255))
                curr_y += line_h

            # Convert back to standard RGB numpy array for MoviePy
            return np.array(pil_img.convert("RGB"))

        return filter_frame

    def _get_dimensions(self, aspect_ratio: str) -> Tuple[int, int]:
        if aspect_ratio == "9:16":
            return 720, 1280
        elif aspect_ratio == "1:1":
            return 1080, 1080
        else:
            return 1280, 720
