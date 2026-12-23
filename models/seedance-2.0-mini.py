"""Seedance 2.0 Mini: action b-roll.

python seedance-2.0-mini.py                 # its price; spends nothing
python seedance-2.0-mini.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "seedance-2.0-mini"
REQUEST = {
    "model": MODEL,
    "prompt": "A skateboarder drops into an empty concrete bowl, tracking shot from behind",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
