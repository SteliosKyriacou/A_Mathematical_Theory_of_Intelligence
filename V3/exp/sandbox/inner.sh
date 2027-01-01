#!/usr/bin/bash
# runs inside the sandbox: start one forwarder per referee port (TCP 127.0.0.1:PORT -> relay unix socket), wait
# until they listen, then run the real bash with the original arguments.
for p in ${MTI_PORTS//,/ }; do
  rm -f /tmp/.fwd-$p
  /opt/mti/mti-fwd "$p" "$MTI_RUN/ref-$p.sock" /tmp/.fwd-$p 2>/dev/null &
done
for p in ${MTI_PORTS//,/ }; do
  for i in $(seq 1 200); do [ -e /tmp/.fwd-$p ] && break; sleep 0.01; done
done
exec /usr/bin/bash "$@"
