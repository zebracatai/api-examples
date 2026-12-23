"""Nano Banana 2 Lite: detailed pictures, also drawn from up to 4 of yours (add `refs`).

python nano-banana-2-lite.py                 # its price; spends nothing
python nano-banana-2-lite.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "nano-banana-2-lite"
REQUEST = {
    "model": MODEL,
    "prompt": "A sunlit kitchen at 6 am, steam over a coffee cup, film photo",
    "aspect_ratio": "1:1",
}

if __name__ == "__main__":
    run("create_image", MODEL, REQUEST)
