"""Download once to a separate directory. Existing first receipts are preserved."""
from pathlib import Path
import time
from single_collect import fetch
from weekly_eto import ISSUES, compare, json, gzip, hashlib


def pack(folder):
    folder.mkdir(exist_ok=True,parents=True)
    receipts = []
    for issue in ISSUES:
        path = folder / issue.strftime("%Y%m%dT%HZ.json")
        if not path.exists():
            fetch(issue,folder)
            time.sleep(2)
        receipts.append(json.loads(path.read_bytes()))
    if len(list(compare(receipts))) != 1056:
        raise ValueError("Incomplete sample")
    payload = gzip.compress(json.dumps(receipts,separators=(',',':')).encode(),mtime=0)
    with (folder/"weekly.json.gz").open("xb") as f:
        f.write(payload)
    print(hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    import sys
    pack(Path(sys.argv[1]))
