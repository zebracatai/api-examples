"""MiniMax H3 Max Turbo: lifelike talking people, filmed faster than on H3 Max.

python minimax-h3-max-turbo.py                 # its price; spends nothing
python minimax-h3-max-turbo.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "minimax-h3-max-turbo"
REQUEST = {
    "model": MODEL,
    "prompt": 'A gardener kneels by a tomato plant, looks up and says: "Water the roots, never the leaves."',
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
