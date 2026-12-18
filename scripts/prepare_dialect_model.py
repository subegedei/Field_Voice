"""Download the selected pinned weights and convert them; never trains a model."""

import argparse
from pathlib import Path

from fieldvoice.stt.model_setup import prepare_model

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--models-root", type=Path, default=Path("models"))
    args = parser.parse_args()
    prepare_model(args.models_root)
