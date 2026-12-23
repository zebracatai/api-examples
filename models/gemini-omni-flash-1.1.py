"""Gemini Omni Flash 1.1: everyday scenes with natural sound.

python gemini-omni-flash-1.1.py                 # its price; spends nothing
python gemini-omni-flash-1.1.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "gemini-omni-flash-1.1"
REQUEST = {
    "model": MODEL,
    "prompt": "Rain taps on a tent at dusk, a kettle starts to whistle on a camping stove, slow push in",
    "seconds": 5,
    "aspect_ratio": "9:16",
}

if __name__ == "__main__":
    run("create_clip", MODEL, REQUEST)
