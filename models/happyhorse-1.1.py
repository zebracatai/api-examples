"""HappyHorse 1.1: everyday b-roll that follows your reference pictures (add `refs`).

python happyhorse-1.1.py                 # its price; spends nothing
python happyhorse-1.1.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "happyhorse-1.1"
REQUEST = {
    "model": MODEL,
    "prompt": "Hands wrap a small gift box in brown paper and tie it with string, top-down view",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
