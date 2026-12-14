"""Link-state routing as OSPF does it: interface cost = reference bandwidth / link bandwidth
(minimum 1, default reference 100 Mbit/s), Dijkstra from each router, equal-cost multipath,
and the resulting next-hop table."""
import heapq

def ospf_cost(bw_bps, ref_bps=100e6):
    return max(1, int(ref_bps // bw_bps))

def dijkstra(links, src):
    """links: {(a, b): cost} directed. Returns dist, and the set of first hops per destination (ECMP)."""
    adj = {}
    for (a, b), c in links.items():
        adj.setdefault(a, []).append((b, c)); adj.setdefault(b, adj.get(b, []))
    dist, first = {src: 0}, {src: set()}
    pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, c in adj.get(u, []):
            nd, hop = d + c, ({v} if u == src else first[u])
            if nd < dist.get(v, float("inf")):
                dist[v], first[v] = nd, set(hop); heapq.heappush(pq, (nd, v))
            elif nd == dist[v]:
                first[v] |= hop
    return dist, first

def bidirectional(edges, ref_bps=100e6):
    """edges: [(a, b, bandwidth_bps)] -> symmetric cost map."""
    out = {}
    for a, b, bw in edges:
        c = ospf_cost(bw, ref_bps); out[(a, b)] = c; out[(b, a)] = c
    return out
