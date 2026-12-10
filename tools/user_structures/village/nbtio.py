"""Minimal NBT reader/writer (gzip, big-endian) for Minecraft structure templates."""
import gzip, struct, io

END, BYTE, SHORT, INT, LONG, FLOAT, DOUBLE, BARR, STRING, LIST, COMPOUND, IARR, LARR = range(13)

class Tag:
    """Typed value wrapper so ints/bytes/longs can be told apart."""
    __slots__ = ("t", "v")
    def __init__(self, t, v): self.t, self.v = t, v
    def __repr__(self): return f"T{self.t}({self.v!r})"

class NList:
    __slots__ = ("t", "v")
    def __init__(self, t, v): self.t, self.v = t, list(v)
    def __repr__(self): return f"L{self.t}({self.v!r})"

def _rd(f, fmt):
    n = struct.calcsize(fmt); return struct.unpack(fmt, f.read(n))[0]

def _rstr(f):
    n = _rd(f, ">H"); return f.read(n).decode("utf-8")

def _rpay(f, t):
    if t == BYTE: return Tag(BYTE, _rd(f, ">b"))
    if t == SHORT: return Tag(SHORT, _rd(f, ">h"))
    if t == INT: return Tag(INT, _rd(f, ">i"))
    if t == LONG: return Tag(LONG, _rd(f, ">q"))
    if t == FLOAT: return Tag(FLOAT, _rd(f, ">f"))
    if t == DOUBLE: return Tag(DOUBLE, _rd(f, ">d"))
    if t == BARR: n = _rd(f, ">i"); return Tag(BARR, list(f.read(n)))
    if t == STRING: return _rstr(f)
    if t == LIST:
        et = _rd(f, ">b"); n = _rd(f, ">i"); return NList(et, [_rpay(f, et) for _ in range(n)])
    if t == COMPOUND:
        d = {}
        while True:
            tt = _rd(f, ">b")
            if tt == END: return d
            k = _rstr(f); d[k] = _rpay(f, tt)
    if t == IARR: n = _rd(f, ">i"); return Tag(IARR, [_rd(f, ">i") for _ in range(n)])
    if t == LARR: n = _rd(f, ">i"); return Tag(LARR, [_rd(f, ">q") for _ in range(n)])
    raise ValueError(t)

def load(path):
    raw = open(path, "rb").read()
    try: raw = gzip.decompress(raw)
    except OSError: pass
    f = io.BytesIO(raw)
    t = _rd(f, ">b"); name = _rstr(f)
    return _rpay(f, t)

def _tid(v):
    if isinstance(v, Tag): return v.t
    if isinstance(v, NList): return LIST
    if isinstance(v, dict): return COMPOUND
    if isinstance(v, str): return STRING
    if isinstance(v, bool): return BYTE
    if isinstance(v, int): return INT
    if isinstance(v, float): return DOUBLE
    raise TypeError(type(v))

def _wstr(b, s):
    e = s.encode("utf-8"); b.write(struct.pack(">H", len(e))); b.write(e)

def _wpay(b, v):
    t = _tid(v)
    if t == COMPOUND:
        for k, x in v.items():
            b.write(struct.pack(">b", _tid(x))); _wstr(b, k); _wpay(b, x)
        b.write(b"\x00")
    elif t == LIST:
        b.write(struct.pack(">b", v.t)); b.write(struct.pack(">i", len(v.v)))
        for x in v.v: _wpay(b, x)
    elif t == STRING: _wstr(b, v)
    else:
        x = v.v if isinstance(v, Tag) else (int(v) if isinstance(v, bool) else v)
        if t == BYTE: b.write(struct.pack(">b", x))
        elif t == SHORT: b.write(struct.pack(">h", x))
        elif t == INT: b.write(struct.pack(">i", x))
        elif t == LONG: b.write(struct.pack(">q", x))
        elif t == FLOAT: b.write(struct.pack(">f", x))
        elif t == DOUBLE: b.write(struct.pack(">d", x))
        elif t == BARR: b.write(struct.pack(">i", len(x))); b.write(bytes(x))
        elif t == IARR: b.write(struct.pack(">i", len(x))); [b.write(struct.pack(">i", i)) for i in x]
        elif t == LARR: b.write(struct.pack(">i", len(x))); [b.write(struct.pack(">q", i)) for i in x]

def dump(root, path):
    b = io.BytesIO(); b.write(b"\x0a"); _wstr(b, ""); _wpay(b, root)
    with open(path, "wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g: g.write(b.getvalue())

def plain(v):
    """Convert to plain python for inspection."""
    if isinstance(v, Tag): return v.v
    if isinstance(v, NList): return [plain(x) for x in v.v]
    if isinstance(v, dict): return {k: plain(x) for k, x in v.items()}
    return v
