# Accounting

The accounting interface streams the events of the mining pool over
websocket, on the `[accounting]` binding, for share accounting outside
the node. It is the mining feed of the [Admin Console](admin), served on
its own port, with its own certificates, and with no snapshot and no
requests.

Its protocols share one port, and their secure forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 9180 | WS |
| Secure (`safe`) | 9143 | WSS |

## 1. Notifications

| Notification | Sent when |
| ------------ | --------- |
| [`registered`](#registered) | A rig registers |
| [`deregistered`](#deregistered) | A rig closes |
| [`accepted`](#accepted) | A share is accepted |
| [`rejected`](#rejected) | A share is rejected |
| [`found`](#found) | A share is a block, which is submitted |

## 2. Calling pattern

### 2.1 Enabling

The service starts only with both an address and a connection limit:

```ini
[accounting]
bind = 127.0.0.1
connections = 10
```

Like the admin service, it starts before the node is current, since the
mining pool runs from the node's start.

### 2.2 Securing

The service has no credential. A client is authenticated by its TLS
certificate: with `cert_auth` set to a directory of trusted client
certificates (`*.PEM`), only a client presenting one of them connects on
the secure binding.

```ini
[accounting]
safe = 0.0.0.0
connections = 10
cert_path = server.pem
key_path = server.key
cert_auth = clients
```

`host` and `origin` verify the HTTP request that opens the websocket, as
for the other services ([Service Settings](../configuration/services)).

### 2.3 Connecting

The service is served over a websocket only. A request that does not
upgrade to a websocket is answered `426 Upgrade Required` and the
connection is closed.

Notifications begin when the websocket opens, with no subscription. The
service takes no request. Each notification is one text frame,
enveloped as `{"notify":"mining","data":{…}}`, where `data` has one
member, named for the notification:

```
{"notify":"mining","data":{"accepted":{"share":48211,"rig":"17","worker":"bitaxe","kind":"p2wpkh","payout":"751e76e8199196d454941c45d1b3a323f1433bd6","time":1792990802000,"height":920001,"target":454033392,"difficulty":4096.0,"miner_built":false,"pool_paid":false,"result":"accepted","hash":"00000000000003b6..."}}}
```

The feed carries every event from the moment the websocket opens, and no
event before it. Since it has no snapshot, no event is both in a snapshot
and in the feed, so a client that records the feed counts each share
once. Events that occur while no client is connected are not sent again.

### 2.4 Identifiers

A rig is identified by `id` in `registered` and by `rig` in the other
notifications, a decimal string issued by the pool. Rig ids are issued
from `0` each time the node starts, and are not reused while it runs.

A share is identified by `share`, its row in the pool. The pool
compacts its rows every `mine.compactor_blocks` organized blocks, which
renumbers them, so a share row is a label for the notification, not a
lasting identity.

Times are in milliseconds since the epoch, to the second.

## 3. Notification reference

### registered

A rig registers.

| Member | Value |
| ------ | ----- |
| `id` | The rig |
| `service` | `stratum_v1`, `stratum_v2`, `stratum_sl`, `bitcoind` or `btcd` |
| `transport` | `tcp`, `tls`, `ws`, `wss`, `noise`, `http` or `https` |
| `address` | The rig's address and port |
| `client` | The user agent or firmware that the rig gave |
| `extranonce` | The extranonce assigned to the rig, in hex |
| `workers` | An array of the label of the worker that registered, empty if it gave none |
| `connected` | When the rig connected |
| `rejected` | The rig's count of rejected shares |

### deregistered

A rig closes.

| Member | Value |
| ------ | ----- |
| `rig` | The rig |
| `reason` | The message of the code that stopped the rig's connection |

### accepted

A share is accepted.

| Member | Value |
| ------ | ----- |
| `share` | The share's row in the pool |
| `rig` | The rig |
| `worker` | The worker's label: where the account, the text of its name before the first dot, is an address, the text after that dot, empty if none; otherwise the whole name |
| `kind` | The type of the worker's payout address: `none`, `p2pkh`, `p2sh`, `p2wpkh`, `p2wsh` or `p2tr` |
| `payout` | The hash of the worker's payout address, in hex |
| `time` | When the share was accepted |
| `height` | The height of the block that the share's job builds |
| `target` | The share's target, in compact form |
| `difficulty` | The share's difficulty |
| `miner_built` | `true` if the miner built the coinbase of the job, `false` if the pool built it |
| `pool_paid` | `true` if the coinbase of the job paid the pool, `false` if it paid the miner |
| `result` | `accepted` |
| `hash` | The hash of the share's header |

### rejected

A share is rejected.

| Member | Value |
| ------ | ----- |
| `rig` | The rig |
| `count` | The rig's count of rejected shares |
| `worker` | The worker's name, empty if unknown |
| `reason` | `stale`, `time`, `difficulty`, `duplicate` or `invalid` |

### found

A share is a block, which the pool submits. The members are those of
[`accepted`](#accepted), with `result` of `submitted`, and `hash` the
hash of the block.
