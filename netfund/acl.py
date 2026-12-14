"""Cisco-style access lists: entries are checked top to bottom, the first match decides,
and an implicit 'deny any' ends every list. Addresses use wildcard masks (0 = must match)."""
from .ip import to_int

def _match(addr, base, wildcard):
    w = to_int(wildcard)
    return (to_int(addr) & ~w & 0xFFFFFFFF) == (to_int(base) & ~w & 0xFFFFFFFF)

def evaluate(acl, pkt):
    """acl: [(action, proto, src, src_wc, dst, dst_wc, dport or None)]; pkt: dict.
    Returns (action, index of the matching entry or None for the implicit deny)."""
    for i, (act, proto, s, sw, d, dw, port) in enumerate(acl):
        if proto not in ("ip", pkt["proto"]):
            continue
        if not (_match(pkt["src"], s, sw) and _match(pkt["dst"], d, dw)):
            continue
        if port is not None and pkt.get("dport") != port:
            continue
        return act, i
    return "deny", None

def shadowed(acl):
    """Entries that can never match because an earlier entry covers them completely."""
    def covers(e, f):
        _, pe, se, swe, de, dwe, porte = e
        _, pf, sf, swf, df, dwf, portf = f
        wide = lambda b, w, b2, w2: (to_int(w2) & ~to_int(w)) == 0 and _match(b2, b, w)
        return (pe == "ip" or pe == pf) and wide(se, swe, sf, swf) and wide(de, dwe, df, dwf) \
            and (porte is None or porte == portf)
    return [j for j in range(len(acl)) if any(covers(acl[i], acl[j]) for i in range(j))]
