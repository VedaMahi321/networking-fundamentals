import ipaddress, itertools, random
from netfund import ip, routing, stp, acl

def test_subnet_matches_stdlib_on_random_cases():
    rng = random.Random(0)
    for _ in range(2000):
        a = ip.to_str(rng.getrandbits(32)); p = rng.randint(0, 30)
        n = ipaddress.ip_network(f"{a}/{p}", strict=False)
        s = ip.subnet(f"{a}/{p}")
        assert s["network"] == str(n.network_address) and s["broadcast"] == str(n.broadcast_address)
        assert s["mask"] == str(n.netmask) and s["wildcard"] == str(n.hostmask)
        assert s["usable_hosts"] == n.num_addresses - 2

def test_slash31_and_slash32():
    assert ip.subnet("10.0.0.0/31")["usable_hosts"] == 2
    assert ip.subnet("10.0.0.5/32")["usable_hosts"] == 1

def test_vlsm_textbook():
    got = ip.vlsm("192.168.10.0/24", {"LAN-A": 100, "LAN-B": 50, "LAN-C": 20, "WAN-1": 2, "WAN-2": 2})
    assert got == {"LAN-A": "192.168.10.0/25", "LAN-B": "192.168.10.128/26",
                   "LAN-C": "192.168.10.192/27", "WAN-1": "192.168.10.224/30", "WAN-2": "192.168.10.228/30"}
    nets = [ipaddress.ip_network(c) for c in got.values()]
    assert not any(a.overlaps(b) for a, b in itertools.combinations(nets, 2))

def test_summarisation():
    assert ip.summarise(["172.16.0.0/24", "172.16.1.0/24", "172.16.2.0/24", "172.16.3.0/24"]) == "172.16.0.0/22"

def test_longest_prefix_match():
    t = [("0.0.0.0/0", "ISP"), ("10.0.0.0/8", "R1"), ("10.1.0.0/16", "R2"), ("10.1.2.0/24", "R3")]
    assert ip.lookup(t, "10.1.2.9") == "R3"
    assert ip.lookup(t, "10.1.9.9") == "R2"
    assert ip.lookup(t, "10.9.9.9") == "R1"
    assert ip.lookup(t, "8.8.8.8") == "ISP"

def test_ospf_cost_and_dijkstra_ecmp():
    assert [routing.ospf_cost(b) for b in (10e6, 100e6, 1e9)] == [10, 1, 1]
    assert routing.ospf_cost(1e9, ref_bps=10e9) == 10
    links = routing.bidirectional([("A", "B", 10e6), ("A", "C", 100e6), ("C", "D", 100e6),
                                   ("B", "D", 100e6), ("A", "E", 100e6), ("E", "D", 100e6)])
    dist, first = routing.dijkstra(links, "A")
    assert dist["D"] == 2 and first["D"] == {"C", "E"}       # two equal-cost paths
    assert dist["B"] == 3 and first["B"] == {"C", "E"}       # 10 Mbit/s direct link (cost 10) loses

def test_dijkstra_vs_brute_force():
    rng = random.Random(3)
    nodes = list("ABCDEF")
    for _ in range(50):
        links = {}
        for a, b in itertools.combinations(nodes, 2):
            if rng.random() < 0.5:
                c = rng.randint(1, 9); links[(a, b)] = c; links[(b, a)] = c
        dist, _ = routing.dijkstra(links, "A")
        # Floyd-Warshall reference
        INF = 10 ** 9
        D = {(i, j): (0 if i == j else links.get((i, j), INF)) for i in nodes for j in nodes}
        for k in nodes:
            for i in nodes:
                for j in nodes:
                    D[i, j] = min(D[i, j], D[i, k] + D[k, j])
        for j in nodes:
            assert dist.get(j, INF) == D["A", j]

def test_stp_triangle_and_priority():
    br = {"S1": (32768, "00:01"), "S2": (32768, "00:02"), "S3": (32768, "00:03")}
    L = [("S1", 1, "S2", 1, 1e9), ("S1", 2, "S3", 1, 1e9), ("S2", 2, "S3", 2, 1e9)]
    root, cost, roles = stp.solve(br, L)
    assert root == "S1" and roles[("S3", 2)] == "blocking"
    assert list(roles.values()).count("blocking") == 1
    br["S3"] = (4096, "00:03")
    root, _, roles = stp.solve(br, L)
    assert root == "S3" and roles[("S2", 1)] == "blocking"

def test_stp_slow_link_is_avoided():
    br = {"S1": (4096, "a"), "S2": (32768, "b"), "S3": (32768, "c")}
    L = [("S1", 1, "S2", 1, 10e6), ("S1", 2, "S3", 1, 1e9), ("S3", 2, "S2", 2, 1e9)]
    _, cost, roles = stp.solve(br, L)
    assert cost["S2"] == 8 and roles[("S2", 2)] == "root" and roles[("S2", 1)] == "blocking"

def test_acl_first_match_and_implicit_deny():
    A = [("deny", "tcp", "10.0.0.0", "0.0.0.255", "192.168.1.10", "0.0.0.0", 23),
         ("permit", "ip", "10.0.0.0", "0.0.0.255", "0.0.0.0", "255.255.255.255", None)]
    p = {"proto": "tcp", "src": "10.0.0.5", "dst": "192.168.1.10"}
    assert acl.evaluate(A, dict(p, dport=23)) == ("deny", 0)
    assert acl.evaluate(A, dict(p, dport=80)) == ("permit", 1)
    assert acl.evaluate(A, dict(p, src="10.0.1.5", dport=80)) == ("deny", None)

def test_acl_shadowing():
    A = [("permit", "ip", "10.0.0.0", "0.255.255.255", "0.0.0.0", "255.255.255.255", None),
         ("deny", "tcp", "10.1.0.0", "0.0.255.255", "0.0.0.0", "255.255.255.255", 22)]
    assert acl.shadowed(A) == [1]
