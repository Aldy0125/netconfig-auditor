# Normal Operation Experiment Report

## 1. Experiment Information

- Date: 9 December 2026
- Topology: H1 - R1 - R2 - R3 - H2
- Routing protocol: OSPF Area 0
- Containerlab: 0.83.0
- FRRouting: 10.7.1
- Docker: 29.9.1
- Environment: Ubuntu 26.04.1 LTS on WSL2
- Transport protocols: TCP and UDP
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

## 8. UDP Jitter and Packet Loss Experiment

### Methodology

- Protocol: UDP
- Target bandwidth: 100 Mbps
- Duration: 10 seconds per run
- Parallel streams: 1
- Repetitions: 5 per direction
- Forward: H1 to H2
- Reverse: H2 to H1

### Forward Results

| Run | Jitter (ms) | Packet Loss (%) | Lost/Packets | Bitrate (Mbps) |
|---:|---:|---:|---:|---:|
| 1 | 0.016 | 0.000 | 0/13230 | 100.00 |
| 2 | 0.032 | 0.045 | 6/13230 | 99.95 |
| 3 | 0.073 | 0.000 | 0/13227 | 99.97 |
| 4 | 0.054 | 0.113 | 15/13230 | 99.88 |
| 5 | 0.035 | 0.189 | 25/13230 | 99.81 |

- Average jitter: 0.042 ms
- Average packet loss: 0.070%
- Aggregate packet loss: 0.070%
- Total lost datagrams: 46
- Total datagrams reported: 66147
- Average bitrate: 99.92 Mbps

### Reverse Results

| Run | Jitter (ms) | Packet Loss (%) | Lost/Packets | Bitrate (Mbps) |
|---:|---:|---:|---:|---:|
| 1 | 0.040 | 0.174 | 23/13231 | 99.82 |
| 2 | 0.014 | 0.000 | 0/13231 | 99.99 |
| 3 | 0.008 | 0.000 | 0/13231 | 99.99 |
| 4 | 0.010 | 0.008 | 1/13231 | 99.99 |
| 5 | 0.038 | 0.008 | 1/13231 | 99.99 |

- Average jitter: 0.022 ms
- Average packet loss: 0.038%
- Aggregate packet loss: 0.038%
- Total lost datagrams: 25
- Total datagrams reported: 66155
- Average bitrate: 99.96 Mbps

### UDP Analysis

The forward direction recorded average jitter of 0.042 ms and average packet loss of 0.070%.

The reverse direction recorded average jitter of 0.022 ms and average packet loss of 0.038%.

The measured packet loss was low but non-zero. These results represent the virtualized WSL2 laboratory.

## 9. Raw Evidence

TCP evidence: five forward and five reverse JSON files.

UDP evidence: five forward and five reverse JSON files stored in the udp/ subdirectory.

The SHA-256 hashes of all copied raw evidence files were verified against their source files.
