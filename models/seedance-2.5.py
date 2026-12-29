"""Seedance 2.5: multi-shot action with real physics, and long clips.

python seedance-2.5.py                 # its price; spends nothing
python seedance-2.5.py --max-usd 15     # makes it when the price is $15 or less
"""

from one_model import run

MODEL = "seedance-2.5"
REQUEST = {
    "model": MODEL,
    "prompt": "A rally car slides through a muddy corner, then a close-up of the wheel throwing dirt",
    "seconds": 5,
    "aspect_ratio": "16:9",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
