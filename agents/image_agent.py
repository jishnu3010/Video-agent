import os
import requests
from pathlib import Path
from typing import Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont
from openai import OpenAI

import config.settings as settings

class ImageAgent:
    def __init__(self):
        pass

    def generate_image(self, prompt: str, scene_keywords: list = None, aspect_ratio: str = "16:9", 
                       provider: str = None, output_path: Path = None) -> str:
        """
        Generate or fetch an image.
        Returns the absolute file path to the generated image.
        """
        if not provider:
            provider = settings.DEFAULT_IMAGE_PROVIDER
        if not scene_keywords:
            scene_keywords = []
        
        # Determine width and height based on aspect ratio
        width, height = self._get_dimensions(aspect_ratio)

        if not output_path:
            output_path = settings.OUTPUT_DIR / f"img_{hash(prompt) & 0xffffffff}.png"

        image_file = None

        # Call DALL-E
        if provider == "dalle" and settings.OPENAI_API_KEY:
            try:
                print(f"Generating DALL-E image for prompt: '{prompt}'")
                image_file = self._call_dalle(prompt, width, height, output_path)
            except Exception as e:
                print(f"DALL-E generation failed: {e}. Falling back to local gradient renderer.")
                provider = "local"

        # Local Generator Fallback
        if not image_file or provider == "local":
            try:
                print(f"Generating local typography card for: {scene_keywords or prompt}")
                image_file = self._call_local_renderer(prompt, scene_keywords, width, height, output_path)
            except Exception as e:
                print(f"Local renderer failed: {e}. Generating blank canvas.")
                image_file = self._generate_blank_canvas(width, height, output_path)

        return str(image_file)

    def _get_dimensions(self, aspect_ratio: str) -> Tuple[int, int]:
        if aspect_ratio == "9:16":
            return 720, 1280  # Portrait (Shorts)
        elif aspect_ratio == "1:1":
            return 1080, 1080  # Square
        else:
            return 1280, 720  # Landscape (16:9 HD)

    def _call_dalle(self, prompt: str, width: int, height: int, output_path: Path) -> Path:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
        # DALL-E 3 only supports square (1024x1024), wide (1792x1024), or vertical (1024x1792)
        # Map our dimensions to DALL-E 3 support:
        size = "1024x1024"
        if width > height:
            size = "1792x1024"
        elif height > width:
            size = "1024x1792"

        response = client.images.generate(
            model="dall-e-3",
            prompt=f"Educational and modern flat design vector illustration, clean lines, professional presentation style. Topic: {prompt}",
            n=1,
            size=size,
            quality="standard"
        )
        
        image_url = response.data[0].url
        img_data = requests.get(image_url).content
        with open(output_path, "wb") as f:
            f.write(img_data)
        
        # Resize if dimensions differ slightly
        img = Image.open(output_path)
        if img.size != (width, height):
            img = img.resize((width, height), Image.Resampling.LANCZOS)
            img.save(output_path)
            
        return output_path

    def _call_local_renderer(self, prompt: str, keywords: list, width: int, height: int, output_path: Path) -> Path:
        """
        Generate a premium typography card slide using gradients, border cards, 
        and clean text wrapping. Uses default Windows fonts if available.
        """
        # Create gradient canvas
        image = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(image)

        # Draw a beautiful diagonal gradient (deep ocean blue-purple theme)
        color_start = (18, 24, 48, 255)  # Dark Blue-Grey
        color_end = (38, 50, 96, 255)    # Slate Blue
        
        for y in range(height):
            # Interp factor
            r = int(color_start[0] + (color_end[0] - color_start[0]) * (y / height))
            g = int(color_start[1] + (color_end[1] - color_start[1]) * (y / height))
            b = int(color_start[2] + (color_end[2] - color_start[2]) * (y / height))
            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

        # Attempt to load premium Windows fonts, else fallback
        font_paths = [
            "C:/Windows/Fonts/segoeuib.ttf",  # Segoe UI Bold
            "C:/Windows/Fonts/calibrib.ttf",  # Calibri Bold
            "C:/Windows/Fonts/arialbd.ttf"    # Arial Bold
        ]
        
        font_title = None
        font_body = None
        font_keyword = None
        
        for fp in font_paths:
            try:
                font_title = ImageFont.truetype(fp, int(height * 0.07))
                font_body = ImageFont.truetype(fp.replace("bd.ttf", ".ttf").replace("b.ttf", ".ttf"), int(height * 0.045))
                font_keyword = ImageFont.truetype(fp, int(height * 0.05))
                break
            except IOError:
                continue
                
        if not font_title:
            font_title = ImageFont.load_default()
            font_body = ImageFont.load_default()
            font_keyword = ImageFont.load_default()

        # Draw card border (glassmorphism overlay)
        card_margin = int(width * 0.08)
        card_coords = [card_margin, card_margin, width - card_margin, height - card_margin]
        draw.rounded_rectangle(card_coords, radius=15, fill=(255, 255, 255, 12), outline=(255, 255, 255, 40), width=2)
        
        # Left Accent Bar
        accent_color = (0, 229, 255, 255) # Bright Cyan
        draw.rounded_rectangle([card_margin + 15, card_margin + 20, card_margin + 23, height - card_margin - 20], radius=4, fill=accent_color)

        # Render Title/Keywords
        title_text = "AI VIDEO VISUAL"
        if keywords:
            title_text = " • ".join(keywords[:3]).upper()
        
        # Position Title
        tx, ty = card_margin + 45, card_margin + 40
        draw.text((tx, ty), title_text, font=font_title, fill=accent_color)

        # Wrap visual prompt text
        body_text = prompt
        # Trim description if too long
        if len(body_text) > 180:
            body_text = body_text[:177] + "..."
            
        wrapped_lines = self._wrap_text(body_text, font_body, width - (card_margin * 2) - 100)
        
        # Draw wrapped lines
        by = ty + int(height * 0.15)
        for line in wrapped_lines:
            draw.text((tx, by), line, font=font_body, fill=(240, 240, 245, 255))
            # Calculate height using textbbox
            bbox = draw.textbbox((tx, by), line, font=font_body)
            by += (bbox[3] - bbox[1]) + 15

        # Render decorative graphic shapes on the right if landscape
        if width > height:
            # Drawing dynamic background rings/elements
            rx, ry = int(width * 0.8), int(height * 0.5)
            draw.ellipse([rx - 60, ry - 60, rx + 60, ry + 60], outline=(0, 229, 255, 30), width=3)
            draw.ellipse([rx - 30, ry - 30, rx + 30, ry + 30], outline=(150, 0, 255, 50), width=2)
            draw.regular_polygon((rx, ry, 15), 3, rotation=45, fill=(255, 255, 255, 15))

        image.save(output_path, "PNG")
        return output_path

    def _generate_blank_canvas(self, width: int, height: int, output_path: Path) -> Path:
        image = Image.new("RGBA", (width, height), (30, 30, 40, 255))
        image.save(output_path, "PNG")
        return output_path

    def _wrap_text(self, text: str, font, max_width: int) -> list:
        """Helper function to wrap text inside a given width bounds."""
        words = text.split()
        lines = []
        current_line = []
        
        # Temporary image to use textbbox
        temp_img = Image.new("RGBA", (1, 1))
        temp_draw = ImageDraw.Draw(temp_img)

        for word in words:
            test_line = ' '.join(current_line + [word])
            bbox = temp_draw.textbbox((0, 0), test_line, font=font)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                
        if current_line:
            lines.append(' '.join(current_line))
            
        return lines
