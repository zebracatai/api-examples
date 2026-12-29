"""FLUX 3 Video: long, held shots with rich detail.

python flux-3-video.py                 # its price; spends nothing
python flux-3-video.py --max-usd 10     # makes it when the price is $10 or less
"""

from one_model import run

MODEL = "flux-3-video"
REQUEST = {
    "model": MODEL,
    "prompt": "A watchmaker sets a tiny gear with tweezers, extreme close-up, one steady shot",
    "seconds": 5,
    "aspect_ratio": "16:9",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
