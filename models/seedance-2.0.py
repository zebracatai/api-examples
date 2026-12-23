"""Seedance 2.0: complex action and physics in sharp detail.

python seedance-2.0.py                 # its price; spends nothing
python seedance-2.0.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "seedance-2.0"
REQUEST = {
    "model": MODEL,
    "prompt": "A surfer cuts across a breaking wave, spray in slow motion, camera low on the water",
    "seconds": 5,
    "aspect_ratio": "16:9",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
