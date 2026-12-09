# Normal Operation Experiment Report

## 1. Experiment Information

- Date: 9 December 2026
- Topology: H1 - R1 - R2 - R3 - H2
- Routing protocol: OSPF Area 0
- Containerlab: 0.83.0
- FRRouting: 10.7.1
- Docker: 29.9.1
- Environment: Ubuntu 26.04.1 LTS on WSL2
- Transport: TCP
- Test duration: 10 seconds per run
- Parallel streams: 1
- Repetitions: 5 per direction

## 2. Methodology

H2 acted as the iPerf3 server. H1 acted as the client.
Forward tests measured H1 to H2 traffic.
Reverse tests used iPerf3 reverse mode (-R).
Each direction used five independent test runs.

## 3. Forward Results (H1 to H2)

| Run | Throughput (Gbit/s) | Transfer (GB) | TCP Retransmissions |
|---:|---:|---:|---:|
| 1 | 13.646 | 17.058 | 0 |
| 2 | 13.764 | 17.208 | 108 |
| 3 | 13.443 | 16.806 | 49 |
| 4 | 13.230 | 16.540 | 0 |
| 5 | 12.875 | 16.096 | 0 |

- Average throughput: 13.392 Gbit/s
- Minimum throughput: 12.875 Gbit/s
- Maximum throughput: 13.764 Gbit/s
- Average transfer: 16.741 GB
- Total TCP retransmissions: 157

## 4. Reverse Results (H2 to H1)

| Run | Throughput (Gbit/s) | Transfer (GB) | TCP Retransmissions |
|---:|---:|---:|---:|
| 1 | 11.644 | 14.556 | 0 |
| 2 | 11.922 | 14.904 | 0 |
| 3 | 11.981 | 14.978 | 0 |
| 4 | 11.865 | 14.833 | 0 |
| 5 | 12.071 | 15.091 | 0 |

- Average throughput: 11.897 Gbit/s
- Minimum throughput: 11.644 Gbit/s
- Maximum throughput: 12.071 Gbit/s
- Average transfer: 14.872 GB
- Total TCP retransmissions: 0

## 5. Connectivity Evidence

| Test | Result |
|---|---|
| H1 to H2 ping | 5/5, 0% loss |
| H2 to H1 ping | 5/5, 0% loss |
| H1 to H2 traceroute | 4 hops |
| H2 to H1 traceroute | 4 hops |
| R1 to R2 OSPF | FULL |
| R2 to R3 OSPF | FULL |

## 6. Analysis

Forward average throughput was 13.392 Gbit/s.
Reverse average throughput was 11.897 Gbit/s.
The measured directional difference was 1.495 Gbit/s.

Forward TCP retransmissions totaled 157.
Reverse TCP retransmissions totaled 0.
TCP retransmissions are not a direct measurement of packet loss.

## 7. Limitations

- Results represent a virtualized Containerlab network on WSL2.
- Results do not represent physical NIC or internet capacity.
- Each test used one TCP stream and a 10-second duration.
- CPU and memory utilization were not recorded.
- Additional UDP tests are required for jitter and packet loss.

## 8. Raw Evidence

Ten original iPerf3 JSON files are stored in this directory.
Files: forward_1.json through forward_5.json,
and reverse_1.json through reverse_5.json.
