"""Small helpers shared by the scripts. All file I/O is UTF-8 (so accents work on any OS),
and writes are atomic (a crash can't leave a half-written file behind)."""
import json, os, shutil, sys, tempfile


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        sys.exit(f"Can't read {path}: {e}")


def read_json(path):
    try:
        return json.loads(read_text(path))
    except ValueError as e:
        sys.exit(f"{path} isn't valid JSON: {e}")


def write_text_atomic(path, text):
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def write_json_atomic(path, data, backup=False):
    """Write JSON atomically. With backup=True, first copy the current file to <path>.bak."""
    if backup and os.path.exists(path):
        shutil.copyfile(path, path + ".bak")
    write_text_atomic(path, json.dumps(data, indent=1, ensure_ascii=False))
