# Interfaces

`bs` serves each interface as its own service, on its own port, with its
own credentials and certificates. The [interfaces page](../interfaces.html) shows the coverage
of every interface, and how each method compares with its reference
implementation. These pages document the methods of each interface:
how to call them, with examples and their responses.

| Interface | Section | Port | Secure port | Protocols |
| --------- | ------- | ---- | ----------- | --------- |
| [Admin Console](admin) | `[admin]` | 8080 | 8043 | HTTP/S, WS/S |
| [Native REST](native) | `[native]` | 8180 | 8143 | HTTP/S, WS/S |
| [Electrum](electrum) | `[electrum]` | 8580 | 8543 | TCP/S, HTTP/S, WS/S |
| [Sparrow](sparrow) | `[sparrow]` | 8680 | 8643 | TCP/S, HTTP/S, WS/S |
| [Bitcoin P2P](p2p) | `[inbound]` | 8333 |  | P2P/S |
| [Bitcoind JSON-RPC](bitcoind-rpc) | `[bitcoind]` | 8280 | 8243 | TCP/S, HTTP/S, WS/S |
| [Bitcoind REST](bitcoind-rest) | `[bitcoind]` | 8280 | 8243 | HTTP/S |
| [ZMQ](zeromq) | `[zmq]` | 8380 | 8343 | ZMTP/S |
| [BTCD](btcd) | `[btcd]` | 8480 | 8443 | TCP/S, HTTP/S, WS/S |
| [Esplora](esplora) | `[esplora]` | 8780 | 8743 | HTTP/S, WS/S |
| [Stratum v1](stratum-v1) | `[stratum_v1]` | 8880 | 8843 | TCP/S, HTTP/S, WS/S |
| [Stratum v2](stratum-v2) | `[stratum_v2]` | 8980 | 8943 | TCP, WS/S, Noise |
| [Stratum Local](stratum-local) | `[stratum_sl]` | 9080 | 9043 | TCP/S, WS/S |
| [Accounting](accounting) | `[accounting]` | 9180 | 9143 | WS/S |
| [StatsD](statsd) | `[statsd]` | | | UDP |

Each service reaches all of its protocols on one port, and their secure
forms (TLS, or CurveZMQ for ZMTPS) on another. P2P serves P2P and P2PS
(BIP324) on one port. StatsD listens on no port: it sends to the
addresses of `statsd.client`.

[Client Compatibility](clients) records which clients have been run
against each interface.

[Monitoring](monitoring) covers the metrics that the Admin Console and
StatsD deliver, and the Grafana dashboard that shows them.

[Standards Deviations](deviations) records where the interfaces depart
from HTTP, TLS, WebSocket, JSON and JSON-RPC, and for which clients.

To enable a service, and to secure it, see
[Configuration](../configuration/index).
