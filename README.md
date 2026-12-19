# networking-fundamentals

![checks](https://github.com/VedaMahi321/networking-fundamentals/actions/workflows/checks.yml/badge.svg) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25416843.svg)](https://doi.org/10.5281/zenodo.25416843)

The routing and switching ideas from the CCNA syllabus, written as small programs and tested
against independent references (Python's `ipaddress`, a Floyd-Warshall solver, worked textbook
cases), with a separate base-MATLAB check.

| Module | Topic | Checked against |
|---|---|---|
| `netfund/ip.py` | IPv4 parsing, masks and wildcards, network/broadcast, usable hosts (incl. /31, RFC 3021), VLSM largest-first allocation, route summarisation, longest-prefix match | 2,000 random cases vs `ipaddress`; textbook VLSM with no overlaps; LPM table |
| `netfund/routing.py` | OSPF interface cost = reference bandwidth / bandwidth, Dijkstra, equal-cost multipath next hops | Floyd-Warshall on 50 random graphs; ECMP case; slow direct link losing to a two-hop path |
| `netfund/stp.py` | 802.1D outcome: root bridge, root path cost, root / designated / blocking ports, short port costs | triangle (one blocked port), priority change moving the root, 10 Mbit/s link blocked |
| `netfund/acl.py` | Standard and extended ACLs: wildcard masks, first match wins, implicit deny, shadowed-entry detection | first match, implicit deny, a rule hidden by an earlier broader permit |
| `matlab/check_net.m` | Subnet arithmetic, VLSM and OSPF distances, re-done in base MATLAB | same answers as the Python |

## Run

```
pip install pytest
pytest -q
```
MATLAB: `cd matlab; check_net`

## Notes

- STP here computes the converged result directly; it does not simulate BPDU timers or RSTP proposal/agreement.
- OSPF areas, LSA types and DR/BDR election are not modelled; the point is the SPF calculation and cost rule.

MIT licence.
