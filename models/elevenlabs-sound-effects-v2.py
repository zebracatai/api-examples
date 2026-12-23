"""ElevenLabs Sound Effects v2: one sound effect from a description.

python elevenlabs-sound-effects-v2.py                 # its price; spends nothing
python elevenlabs-sound-effects-v2.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "ElevenLabs Sound Effects v2"
REQUEST = {
    "description": "A heavy wooden door creaks open slowly",
    "seconds": 4,
}

if __name__ == "__main__":
    run("generate_sound_effect", MODEL, REQUEST)
