"""IPv4 addressing written from first principles (no ipaddress module): dotted-quad parsing,
prefix masks, network/broadcast, host counts, VLSM allocation and longest-prefix matching."""

def to_int(a):
    p = [int(x) for x in a.split(".")]
    assert len(p) == 4 and all(0 <= x <= 255 for x in p)
    return (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]

def to_str(n):
    return ".".join(str((n >> s) & 255) for s in (24, 16, 8, 0))

def mask(prefix):
    return (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF if prefix else 0

def subnet(cidr):
    a, p = cidr.split("/"); p = int(p)
    net = to_int(a) & mask(p)
    bc = net | (~mask(p) & 0xFFFFFFFF)
    hosts = 2 ** (32 - p) - 2 if p <= 30 else (2 if p == 31 else 1)   # RFC 3021 for /31
    return {"network": to_str(net), "broadcast": to_str(bc), "mask": to_str(mask(p)),
            "wildcard": to_str(~mask(p) & 0xFFFFFFFF), "prefix": p, "usable_hosts": hosts,
            "first": to_str(net + 1) if p <= 30 else to_str(net),
            "last": to_str(bc - 1) if p <= 30 else to_str(bc)}

def prefix_for_hosts(n):
    """Smallest prefix whose block holds n usable hosts (network + broadcast reserved)."""
    for p in range(30, -1, -1):
        if 2 ** (32 - p) - 2 >= n:
            return p
    raise ValueError

def vlsm(block, demands):
    """Allocate subnets largest-first from block, each aligned on its own size."""
    a, p = block.split("/"); base, end = to_int(a) & mask(int(p)), (to_int(a) & mask(int(p))) + 2 ** (32 - int(p))
    cur, out = base, {}
    for name, n in sorted(demands.items(), key=lambda kv: -kv[1]):
        q = prefix_for_hosts(n); size = 2 ** (32 - q)
        cur = (cur + size - 1) // size * size
        if cur + size > end:
            raise ValueError(f"block exhausted at {name}")
        out[name] = f"{to_str(cur)}/{q}"; cur += size
    return out

def summarise(cidrs):
    """Longest common prefix of a set of networks (route summarisation)."""
    nets = [to_int(c.split("/")[0]) for c in cidrs]
    p = min(int(c.split("/")[1]) for c in cidrs)
    while p and len({n & mask(p) for n in nets}) > 1:
        p -= 1
    return f"{to_str(nets[0] & mask(p))}/{p}"

def lookup(table, dst):
    """Longest-prefix match. table: list of (cidr, next_hop). Returns next hop or None."""
    d, best = to_int(dst), (-1, None)
    for cidr, nh in table:
        a, p = cidr.split("/"); p = int(p)
        if (d & mask(p)) == (to_int(a) & mask(p)) and p > best[0]:
            best = (p, nh)
    return best[1]
