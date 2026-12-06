"""
Entry point for the Criminal Face Identification System (CFIS).

Usage:
    python main.py          -> Launches the interactive Tkinter forensic dashboard.
    python main.py --demo   -> Runs the CLI OOP Milestones 1-5 demonstration suite.
    python main.py --seed   -> Ensures the SQLite database & sample portraits are seeded.
"""

import argparse
import os
import sys

from cfis.services.identification_engine import IdentificationEngine


def get_default_data_dir():
    """Return the local data storage directory inside the project folder."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "data")


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Criminal Face Identification System (CFIS) - OOP Project"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the CLI OOP Milestones (1-5) demonstration instead of the GUI.",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Initialize and seed the database and synthetic portraits, then exit.",
    )
    parser.add_argument(
        "--data-dir",
        default=get_default_data_dir(),
        help="Custom directory for SQLite DB, portraits, slices, and exports.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    engine = IdentificationEngine(data_dir=args.data_dir, auto_seed=True)

    if args.seed:
        stats = engine.db.get_statistics()
        print("CFIS database ready at: {0}".format(engine.db.db_path))
        print(
            "Seeded -> Users: {0}, Suspects: {1}, Facial Slices: {2}".format(
                stats["users"], stats["criminals"], stats["slices"]
            )
        )
        return 0

    if args.demo:
        from scripts.milestone_demos import run_all_milestone_demos

        run_all_milestone_demos(engine)
        return 0

    from cfis.gui.dashboard import launch_dashboard

    launch_dashboard(engine)
    return 0


if __name__ == "__main__":
    sys.exit(main())
