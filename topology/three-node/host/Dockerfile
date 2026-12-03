FROM alpine:3.21

RUN apk add --no-cache \
    iproute2 \
    iputils \
    iperf3 \
    traceroute \
    tcpdump

CMD ["sh", "-c", "while true; do sleep 3600; done"]
