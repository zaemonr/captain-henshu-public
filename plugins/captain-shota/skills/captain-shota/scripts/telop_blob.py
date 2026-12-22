"""Read and write the text inside a Premiere ソーステキスト blob (12-byte header + flatbuffer).

The text is a list of runs: one run per character style (e.g. small English line + big Japanese line).
  get_runs(b) -> ['(Hey.)\\r', 'おい']      get_text(b) -> all runs joined, or None if this is not a text blob
  set_run(b, k, text)                      replace run k, keep its style
  set_text(b, text)                        replace the whole text; only for blobs with one run
"""
import struct,uuid
def _u32(b,p): return struct.unpack_from("<I",b,p)[0]
def _slot(b,t,k):
    """absolute position of field k of the table at t, or None"""
    v=t-struct.unpack_from("<i",b,t)[0]
    if not 0<=v<=len(b)-4: raise ValueError("bad vtable")
    i=4+2*k
    if i+2>struct.unpack_from("<H",b,v)[0]: return None
    o=struct.unpack_from("<H",b,v+i)[0]
    return t+o if o else None
def _refs(b):
    """positions of the offsets that point to each run's string"""
    try:
        t=12+_u32(b,12); p=_slot(b,t,0); t=p+_u32(b,p); p=_slot(b,t,0); v=p+_u32(b,p); n=_u32(b,v)
        if not 0<n<500: raise ValueError("bad run count")
        refs=[_slot(b,e+_u32(b,e),0) for e in range(v+4,v+4+4*n,4)]
        for r in refs: _string(b,r)
        return refs
    except (struct.error,TypeError,UnicodeDecodeError) as x: raise ValueError("not a text blob") from x
def _string(b,r):
    p=r+_u32(b,r); L=_u32(b,p)
    if p+4+L>=len(b) or b[p+4+L]: raise ValueError("bad string")
    return b[p+4:p+4+L].decode("utf-8")
def get_runs(b): return [_string(b,r) for r in _refs(b)]
def get_text(b):
    try: return "".join(get_runs(b))
    except ValueError: return None
def set_run(b,k,text):
    """write the new string at the end (in place of the old one if that was already last) and repoint its offset"""
    r=_refs(b)[k]-12; body=bytearray(b[12:]); p=r+_u32(body,r); e=p+4+_u32(body,p)
    if len(body)-e<=8 and not any(body[e:]): del body[p:]
    body+=b"\0"*(-len(body)%4)
    t=text.encode("utf-8"); struct.pack_into("<I",body,r,len(body)-r)
    body+=struct.pack("<I",len(t))+t+b"\0"; body+=b"\0"*(-len(body)%4)
    return struct.pack("<Q",len(body))+b[8:12]+bytes(body)
def set_text(b,text):
    if len(_refs(b))!=1: raise ValueError("text has several styles; use set_run")
    return set_run(b,0,text)
def fake_hash(b):
    u=uuid.uuid4().hex
    return "%s-%s-%s-%s-%s%08x"%(u[:8],u[8:12],u[12:16],u[16:20],u[20:24],len(b)+12)
