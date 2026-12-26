"""Runs ../code/scripts/groundtruth.py unchanged, with its portal cache in --cache instead of ../code/.cache. Every answer is asked from the city again.

    python p67_gold.py CACHE_FOLDER <flags of groundtruth.py>"""
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code/scripts"))
import datasets  # noqa: E402

datasets.SocrataClient = functools.partial(datasets.SocrataClient, cache_dir=Path(sys.argv.pop(1)))
import groundtruth  # noqa: E402

sys.exit(groundtruth._cli())
