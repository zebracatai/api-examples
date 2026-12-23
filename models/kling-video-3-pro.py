"""Kling 3.0 Pro: cinematic, stylized hero shots.

python kling-video-3-pro.py                 # its price; spends nothing
python kling-video-3-pro.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "kling-video-3-pro"
REQUEST = {
    "model": MODEL,
    "prompt": "A lone lighthouse in a storm, waves breaking over the rocks, low aerial orbit, cold blue light",
    "seconds": 5,
    "aspect_ratio": "16:9",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
