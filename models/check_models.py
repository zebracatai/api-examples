"""Compare the examples in this folder with the models the live API lists. Needs no key and spends nothing.

    python check_models.py

It reads the price list the API publishes (https://api.zebracat.ai/docs/guides/models.md). With ZEBRACAT_API_KEY set
it also reads GET /media/models, the image and clip models with what your plan may use. Exit codes: 0 every model has
its example and every example its model, 1 they differ or a list could not be read.
"""

import importlib.util
import os
import sys
import urllib.request
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
SHARED = {"one_model.py", "check_models.py"}
# The first column of each model table in the price list.
MODEL_COLUMNS = {"`model`", "Voice", "Model"}


def examples():
    """{model: (file name, module)} of every example."""
    found = {}
    for path in sorted(FOLDER.glob("*.py")):
        if path.name in SHARED:
            continue
        spec = importlib.util.spec_from_file_location(path.stem, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        found[module.MODEL] = (path.name, module)
    return found


def listed_models(markdown):
    """The model ids in the price list's tables; a model listed without an id is named by its first cell."""
    models, in_table = [], False
    for line in markdown.splitlines():
        if not line.startswith("|"):
            in_table = False
            continue
        first = line.split("|")[1].strip()
        if first in MODEL_COLUMNS:
            in_table = True
        elif in_table and not first.startswith("---"):
            models.append(first.split("`")[1] if "`" in first else first)
    return models


def compare(label, listed, have):
    missing = [model for model in listed if model not in have]
    extra = [model for model in have if model not in listed]
    print(f"{label}: {len(listed)} models, {len(have)} examples, {len(missing)} missing, {len(extra)} extra")
    for model in missing:
        print(f"  missing: {model}")
    for model in extra:
        print(f"  extra: {model}")
    return bool(listed) and not missing and not extra


def main():
    base = (os.environ.get("ZEBRACAT_BASE_URL") or "https://api.zebracat.ai").rstrip("/")
    with urllib.request.urlopen(f"{base}/docs/guides/models.md", timeout=30) as answer:
        listed = listed_models(answer.read().decode())
    have = examples()
    same = compare("Price list", listed, list(have))

    if os.environ.get("ZEBRACAT_API_KEY"):
        from zebracat import Zebracat

        media = Zebracat().list_media_models()
        rows = media["image"]["models"] + media["clip"]["models"]
        media_examples = [model for model, (_, module) in have.items() if "model" in module.REQUEST]
        same = compare("GET /media/models", [row["key"] for row in rows], media_examples) and same
        for row in rows:
            if not row["selectable"]:
                print(f"  not on your plan: {row['key']}")
    return 0 if same else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as err:  # an unreadable list must not look like a match
        print(f"The model list could not be read: {err}", file=sys.stderr)
        sys.exit(1)
