"""MiniMax H3 Max: lifelike people who talk.

python minimax-h3-max.py                 # its price; spends nothing
python minimax-h3-max.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "minimax-h3-max"
REQUEST = {
    "model": MODEL,
    "prompt": 'A baker in a flour-dusted apron looks at the camera and says: "The first loaf is always mine."',
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
