import os
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
from PIL import Image, ImageDraw, ImageFont

import config.settings as settings

class WhiteboardAgent:
    def __init__(self):
        pass

    def generate_scene_clip(self, scene_data: Dict[str, Any], duration: float, 
                            aspect_ratio: str = "16:9", output_path: Path = None) -> str:
        """
        Generate a whiteboard drawing animation clip for a single scene.
        Returns the absolute path to the generated MP4 file.
        """
        if not output_path:
            output_path = settings.OUTPUT_DIR / f"whiteboard_{hash(str(scene_data)) & 0xffffffff}.mp4"

        # 1. Determine Dimensions
        width, height = self._get_dimensions(aspect_ratio)
        fps = 15
        total_frames = int(duration * fps)

        # 2. Setup Assets
        bg_path = settings.ASSETS_DIR / "notebook_bg.png"
        hand_path = settings.ASSETS_DIR / "hand.png"
        eraser_path = settings.ASSETS_DIR / "eraser.png"

        # Load images or create defaults if missing
        if not bg_path.exists() or not hand_path.exists() or not eraser_path.exists():
            from utils.asset_generator import generate_default_assets
            generate_default_assets(settings.ASSETS_DIR)

        # Load PIL image for background and resize to target size
        bg_img = Image.open(bg_path).convert("RGBA")
        if bg_img.size != (width, height):
            bg_img = bg_img.resize((width, height), Image.Resampling.LANCZOS)

        # Load hand and eraser
        hand_img = Image.open(hand_path).convert("RGBA")
        # Resize hand to fit screen size nicely
        hand_size = int(height * 0.35) # scale based on screen height
        hand_img = hand_img.resize((hand_size, hand_size), Image.Resampling.LANCZOS)
        
        eraser_img = Image.open(eraser_path).convert("RGBA")
        eraser_w = int(width * 0.12)
        eraser_h = int(eraser_w * 0.5)
        eraser_img = eraser_img.resize((eraser_w, eraser_h), Image.Resampling.LANCZOS)

        # 3. Text & Font setup
        font_paths = [
            "C:/Windows/Fonts/segoesc.ttf",  # Segoe Script (handwritten)
            "C:/Windows/Fonts/comic.ttf",    # Comic Sans
            "C:/Windows/Fonts/arial.ttf"     # Standard fallback
        ]
        
        font = None
        font_size = int(height * 0.065)
        for fp in font_paths:
            try:
                font = ImageFont.truetype(fp, font_size)
                break
            except IOError:
                continue
        if not font:
            font = ImageFont.load_default()

        # Keywords to draw
        keywords = scene_data.get("keywords", [])
        if not keywords:
            keywords = [settings.DEFAULT_LLM_PROVIDER.upper()]
            
        # Limit keywords count
        keywords = keywords[:4]

        # Define writing positions
        line_height = int(font_size * 1.5)
        start_x = int(width * 0.15)
        start_y = int(height * 0.22)
        
        lines_info = []
        for i, text in enumerate(keywords):
            y_pos = start_y + (i * line_height)
            lines_info.append({"text": text, "x": start_x, "y": y_pos})

        # Calculate character breakdown
        characters = []
        for line_idx, line in enumerate(lines_info):
            text = line["text"]
            x = line["x"]
            y = line["y"]
            
            # Estimate coordinates for each character using PIL textbox widths
            # This allows the hand to smoothly follow the cursor
            temp_img = Image.new("RGBA", (1, 1))
            temp_draw = ImageDraw.Draw(temp_img)
            
            for char_idx in range(len(text)):
                sub_str = text[:char_idx + 1]
                bbox = temp_draw.textbbox((0, 0), sub_str, font=font)
                char_width = bbox[2] - bbox[0]
                char_x = x + char_width
                
                characters.append({
                    "char": text[char_idx],
                    "line_idx": line_idx,
                    "x": char_x,
                    "y": y
                })

        # 4. Timeline phase allocation
        # Writing takes 65%, Resting takes 20%, Erasing takes 15%
        write_frames = int(total_frames * 0.65)
        rest_frames = int(total_frames * 0.20)
        erase_frames = total_frames - write_frames - rest_frames

        # Create OpenCV VideoWriter
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        video_writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

        print(f"Whiteboard Agent: Rendering {total_frames} frames ({duration:.2f}s) to {output_path.name}")

        try:
            for f in range(total_frames):
                # We work on a copy of the notebook background
                frame_canvas = bg_img.copy()
                draw = ImageDraw.Draw(frame_canvas)

                hand_pos = None
                is_erasing = False
                erase_progress = 0.0

                if f < write_frames:
                    # Phase 1: Writing
                    # Determine how many characters are written
                    pct = f / write_frames
                    chars_to_draw = int(len(characters) * pct)
                    chars_to_draw = min(chars_to_draw, len(characters))
                    
                    # Draw completed characters
                    current_line = 0
                    current_line_text = ""
                    for idx in range(chars_to_draw):
                        char_info = characters[idx]
                        line_idx = char_info["line_idx"]
                        if line_idx != current_line:
                            # Draw finished line
                            draw.text((lines_info[current_line]["x"], lines_info[current_line]["y"]), 
                                      current_line_text, font=font, fill=(20, 20, 30, 255))
                            current_line = line_idx
                            current_line_text = ""
                        current_line_text += char_info["char"]
                    
                    # Draw current incomplete line
                    if current_line_text:
                        draw.text((lines_info[current_line]["x"], lines_info[current_line]["y"]), 
                                  current_line_text, font=font, fill=(20, 20, 30, 255))

                    # Position hand at the current character being written
                    if chars_to_draw > 0 and chars_to_draw < len(characters):
                        active_char = characters[chars_to_draw]
                        hand_pos = (active_char["x"], active_char["y"])
                    elif len(characters) > 0:
                        # Hand at the end of the last character
                        last_char = characters[-1]
                        hand_pos = (last_char["x"], last_char["y"])
                    else:
                        hand_pos = (start_x, start_y)

                elif f < (write_frames + rest_frames):
                    # Phase 2: Resting/Still (Draw all text, move hand down-right out of the way)
                    for line in lines_info:
                        draw.text((line["x"], line["y"]), line["text"], font=font, fill=(20, 20, 30, 255))
                    
                    # Interpolate hand moving to the bottom right rest position
                    rest_pct = (f - write_frames) / rest_frames
                    if len(characters) > 0:
                        start_hand = (characters[-1]["x"], characters[-1]["y"])
                    else:
                        start_hand = (start_x, start_y)
                    
                    end_hand = (width - 100, height - 100)
                    hx = int(start_hand[0] + (end_hand[0] - start_hand[0]) * rest_pct)
                    hy = int(start_hand[1] + (end_hand[1] - start_hand[1]) * rest_pct)
                    hand_pos = (hx, hy)

                else:
                    # Phase 3: Erasing
                    is_erasing = True
                    erase_pct = (f - (write_frames + rest_frames)) / erase_frames
                    
                    # Sweep horizontal eraser from left margin (x=100) to right margin (x=width-100)
                    erase_x = int(100 + (width - 150) * erase_pct)
                    
                    # Draw text that has NOT been erased yet (anything to the right of the eraser)
                    # We can use a simple clipping mask. In PIL, we can draw the full text,
                    # then draw over the left side using the background color (since it's lined background,
                    # we can crop from the clean background and paste it, erasing text perfectly!)
                    
                    # Draw full text first
                    for line in lines_info:
                        draw.text((line["x"], line["y"]), line["text"], font=font, fill=(20, 20, 30, 255))
                    
                    # Paste clean background over the erased area (x from 0 to erase_x)
                    crop_box = (0, 0, erase_x, height)
                    clean_bg_strip = bg_img.crop(crop_box)
                    frame_canvas.paste(clean_bg_strip, (0, 0))

                    # Eraser position
                    # Wave eraser up and down slightly as it sweeps right
                    eraser_y = int(height * 0.45 + np.sin(erase_pct * np.pi * 5) * 60)
                    eraser_pos = (erase_x, eraser_y)

                # Composite Hand / Eraser
                if is_erasing:
                    # Paste Eraser image
                    ex, ey = eraser_pos
                    # Offset eraser so center is at eraser_pos
                    frame_canvas.paste(eraser_img, (ex - eraser_w//2, ey - eraser_h//2), eraser_img)
                elif hand_pos:
                    hx, hy = hand_pos
                    # Offset hand image so that the marker tip (which we designed at 20, 20 in hand.png)
                    # is exactly pointing to the current writing coordinates (hx, hy)
                    # Hand image size is hand_size x hand_size
                    # Tip offset is roughly (hand_size * 20/256, hand_size * 20/256)
                    tip_offset_x = int(hand_size * (20 / 256))
                    tip_offset_y = int(hand_size * (20 / 256))
                    paste_x = hx - tip_offset_x
                    paste_y = hy - tip_offset_y
                    
                    # Ensure within bounds safely using clipping paste
                    frame_canvas.paste(hand_img, (paste_x, paste_y), hand_img)

                # Convert PIL (RGBA) to OpenCV (BGR)
                frame_np = np.array(frame_canvas)
                frame_bgr = cv2.cvtColor(frame_np, cv2.COLOR_RGBA2BGR)
                
                video_writer.write(frame_bgr)
                
        finally:
            video_writer.release()

        return str(output_path)

    def _get_dimensions(self, aspect_ratio: str) -> Tuple[int, int]:
        if aspect_ratio == "9:16":
            return 720, 1280
        elif aspect_ratio == "1:1":
            return 1080, 1080
        else:
            return 1280, 720
