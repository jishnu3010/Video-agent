import os
from pathlib import Path
from PIL import Image, ImageDraw

def generate_default_assets(assets_dir: Path):
    """Generate default image assets if they do not exist in the assets directory."""
    assets_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Notebook Background
    bg_path = assets_dir / "notebook_bg.png"
    if not bg_path.exists():
        # Soft, premium cream-colored background
        width, height = 1280, 720
        image = Image.new("RGBA", (width, height), (252, 252, 249, 255))
        draw = ImageDraw.Draw(image)
        
        # Draw horizontal light blue lines (spaced 40px apart)
        line_color = (220, 230, 242, 255)
        for y in range(80, height, 40):
            draw.line([(0, y), (width, y)], fill=line_color, width=1)
            
        # Draw vertical red margin line
        margin_color = (255, 180, 180, 255)
        draw.line([(120, 0), (120, height)], fill=margin_color, width=2)
        
        image.save(bg_path, "PNG")
        print(f"Generated default notebook background: {bg_path}")
        
    # 2. Hand holding a marker
    hand_path = assets_dir / "hand.png"
    if not hand_path.exists():
        # Create a 256x256 transparent image
        size = 256
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Draw a marker pointing to top-left (20, 20)
        # Tip of marker is at (20, 20)
        draw.polygon([(20, 20), (35, 10), (45, 20), (30, 30)], fill=(30, 30, 30, 255)) # Tip cap
        # Marker body extending down-right
        draw.polygon([(35, 25), (45, 15), (120, 90), (110, 100)], fill=(80, 80, 80, 255))
        # Marker colored cap (blue pen)
        draw.polygon([(110, 80), (120, 70), (140, 90), (130, 100)], fill=(30, 120, 240, 255))
        
        # Hand holding the marker
        # Hand sleeve/cuff
        draw.ellipse([100, 100, 220, 220], fill=(220, 200, 180, 255)) # Skin/flesh palm
        # Fingers wrapping marker
        draw.chord([90, 80, 140, 130], start=45, end=225, fill=(210, 190, 170, 255))
        draw.ellipse([110, 90, 135, 115], fill=(200, 180, 160, 255))
        # Sleeve
        draw.polygon([(160, 160), (240, 240), (250, 210), (190, 130)], fill=(60, 90, 140, 255))
        
        image.save(hand_path, "PNG")
        print(f"Generated default hand: {hand_path}")

    # 3. Eraser
    eraser_path = assets_dir / "eraser.png"
    if not eraser_path.exists():
        # Create a rectangular eraser (120x60)
        w, h = 120, 60
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        
        # Wood block (top)
        draw.rounded_rectangle([5, 5, w-5, h-25], radius=5, fill=(139, 90, 43, 255), outline=(100, 60, 30, 255), width=2)
        # Eraser felt (bottom)
        draw.rounded_rectangle([5, h-25, w-5, h-5], radius=3, fill=(60, 60, 60, 255))
        
        image.save(eraser_path, "PNG")
        print(f"Generated default eraser: {eraser_path}")

    # 4. Marker Icon
    marker_path = assets_dir / "marker.png"
    if not marker_path.exists():
        # 64x64 simple marker icon
        size = 64
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        # Slanted pen body
        draw.polygon([(5, 50), (15, 60), (55, 20), (45, 10)], fill=(50, 50, 50, 255))
        # Pen tip
        draw.polygon([(5, 50), (15, 60), (2, 62)], fill=(30, 120, 240, 255))
        # Cap/Ring
        draw.polygon([(45, 10), (55, 20), (58, 17), (48, 7)], fill=(30, 120, 240, 255))
        
        image.save(marker_path, "PNG")
        print(f"Generated default marker icon: {marker_path}")

if __name__ == "__main__":
    from pathlib import Path
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    generate_default_assets(assets_dir)
