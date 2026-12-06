r"""
CLI script to import real aligned human portraits from the Kaggle CelebA
dataset into the Criminal Face Identification System (CFIS).

Usage:
    python scripts\import_celeba.py "D:\MSCS Stuff\kisomose\OOP" --count 20
"""

import argparse
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from cfis.processing.celeba_importer import CelebADatasetImporter
from cfis.services.identification_engine import IdentificationEngine


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Import curated frontal CelebA portraits into CFIS."
    )
    parser.add_argument(
        "celeba_dir",
        help="Root directory containing img_align_celeba and CelebA CSV files.",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=20,
        help="Number of diverse frontal portraits to import (default: 20).",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append to existing records instead of replacing synthetic ones.",
    )
    args = parser.parse_args(argv)

    data_dir = os.path.join(PROJECT_ROOT, "data")
    engine = IdentificationEngine(data_dir=data_dir, auto_seed=True)
    admin = engine.authenticate("admin", "admin123")

    importer = CelebADatasetImporter(args.celeba_dir)
    records = importer.import_into_engine(
        engine=engine,
        acting_user=admin,
        count=args.count,
        replace_existing=(not args.append),
    )

    stats = engine.db.get_statistics()
    print("Successfully imported {0} real CelebA portraits!".format(len(records)))
    print(
        "Database totals -> Suspects: {0}, Facial Slices: {1}".format(
            stats["criminals"], stats["slices"]
        )
    )
    for rec in records[:5]:
        print(
            "  - {0} | {1:<18} | {2:<6} | {3}".format(
                rec.criminal_id, rec.full_name, rec.gender, rec.crime_category
            )
        )
    if len(records) > 5:
        print("  ... and {0} more enrolled real portraits.".format(len(records) - 5))
    return 0


if __name__ == "__main__":
    sys.exit(main())
