"""Grok Imagine 1.5: fast cuts and talking scenes with their own sound.

python grok-imagine-1.5.py                 # its price; spends nothing
python grok-imagine-1.5.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "grok-imagine-1.5"
REQUEST = {
    "model": MODEL,
    "prompt": 'A street reporter with a microphone turns to the camera and says: "You will not believe this queue."',
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
