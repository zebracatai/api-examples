"""Happy Horse: everyday b-roll and establishing shots.

python happyhorse-1.0.py                 # its price; spends nothing
python happyhorse-1.0.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "happyhorse-1.0"
REQUEST = {
    "model": MODEL,
    "prompt": "Morning traffic crosses a bridge over a wide river, wide static shot, soft haze",
    "seconds": 5,
    "aspect_ratio": "16:9",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
