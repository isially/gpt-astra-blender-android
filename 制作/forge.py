"""Run with Blender in background mode. Loads a clean scene for the study."""

import sys
from pathlib import Path


def main():
    if "--" not in sys.argv or len(sys.argv) <= sys.argv.index("--") + 1:
        raise ValueError(
            "Choose -- save, -- test <scale %> <samples> <seconds...> or -- seq <samples> <scale %> <first> <last>"
        )
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    # Importing chassis constructs the central rig and its animated shell.
    from arms import add_arms

    add_arms()
    from stage import run

    run(sys.argv[sys.argv.index("--") + 1 :])


if __name__ == "__main__":
    main()
