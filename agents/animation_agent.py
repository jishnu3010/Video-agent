import os
import cv2
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
from PIL import Image, ImageDraw, ImageFont

import config.settings as settings

class AnimationAgent:
    def __init__(self):
        pass

    def generate_scene_clip(self, scene_data: Dict[str, Any], duration: float, 
                            aspect_ratio: str = "16:9", output_path: Path = None) -> str:
        """
        Generate a 2D motion graphics animation clip for a single scene.
        Returns the absolute path to the generated MP4 file.
        """
        if not output_path:
            output_path = settings.OUTPUT_DIR / f"anim_{hash(str(scene_data)) & 0xffffffff}.mp4"

        # 1. Determine Dimensions
        width, height = self._get_dimensions(aspect_ratio)
        fps = 15
        total_frames = int(duration * fps)

        # 2. Font configuration
        font_paths = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            "C:/Windows/Fonts/arialbd.ttf"
        ]
        
        font_large = None
        font_small = None
        font_size_large = int(height * 0.055)
        font_size_small = int(height * 0.035)
        
        for fp in font_paths:
            try:
                font_large = ImageFont.truetype(fp, font_size_large)
                font_small = ImageFont.truetype(fp.replace("bd.ttf", ".ttf").replace("b.ttf", ".ttf"), font_size_small)
                break
            except IOError:
                continue
                
        if not font_large:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # Parse shapes/elements to draw
        shapes = scene_data.get("shapes", [])
        if not shapes:
            # Create a default shape if empty
            shapes = [{"type": "circle", "label": "Concept", "motion": "scale_up", "color": "#00E5FF"}]

        # 3. Compute layouts for the shapes (e.g. distribute horizontally)
        num_shapes = len(shapes)
        layout_positions = []
        centerY = int(height * 0.55)
        
        if num_shapes == 1:
            layout_positions.append((int(width * 0.5), centerY))
        else:
            # Spaced horizontally
            margin = int(width * 0.18)
            spacing = (width - (margin * 2)) / (num_shapes - 1)
            for i in range(num_shapes):
                x = int(margin + (i * spacing))
                layout_positions.append((x, centerY))

        # OpenCV VideoWriter Setup
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        video_writer = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

        print(f"Animation Agent: Rendering {total_frames} frames ({duration:.2f}s) to {output_path.name}")

        try:
            for f in range(total_frames):
                # Draw background (modern dark slate #0F172A)
                frame_canvas = Image.new("RGBA", (width, height), (15, 23, 42, 255))
                draw = ImageDraw.Draw(frame_canvas)
                
                # Draw abstract digital background grid
                grid_color = (30, 41, 59, 255)
                for gx in range(0, width, 60):
                    draw.line([(gx, 0), (gx, height)], fill=grid_color, width=1)
                for gy in range(0, height, 60):
                    draw.line([(0, gy), (width, gy)], fill=grid_color, width=1)

                # Draw Scene Title/Topic (collated from keywords)
                keywords = scene_data.get("keywords", [])
                title_text = " • ".join(keywords[:3]).upper() if keywords else "SYSTEM FLOW"
                draw.text((40, 40), title_text, font=font_large, fill=(0, 229, 255, 255))

                # Draw connecting lines/arrows between the shapes first, so they render behind the shapes
                for i in range(num_shapes - 1):
                    # Progress animation factor (connecting links fade in after 10 frames)
                    line_progress = min(1.0, max(0.0, (f - 10) / 15))
                    if line_progress > 0:
                        x1, y1 = layout_positions[i]
                        x2, y2 = layout_positions[i + 1]
                        
                        # Interpolated point for drawing line gradually
                        curr_x = int(x1 + (x2 - x1) * line_progress)
                        curr_y = int(y1 + (y2 - y1) * line_progress)
                        
                        draw.line([(x1, y1), (curr_x, curr_y)], fill=(51, 65, 85, int(255 * line_progress)), width=4)
                        # Draw arrow head if line is fully drawn
                        if line_progress == 1.0:
                            arrow_size = 12
                            draw.polygon([(x2 - arrow_size, y2 - arrow_size//2), 
                                          (x2, y2), 
                                          (x2 - arrow_size, y2 + arrow_size//2)], 
                                         fill=(0, 229, 255, 180))

                # Draw animated shapes
                for i, shape in enumerate(shapes):
                    stype = shape.get("type", "circle").lower()
                    label = shape.get("label", "")
                    smotion = shape.get("motion", "scale_up").lower()
                    color_hex = shape.get("color", "#00E5FF")
                    color = self._hex_to_rgba(color_hex)
                    
                    target_x, target_y = layout_positions[i]
                    
                    # Compute animation factors (scale, alpha, position offset, rotation)
                    scale = 1.0
                    alpha = 255
                    pos_x, pos_y = target_x, target_y
                    rotation = 0.0

                    # Delay shapes based on their order so they appear sequentially
                    shape_start_frame = i * 8
                    sf = f - shape_start_frame

                    if sf < 0:
                        # Shape hasn't appeared yet
                        continue
                        
                    # 1. Scale Up animation with elastic ease-out bounce
                    if smotion == "scale_up":
                        anim_dur = 12.0
                        if sf < anim_dur:
                            t = sf / anim_dur
                            # Elastic ease out formula
                            c4 = (2 * np.pi) / 3
                            scale = 1.0 + (np.power(2, -10 * t) * np.sin((t * 10 - 0.75) * c4)) if t > 0 else 0
                        else:
                            scale = 1.0

                    # 2. Fade In animation
                    elif smotion == "fade_in":
                        anim_dur = 15.0
                        if sf < anim_dur:
                            alpha = int((sf / anim_dur) * 255)
                        else:
                            alpha = 255

                    # 3. Slide Left animation (starts from right, slides in)
                    elif smotion == "slide_left":
                        anim_dur = 12.0
                        if sf < anim_dur:
                            pct = sf / anim_dur
                            # Cubic ease out
                            ease = 1 - (1 - pct) ** 3
                            pos_x = int(width + (target_x - width) * ease)
                        else:
                            pos_x = target_x

                    # 4. Rotation animation
                    elif smotion == "rotate":
                        rotation = sf * 4.0 # 4 degrees per frame

                    # Render actual shapes
                    base_radius = int(height * 0.1)
                    r = int(base_radius * scale)
                    
                    # Apply alpha color modification
                    shape_color = (color[0], color[1], color[2], int(color[3] * (alpha/255)))

                    if r > 0:
                        if stype == "circle":
                            draw.ellipse([pos_x - r, pos_y - r, pos_x + r, pos_y + r], 
                                         fill=(shape_color[0], shape_color[1], shape_color[2], 30), 
                                         outline=shape_color, width=4)
                        elif stype == "rectangle":
                            draw.rounded_rectangle([pos_x - r, pos_y - int(r*0.7), pos_x + r, pos_y + int(r*0.7)], 
                                                   radius=10, 
                                                   fill=(shape_color[0], shape_color[1], shape_color[2], 30), 
                                                   outline=shape_color, width=4)
                        elif stype in ["arrow", "line"]:
                            # Draw a stylized icon or cross within a circle
                            draw.ellipse([pos_x - r, pos_y - r, pos_x + r, pos_y + r], 
                                         fill=(shape_color[0], shape_color[1], shape_color[2], 20), 
                                         outline=shape_color, width=2)
                            # Draw inner diagonal line/gear teeth representing process
                            draw.line([(pos_x - r//2, pos_y), (pos_x + r//2, pos_y)], fill=shape_color, width=3)
                            draw.line([(pos_x, pos_y - r//2), (pos_x, pos_y + r//2)], fill=shape_color, width=3)

                        # Continuous Rotation overlay if requested
                        if smotion == "rotate" or rotation > 0:
                            # Draw tiny rotating satellites around the node
                            angle_rad = np.radians(rotation)
                            sat_x = int(pos_x + (r + 15) * np.cos(angle_rad))
                            sat_y = int(pos_y + (r + 15) * np.sin(angle_rad))
                            draw.ellipse([sat_x - 6, sat_y - 6, sat_x + 6, sat_y + 6], fill=(0, 229, 255, 200))

                        # Draw Text Label inside/below shape
                        if label:
                            # Center-aligned text
                            bbox = draw.textbbox((0, 0), label, font=font_small)
                            tw = bbox[2] - bbox[0]
                            th = bbox[3] - bbox[1]
                            
                            # If label fits inside shape, place inside, otherwise place below
                            text_y = pos_y + r + 15 if len(label) > 10 else pos_y - th//2
                            text_x = pos_x - tw//2
                            
                            draw.text((text_x, text_y), label, font=font_small, fill=(240, 240, 255, alpha))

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

    def _hex_to_rgba(self, hex_color: str, alpha: int = 255) -> Tuple[int, int, int, int]:
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 6:
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            return (r, g, b, alpha)
        return (0, 229, 255, alpha) # default cyan
