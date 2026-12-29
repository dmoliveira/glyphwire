"""Run the same offline stdio fixture shipped with the installed command."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glyphwire.fixture import main  # noqa: E402

if __name__ == "__main__":
    main()
