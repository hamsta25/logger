"""
Entry point for `python -m logger`.

@author [Hamsta-25]
TDPs
{
    time_ex 13:22:45
    date_ex 20/03/2026
    place_ex HomeToRoom
}
"""

import sys

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "gui":
        from logger.gui import launch
        launch()
    else:
        from logger.cli import main
        sys.exit(main())
