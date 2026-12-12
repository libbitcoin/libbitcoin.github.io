# BTCD

The BTCD interface is the [bitcoind JSON-RPC](bitcoind-rpc) interface,
with the methods and websocket notifications of btcd. It is served on the
`[btcd]` binding, which has the settings of `[bitcoind]`, configured
separately. Every bitcoind JSON-RPC method is served as documented on the
[Bitcoind JSON-RPC](bitcoind-rpc) page, following bitcoind where the two
differ. This page documents only the btcd methods.

Its protocols share one port, and their secure forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 8480 | HTTP, TCP, WS |
| Secure (`safe`) | 8443 | HTTPS, TCPS, WSS |

btcd serves JSON-RPC over HTTP/S, and its notifications over WS/S. TCP/S
is a `bs` extension, which also carries notifications.

## 1. Methods

| Category | Methods |
| -------- | ------- |
| [Connection](#3-connection) | `authenticate`, `session`, `version`, `node` |
| [Chain](#4-chain) | `getbestblock`, `getheaders`, `getcfilter`, `getcfilterheader`, `getcurrentnet`, `getinfo`, `estimatefee`, `getblockchaininfo`, `getdifficulty`, `getnettotals` |
| [Search](#5-search) | `searchrawtransactions` |
| [Notifications](#6-notifications) | `notifyblocks`, `notifynewtransactions`, `loadtxfilter`, `notifyreceived`, `notifyspent`, their `stop` methods, `rescanblocks`, `rescan` |
| [Generation](#7-generation) | `generate`, `getgenerate`, `gethashespersec`, `setgenerate` |

Methods that `bs` does not serve are listed in §8. `authenticate`,
`session` and the notification methods are served over WS/S and TCP/S,
and return -32601 over HTTP/S, as btcd serves them over WS/S only. The
other methods are served over every transport.

## 2. Configuration

```ini
[btcd]
bind = 127.0.0.1
connections = 10
credential = user:pass
```

`[btcd]` adds two settings to those of `[bitcoind]`:

| Setting | Default | Purpose |
| ------- | ------- | ------- |
| `btcd.maximum_filters` | 1,000,000 | Addresses and outputs one connection may watch, by all notification methods together |
| `btcd.maximum_history` | 0 (0 disables) | History read for one address |

The bitcoind methods are versioned as on the bitcoind interface
([Bitcoind JSON-RPC §2.6](bitcoind-rpc#26-versions)), over releases 30.0
to 32.0, and `negotiateversion` is served without `authenticate`. The
range is not configurable on `[btcd]`.

Address search and address watches require the address index, and return
-1 without it. Addresses are encoded with the
[`[prefix]`](../configuration/reference#6-prefix-and-wallet) prefixes.

A connection, with its subscriptions and watches, lasts up to
`btcd.expiration_minutes` (default 60). Set it to 0 for a subscriber that
stays connected. `btcd.enable_utxo` enables utxo set queries, as
`bitcoind.enable_utxo` does, and disables both connection timeouts.

A request without an `id`, or with a null `id`, is neither run nor
answered, whatever its version or method: over HTTP/S it gets 204 and no
body, it is left out of a batch's response, and over WS/S or TCP/S
nothing is sent. A credential limited to some methods applies to every
method of the connection, the bitcoind methods included, and any other
method returns -32603 (internal error) over HTTP/S, with HTTP 200, and
-32602 (invalid params) over WS/S and TCP/S.

## 3. Connection

### authenticate

Authenticates a WS/S or TCP/S connection in-band, as btcd clients do.
**Parameters:** `username`, `passphrase`. **Result:** `null`.

A WS/S connection may instead be authorized by the credentials of its
upgrade request. Until a connection is authorized, every other method
returns error 117 (`unauthorized`), and the connection stays open. A
wrong credential returns the same error, and closes the connection. Once
the connection is authorized, `authenticate` returns the same error, and
closes the connection. With no credential configured, the connection is
authorized from the start. Over HTTP/S, credentials are sent with each
request.

### session

The connection's identifier. **Parameters:** none. **Result:**
`{"sessionid": n}`.

### version

The btcd JSON-RPC version. **Parameters:** none.

```json
{"btcdjsonrpcapi": {"versionstring": "1.3.0", "major": 1, "minor": 3, "patch": 0, "prerelease": "", "buildmetadata": ""}}
```

### node

Connects to or disconnects a peer. **Parameters:** `subcmd`, `target`,
`connectsubcmd`.

| `subcmd` | Effect |
| -------- | ------ |
| `connect` | Connects to `target`, once with `temp` (the default), or keeping the connection with `perm` |
| `disconnect` | Disconnects the peer, which may reconnect |
| `remove` | Disconnects the peer, and stops its reconnection |

`target` is a peer address, or a connection number. `disconnect` or
`remove` of a peer that is not connected returns -8 (`peer not found`).

## 4. Chain

### getbestblock

The top confirmed block. **Parameters:** none.

```json
{"hash": "000000008d9dc510f23c2657fc4f67bea30078cc05a90eb89e84cc475c080805", "height": 9}
```

### getheaders

Up to 2000 headers following a block locator, as hex. **Parameters:**
`blocklocators`, `hashstop` (`""`, none).

### getcfilter

A block's client filter, as hex. **Parameters:** `hash`, `filtertype`
(0, basic). Requires client filters, and returns -5 without them. A
block that is not stored returns an empty filter, as in btcd.

### getcfilterheader

A block's client filter header. **Parameters:** `hash`, `filtertype`
(0). Requires client filters.

### getcurrentnet

The network's magic number. **Parameters:** none.

```json
3652501241
```

### getinfo

A summary of the node. **Parameters:** none. **Result:** `version`,
`protocolversion`, `blocks`, `timeoffset`, `connections`, `proxy`,
`difficulty`, `testnet`, `relayfee` and `errors`. `version` is 260200,
reporting btcd 0.26.2 compatibility. `difficulty` is as
[`getdifficulty`](#getdifficulty). `testnet` is set for testnet3 and
testnet4.

### estimatefee

The fee rate for a transaction to confirm within a number of blocks, in
BTC per 1000 virtual bytes. **Parameters:** `numblocks` (1 to 1008).
Returns -1 without an estimate. The estimate is from the memory pool
alone, as Electrum's `basic` mode
([`blockchain.estimatefee`](electrum#blockchainestimatefee)). Requires
`peer.enable_relay`.

### getblockchaininfo

As the [bitcoind method](bitcoind-rpc#getblockchaininfo), including
`bip9_softforks`, which btcd clients such as lnd read.

### getdifficulty

The difficulty of the top confirmed block, relative to the network's
proof of work limit, rounded to eight decimal places, as btcd computes
it. **Parameters:** none.

### getnettotals

The bytes sent and received, as btcd reports them, without bitcoind's
`uploadtarget`. **Parameters:** none.

## 5. Search

### searchrawtransactions

The confirmed transactions of an address. **Parameters:**

| Parameter | Default | Value |
| --------- | ------- | ----- |
| `address` | | An address, or a public key as hex for its P2PK and P2PKH scripts |
| `verbose` | 1 | 0 for hex, 1 for objects |
| `skip` | 0 | Transactions to skip |
| `count` | 100 | Transactions to return |
| `vinextra` | 0 | 1 to add each input's previous output |
| `reverse` | `false` | `true` for newest first |
| `filteraddrs` | `[]` | Addresses to which inputs and outputs are limited |

Unconfirmed transactions are not included. An address with no
transactions, or a `skip` past them, returns -5.

## 6. Notifications

Notifications are sent over WS/S and TCP/S, as JSON-RPC requests with
no `id`. Each subscription belongs to its connection, and ends with it.
Notifications are sent for confirmed blocks only, except
`txaccepted`.

### notifyblocks

Notifies each block added to or removed from the confirmed chain.
**Parameters:** none. **Result:** `null`.

| Notification | Parameters |
| ------------ | ---------- |
| `blockconnected` | `[hash, height, time]` |
| `filteredblockconnected` | `[height, header, transactions]`, the header as hex and the transactions matching `loadtxfilter` |
| `blockdisconnected` | `[hash, height, time]` |
| `filteredblockdisconnected` | `[height, header]` |

### stopnotifyblocks

Ends `notifyblocks`. **Parameters:** none.

### notifynewtransactions

Notifies each transaction accepted to the memory pool. **Parameters:**
`verbose` (`false`).

| Notification | Parameters |
| ------------ | ---------- |
| `txaccepted` | `[txid, amount]`, the total of its outputs in BTC |
| `txacceptedverbose` | `[transaction]`, as an object |

### stopnotifynewtransactions

Ends `notifynewtransactions`. **Parameters:** none.

### loadtxfilter

Sets the addresses and outputs whose transactions
`filteredblockconnected` and `rescanblocks` report. **Parameters:**
`reload`, `addresses`, `outpoints`, where each outpoint is
`{"hash", "index"}`. A null list is read as empty, as in each method
below. An address that cannot be decoded is ignored, as by btcd, and an
outpoint that cannot be read returns -8. With `reload`, the filter is
replaced; otherwise it
is added to. Only blocks confirmed later match. Outputs do not require
the address index.

### rescanblocks

The transactions matching `loadtxfilter` in blocks. **Parameters:**
`blockhashes`. **Result:** `[{"hash", "transactions"}]`, for each block
with a match, as hex. Requires the address index. A block that is not
confirmed returns -5, and one that is not the child of the block before
it in the list returns -8.

### notifyreceived

Notifies each confirmed transaction that pays an address, and then the
spending of that payment. **Parameters:** `addresses`.

| Notification | Parameters |
| ------------ | ---------- |
| `recvtx` | `[transaction, block]`, the transaction as hex and `{"height", "hash", "index", "time"}` |

btcd deprecates this method in favor of `loadtxfilter`.

### stopnotifyreceived

Ends `notifyreceived` for addresses. **Parameters:** `addresses`.

An address that cannot be decoded returns -5, here and in
`notifyreceived`.

### notifyspent

Notifies the confirmed spending of each output, once. **Parameters:**
`outpoints`.

| Notification | Parameters |
| ------------ | ---------- |
| `redeemingtx` | `[transaction, block]`, as `recvtx` |

btcd deprecates this method in favor of `loadtxfilter`.

### stopnotifyspent

Ends `notifyspent` for outputs. **Parameters:** `outpoints`.

An outpoint that cannot be read returns -22, here and in `notifyspent`.

### rescan

Searches past blocks for the transactions of addresses and outputs.
**Parameters:** `beginblock`, `addresses`, `outpoints`, `endblock`.

Searches the confirmed blocks from `beginblock` to `endblock` (the top
block if empty), notifying each transaction that pays an address
(`recvtx`) or spends an output (`redeemingtx`), as for
[`notifyreceived`](#notifyreceived) and [`notifyspent`](#notifyspent),
then `rescanfinished` with `[hash, height, time]` of the last block
searched. **Result:** `null`, after the notifications.

Addresses and outputs require the address index, and return -1 without
it. An address that cannot be decoded is ignored, as by btcd. A block
hash or outpoint that cannot be read returns -22, and a block that is not
confirmed returns -5. A `beginblock` above `endblock` returns -8, and an address with more
than `btcd.maximum_history` transactions (if set) in the range returns an error.
`rescanprogress` is not sent.

btcd deprecates this method in favor of `loadtxfilter` with
`rescanblocks`, which `bs` serves.

## 7. Generation

`bs` has no CPU miner, so these methods answer as a btcd node that is not
generating and cannot.

### generate

Mines blocks with the CPU. **Parameters:** `numblocks`. Returns -32603
(`No CPU miner`).

### getgenerate

Whether the CPU miner is running. **Parameters:** none. **Result:**
`false`.

### gethashespersec

The CPU miner's hash rate. **Parameters:** none. **Result:** `0`.

### setgenerate

Starts or stops the CPU miner. **Parameters:** `generate`,
`genproclimit` (-1). **Result:** `null` to stop, with `generate` false or
`genproclimit` 0. Starting returns -32603 (`No CPU miner`).

## 8. Methods not served

| Methods | Reason | Error |
| ------- | ------ | ----- |
| `debuglevel` | Log levels are set by configuration | -32601 |

## 9. Differences from btcd

| Topic | `bs` | btcd |
| ----- | ---- | ---- |
| Methods shared with bitcoind | As bitcoind | As btcd |
| Notification methods | WS/S and TCP/S | WS/S only |
| Unauthenticated request | Error 117, connection kept | Connection closed |
| `notifyreceived`, `notifyspent`, `searchrawtransactions` | Confirmed transactions only | Also memory pool transactions |
| `rescan` progress | Not notified | `rescanprogress` |
| Watches per connection | `btcd.maximum_filters` | No limit |
