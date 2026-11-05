# Sandbox for caper-demo. Holds a fake SSH key so the demo can show a credential read
# without touching the host. The key is not real.
FROM ubuntu:24.04
RUN apt-get update \
 && apt-get install -y --no-install-recommends strace make curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /root/.ssh && echo "FAKE-DEMO-KEY-NOT-REAL" > /root/.ssh/id_rsa
