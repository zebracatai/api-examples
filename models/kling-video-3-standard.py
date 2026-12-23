"""Kling 3.0 Standard: stylized b-roll.

python kling-video-3-standard.py                 # its price; spends nothing
python kling-video-3-standard.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "kling-video-3-standard"
REQUEST = {
    "model": MODEL,
    "prompt": "Paper lanterns drift up over a night market, shallow depth of field, slow tilt up",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
