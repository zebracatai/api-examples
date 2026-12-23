"""FLUX.2 klein: quick drafts and simple pictures, on every plan.

python flux-2-klein.py                 # its price; spends nothing
python flux-2-klein.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "flux-2-klein"
REQUEST = {
    "model": MODEL,
    "prompt": "A paper boat on a puddle, flat illustration, two colours",
    "aspect_ratio": "1:1",
}

if __name__ == "__main__":
    run("create_image", MODEL, REQUEST)
