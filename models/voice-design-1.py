"""Voice design: a new narrator voice from a description, with 3 candidates to choose from.

python voice-design-1.py                 # its price; spends nothing
python voice-design-1.py --max-usd 5     # makes it when the price is $5 or less
"""

from one_model import run

MODEL = "voice-design-1"
REQUEST = {
    "description": "A warm, unhurried narrator in her fifties",
    "language": "en",
}

if __name__ == "__main__":
    run("design_voice", MODEL, REQUEST)
