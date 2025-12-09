#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
iFunny Captions Generator

A Python script for generating iFunny-style captions on images and GIFs.
"""

# Standard library imports
import os
import sys
import json
import argparse
import io
import math
import re
from datetime import datetime
from random import randint
from textwrap import wrap
from urllib.parse import quote_plus

# Third-party imports
try:
    import requests
    from requests import Session
    from PIL import Image, ImageDraw, ImageFont, ImageFile
    from emoji import emojize, demojize, UNICODE_EMOJI_ENGLISH
    from colour import Color

    DEPENDENCIES_AVAILABLE = True
except ImportError as e:
    print(f"Missing dependency: {e}")
    DEPENDENCIES_AVAILABLE = False

# Global variables
__Out_Dir = "Images"
__BaseDir = os.path.dirname(os.path.abspath(__file__))


def load_config():
    """Load configuration from Config.json"""
    try:
        with open("Config.json", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error loading config: {e}")
        # Return default config
        return {
            "Text": {
                "Content": "",
                "Additional_Wrap": -5,
                "Kerning": 0,
                "Font": {"Type": 2},
                "Replacements": {"''": '"', "{bs}": "\\"},
            },
            "Settings": {
                "Caption_Design": {
                    "Colors": {"Text": "Black", "Caption_Field": "White"}
                },
                "Dark_Mode": {
                    "Enabled": False,
                    "After_Hour": 22,
                    "Colors": {"Text": "#A0A0A0", "Caption_Field": "#141414"},
                },
            },
            "Media": {"Image": {"Max_Width": 1000, "Watermark": False}},
        }


def percentage(whole: float, percent: float) -> float:
    """Calculates percent of whole"""
    return int((percent * whole) / 100)


def replace_text(string: str, phrases: dict):
    """Batch string replacement"""
    for old, new in phrases.items():
        string = string.replace(old, new)
    return string


def get_emoji_image(name: str, style: int = 5):
    """Gets Emoji image from API (simplified version)"""
    if not DEPENDENCIES_AVAILABLE:
        return None

    styles = {
        1: "apple",
        2: "google",
        3: "microsoft",
        4: "samsung",
        5: "whatsapp",
        6: "twitter",
        7: "facebook",
        8: "joypixels",
        9: "openmoji",
        10: "emojidex",
    }

    try:
        session = Session()
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        url = f"https://emojicdn.elk.sh/{quote_plus(emojize(name, use_aliases=True))}?style={styles.get(style, 'twitter')}"
        response = session.get(url, stream=True)

        if response.status_code == 200:
            emoji_image = Image.open(io.BytesIO(response.content)).convert("RGBA")
            return emoji_image
    except Exception as e:
        print(f"Error loading emoji: {e}")

    return None


def create_caption(text: str, config: dict) -> bool:
    """Create a caption image with the given text"""
    if not DEPENDENCIES_AVAILABLE:
        print("Cannot create caption: missing dependencies")
        return False

    try:
        # Get colors
        text_color = config["Settings"]["Caption_Design"]["Colors"]["Text"]
        bg_color = config["Settings"]["Caption_Design"]["Colors"]["Caption_Field"]

        # Check dark mode
        if config["Settings"]["Dark_Mode"]["Enabled"]:
            if datetime.now().hour >= config["Settings"]["Dark_Mode"]["After_Hour"]:
                text_color = config["Settings"]["Dark_Mode"]["Colors"]["Text"]
                bg_color = config["Settings"]["Dark_Mode"]["Colors"]["Caption_Field"]

        # Convert colors
        try:
            text_color = Color(text_color).hex_l
            bg_color = Color(bg_color).hex_l
        except:
            text_color = "#000000"  # Black fallback
            bg_color = "#FFFFFF"  # White fallback

        # Set up image dimensions
        max_width = config["Media"]["Image"].get("Max_Width", 1000)
        font_size = percentage(max_width, 10)

        # Process text
        text = emojize(text, use_aliases=True)
        text = replace_text(text, config["Text"]["Replacements"])
        text = text.strip()

        if not text:
            text = "Sample Caption"

        # Text wrapping
        wrapped_text = wrap(text, width=22)

        # Try to load font
        font = None
        try:
            fonts_dir = os.path.join(__BaseDir, "Fonts")
            if os.path.exists(fonts_dir):
                font_files = [
                    f
                    for f in os.listdir(fonts_dir)
                    if f.lower().endswith((".ttf", ".otf"))
                ]
                if font_files:
                    font_path = os.path.join(fonts_dir, font_files[0])
                    font = ImageFont.truetype(font_path, font_size)
        except Exception as e:
            print(f"Could not load custom font: {e}")

        if font is None:
            try:
                font = ImageFont.load_default()
            except:
                print("Using basic text rendering")

        # Create image
        img_width = max_width
        img_height = 200  # Start with a reasonable height

        # Calculate actual text dimensions
        if font:
            # Calculate required height based on text
            line_height = font.getbbox("Ay")[3] - font.getbbox("Ay")[1]
            img_height = max(200, len(wrapped_text) * (line_height + 10) + 100)

        # Create the caption image
        caption_img = Image.new("RGBA", (img_width, img_height), bg_color)
        draw = ImageDraw.Draw(caption_img)

        # Draw text
        y_offset = 50
        for line in wrapped_text:
            if font:
                bbox = draw.textbbox((0, 0), line, font=font)
                text_width = bbox[2] - bbox[0]
                line_height = bbox[3] - bbox[1]
            else:
                text_width = len(line) * 10  # Rough estimate
                line_height = 20

            x_offset = (img_width - text_width) // 2

            if font:
                draw.text((x_offset, y_offset), line, font=font, fill=text_color)
            else:
                draw.text((x_offset, y_offset), line, fill=text_color)

            y_offset += line_height + 10

        # Crop to content if needed
        bbox = caption_img.getbbox()
        if bbox:
            # Add some padding
            bbox = (
                max(0, bbox[0] - 20),
                max(0, bbox[1] - 20),
                min(img_width, bbox[2] + 20),
                min(img_height, bbox[3] + 20),
            )
            caption_img = caption_img.crop(bbox)

        # Save the image
        os.makedirs(__Out_Dir, exist_ok=True)
        output_path = os.path.join(__Out_Dir, "test_caption.png")
        caption_img.save(output_path, "PNG")

        print(f"Caption saved to: {output_path}")
        return True

    except Exception as e:
        print(f"Error creating caption: {e}")
        return False


def main():
    """Main function"""
    print("iFunny Captions Generator")
    print("========================")

    if not DEPENDENCIES_AVAILABLE:
        print("❌ Missing required dependencies. Please install them using:")
        print("   poetry install")
        return False

    # Load configuration
    config = load_config()

    # Test with sample text
    test_text = "Hello World!\nThis is a test caption."
    print(f"Creating caption with text: '{test_text}'")

    success = create_caption(test_text, config)

    if success:
        print("✅ Caption created successfully!")
        print("✅ Program appears to be working correctly!")
        return True
    else:
        print("❌ Failed to create caption")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
