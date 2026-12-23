"""HappyWan: everyday scenes at 480p, also from one start frame (add it as `refs`).

python happy-wan.py                 # its price; spends nothing
python happy-wan.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "happy-wan"
REQUEST = {
    "model": MODEL,
    "prompt": "A cat stretches on a sunny windowsill and jumps down, handheld shot",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
