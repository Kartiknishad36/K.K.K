import base64
from pathlib import Path
_code = base64.b64decode("PLACEHOLDER").decode("utf-8")
exec(compile(_code, "music.py", "exec"), globals())
