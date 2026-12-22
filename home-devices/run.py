"""Entry point used by casa.sh: works whatever the current directory is."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa import server  # noqa: E402

server.main()
