"""The tests.

MapTasker keeps its settings, notes, caches and history in a folder of the user's own (userhome), and this package
is imported before anything of MapTasker's -- including modules that read that folder as they are imported (the run
count, in proginit).  So the folder is pointed at a scratch one here, once for the whole run, and each test then gets
a folder of its own (see conftest): no test, and nothing that runs as the interpreter exits, can reach the real one.
"""

import atexit
import os
import shutil
import tempfile

_SESSION_HOME = tempfile.mkdtemp(prefix="maptasker-test-home-")
os.environ["MAPTASKER_HOME"] = _SESSION_HOME
atexit.register(shutil.rmtree, _SESSION_HOME, ignore_errors=True)
