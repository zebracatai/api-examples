"""Seedance 2.0 Fast: action and stylized motion, faster than Seedance 2.0.

python seedance-2.0-fast.py                 # its price; spends nothing
python seedance-2.0-fast.py --max-usd 15     # makes it when the price is $15 or less
"""

from one_model import run

MODEL = "seedance-2.0-fast"
REQUEST = {
    "model": MODEL,
    "prompt": "A dancer in a red coat spins on a rooftop at sunset, the camera circles the other way",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
