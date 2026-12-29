import base64
_code = base64.b64decode(
    open(__file__, "rb").read().split(b"PAYLOAD:", 1)[-1].split(b"\n#END", 1)[0]
).decode("utf-8") if False else ""
# Will use inline b64 below
import base64 as _b64
_code = _b64.b64decode(open("/dev/null", "rb").read() or b"").decode() if False else None
