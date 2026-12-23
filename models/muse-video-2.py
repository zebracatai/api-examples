"""Muse Video 2: everyday scenes with their own sound at 720p, also from your pictures (add `refs`).

python muse-video-2.py                 # its price; spends nothing
python muse-video-2.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "muse-video-2"
REQUEST = {
    "model": MODEL,
    "prompt": "A cyclist rings the bell and rolls down a cobbled lane past a flower stall",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
