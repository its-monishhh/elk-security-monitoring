from dashboard import build
import json
from pathlib import Path
for _,uid,attrs in build()[0][:-1]:
    print(uid,attrs["title"])
    Path(uid+".json").write_text(json.loads(attrs["visState"])["params"]["spec"])
