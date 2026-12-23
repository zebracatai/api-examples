"""ElevenLabs Music: an original music track, with or without vocals.

python elevenlabs-music.py                 # its price; spends nothing
python elevenlabs-music.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "ElevenLabs Music"
REQUEST = {
    "description": "Warm lo-fi beat with soft piano, relaxed, for a cooking video",
    "seconds": 45,
    "instrumental": True,
}

if __name__ == "__main__":
    run("generate_music", MODEL, REQUEST)
