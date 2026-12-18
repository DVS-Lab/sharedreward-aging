"""Publish small project text artifacts atomically using the inherited umask."""
from pathlib import Path
import shutil
import tempfile


def publish_text(destination, *, text=None, source=None):
    """Publish text or the exact bytes of a validated private temporary file.

    The throwaway directory stays private. The child is a *new* normal file
    on the destination filesystem; renaming the child preserves its creation
    mode, not mkstemp's private mode. No global umask read/reset in worker threads.
    The caller still owns and cleans up any source.
    """
    if (text is None) == (source is None):
        raise ValueError("Supply exactly one of text or source")
    dest = Path(destination)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".publish-", dir=dest.parent) as scratch:
        staged = Path(scratch) / "result"
        if source is None:
            staged.write_text(text)
        else:
            shutil.copyfile(source, staged)
        staged.replace(dest)
