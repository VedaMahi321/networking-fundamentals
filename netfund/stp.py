"""IEEE 802.1D spanning-tree outcome, computed directly rather than by exchanging BPDUs.
1. Root bridge: lowest bridge ID = (priority, MAC).
2. Root path cost of every switch: shortest path to the root using port costs.
3. Root port of each non-root switch: lowest (root path cost via that port, neighbour bridge ID,
   neighbour port ID, own port ID).
4. On each segment not touching a root port, the designated port is on the side with the lower
   (root path cost, bridge ID, port ID); the other side blocks.
Port costs are the 802.1D-1998 short values."""
import heapq

COST = {10e6: 100, 100e6: 19, 1e9: 4, 10e9: 2}

def solve(bridges, links):
    """bridges: {name: (priority, mac)}; links: [(sw_a, port_a, sw_b, port_b, bandwidth)]."""
    root = min(bridges, key=lambda s: bridges[s])
    adj = {s: [] for s in bridges}
    for a, pa, b, pb, bw in links:
        adj[a].append((b, pa, pb, COST[bw])); adj[b].append((a, pb, pa, COST[bw]))
    dist, pq = {root: 0}, [(0, root)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, _, _, c in adj[u]:
            if d + c < dist.get(v, float("inf")):
                dist[v] = d + c; heapq.heappush(pq, (d + c, v))
    roles = {}
    for s in bridges:
        if s == root:
            continue
        cands = [(dist[n] + c, bridges[n], pn, ps) for n, ps, pn, c in adj[s]]
        roles[(s, min(cands)[3])] = "root"
    for a, pa, b, pb, _ in links:
        if (a, pa) in roles or (b, pb) in roles:
            other = (b, pb) if (a, pa) in roles else (a, pa)
            roles.setdefault(other, "designated")
            continue
        if (dist[a], bridges[a], pa) < (dist[b], bridges[b], pb):
            roles[(a, pa)], roles[(b, pb)] = "designated", "blocking"
        else:
            roles[(a, pa)], roles[(b, pb)] = "blocking", "designated"
    return root, dist, roles
