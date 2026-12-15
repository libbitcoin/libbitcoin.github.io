# Bitcoind JSON-RPC

The bitcoind JSON-RPC interface is a drop-in for the node methods of
bitcoind's JSON-RPC interface, served by the `[bitcoind]` service with
the [bitcoind REST](bitcoind-rest) interface. Its wallet methods serve
watch-only descriptor wallets, and it serves no signing methods; private
keys never reach the server.

Its protocols share one port, and their secure forms share another:

| Port | Default | Protocols |
| ---- | ------- | --------- |
| Clear (`bind`) | 8280 | HTTP, TCP, WS |
| Secure (`safe`) | 8243 | HTTPS, TCPS, WSS |

bitcoind serves JSON-RPC over HTTP only. btcd also serves it over WS/S,
but the protocol is not versioned and its methods are out of date or
inconsistent, so `bs` follows bitcoind's methods on both its bitcoind
and BTCD interfaces. TCP/S is a `bs` extension. All carry the same
messages (§2.4).

## 1. Methods

| Category | Methods |
| -------- | ------- |
| [Blockchain](#3-blockchain) | Blocks, headers, outputs and chain state |
| [Memory pool](#4-memory-pool) | Pool contents and persistence |
| [Transactions](#5-transactions) | Raw transactions, PSBTs and broadcast |
| [Mining](#6-mining) | Hash rate, headers and mining state |
| [Network](#7-network) | Peers and connections |
| [Utility](#8-utility) | Addresses, descriptors, messages and fees |
| [Control](#9-control) | Help, discovery and server state |
| [Wallet](#10-wallet) | Watch-only descriptor wallets |
| [Notifications](#11-notifications) | ZMQ endpoints |

Methods that `bs` does not serve are listed in §12.

## 2. Calling pattern

### 2.1 Requests

Each request is a JSON-RPC message posted to `/`:

```
$ curl --user user:pass -d '{"jsonrpc":"2.0","id":1,"method":"getblockcount","params":[]}' "http://localhost:8280/"
```

```json
{"jsonrpc": "2.0", "id": 1, "result": 9}
```

- Parameters are positional (an array) or named (an object), with the
  names given in each method's section. As by bitcoind, the members of an
  `options` parameter may be named directly, and `args` names an array of
  the leading positional parameters.
- A request may be a batch, an array of requests answered in order.
- A version 2.0 request without an `id` is a notification: it is run, and
  answered with HTTP 204 and no body.
- A version 1.0 request (no `jsonrpc`) may omit `id`, read as null, and
  `params`, read as empty, and is answered with both `result` and `error`.

### 2.2 Errors

An error carries bitcoind's code, and its name as the message, except
where a method gives bitcoind's own message:

```json
{"jsonrpc": "2.0", "id": 1, "error": {"code": -8, "message": "invalid_parameter"}}
```

| Code | Name |
| ---- | ---- |
| -1 | `misc_error` |
| -3 | `type_error` |
| -4 | `wallet_error` |
| -5 | `invalid_address_or_key` |
| -8 | `invalid_parameter` |
| -12 | `wallet_keypool_ran_out` |
| -18 | `wallet_not_found` |
| -19 | `wallet_not_specified` |
| -20 | `database_error` |
| -22 | `deserialization_error` |
| -24 | `node_not_added` |
| -25 | `verify_error` |
| -26 | `verify_rejected` |
| -27 | `already_in_utxo_set` |
| -29 | `node_not_connected` |
| -32 | `method_deprecated` |
| -33 | `client_mempool_disabled` |
| -35 | `wallet_already_loaded` |
| -37 | `limit_exceeded` |
| -32601 | `method_not_found` |
| -32602 | `invalid_params` |
| -32603 | `internal_error` |

A version 2.0 error, and any error within a batch, is sent with HTTP 200.
A version 1.0 error is sent, as by bitcoind, with HTTP 404 for
`method_not_found`, 400 for an invalid request and 500 for any other.

A request with a mistyped or null parameter is answered with `type_error`,
one with an unknown parameter name with `invalid_parameter`, and one with
a missing or extra parameter with `misc_error`, and the connection is
kept. A message that cannot be read is answered with -32700 (parse error),
or -32600 (invalid request) when it is not a valid request, and the
connection is closed. An amount is a number or a string containing a
number, such as `"0.1"` or `"1e-8"`, and one that is negative or not exact
to 8 decimal places is answered with `type_error`.

### 2.3 Credentials

```ini
[bitcoind]
bind = 127.0.0.1
connections = 10
credential = user:pass
credential = monitor:secret:getblockcount,getblockchaininfo
```

Each `credential` is `username:password`, optionally followed by the
methods it may call (see
[Service Settings §3](../configuration/services#3-authentication)). With no
credential, no authentication is required. The credential is stored as
written, and its password may not contain `:`.

Clients of `bs` and of bitcoind can authenticate with HTTP basic
authentication. bitcoind can also generate a random password in a cookie file, or be configured
with a salted hash of the password in place of the password. Basic
authentication is insecure by design, and client certificates are the
modern technique.

| Status | Meaning |
| ------ | ------- |
| 401 | Credentials are configured, and none or wrong ones were given |
| 403 | The credential does not permit the method, or the origin is not allowed |

TCP/S carries no credentials, so with any credential configured, a TCP/S
connection is closed.

Client certificates are a `bs` extension, though this does not support
method binding. With `bitcoind.cert_auth` set, each secure
connection must present a client certificate trusted by one of the files
in that directory (see
[Service Settings §2](../configuration/services#2-secure-connections)).
This also restricts TCPS clients, which carry no credentials.

### 2.4 Transports

| Transport | Requests | Responses |
| --------- | -------- | --------- |
| HTTP/S | `POST /`, one message or batch | The response body |
| TCP/S | One JSON message or batch, ending at its closing bracket | One per line |
| WS/S | One JSON message per frame, no batches | One per frame |

The first bytes of a connection select its transport, so all three share
a port. A WS/S connection is authorized by its upgrade request.

### 2.5 Addresses

Addresses, keys and descriptors in requests and responses are encoded
with the [`[prefix]`](../configuration/reference#6-prefix-and-wallet) prefixes, so a
test chain uses its own. An address of another chain is rejected.

### 2.6 Versions

The interface follows bitcoind releases 30.0, 31.0 and 32.0. A
connection is served at one of them, and a method introduced by a later
release is answered with `method_not_found` (-32601), as by that release
of bitcoind.

| Version | Methods introduced |
| ------- | ------------------ |
| 30.0 | All others |
| 31.0 | `getmempoolcluster`, `getmempoolfeeratediagram`, `abortprivatebroadcast`, `getprivatebroadcastinfo` |
| 32.0 | `rpc.discover`, `getopenrpcinfo`, `exportasmap`, `addhdkey`, `derivehdkey`, `exportwatchonlywallet` |

A version is numbered as bitcoind's `version`, 10000 × major + 100 ×
minor + patch, so 32.0 is 320000. `bitcoind.protocol_minimum` and
`bitcoind.protocol_maximum` set the server's range (default 300000 and
320000). A value between releases stands for the release below it, and a
range that contains no release is a configuration error.

A connection is served at the highest release in the range, unless its
first request is `negotiateversion`, a `bs` extension:

```
$ curl -d '{"jsonrpc":"2.0","id":1,"method":"negotiateversion","params":[300000,310000]}' "http://localhost:8280/"
```

```json
{"jsonrpc": "2.0", "id": 1, "result": 310000}
```

**Parameters:** `minimum`, `maximum` (each unbounded if null or omitted).
The server answers with the highest release in both ranges, and serves
the connection at it from then on. With none in both ranges, it answers
`invalid_parameter` and closes the connection. `negotiateversion`
requires no credential, and is answered with -32600 (invalid request)
after the first request. The version lasts as long as the connection.

## 3. Blockchain

### getbestblockhash

The hash of the top confirmed block. **Parameters:** none.

### getblockcount

The height of the top confirmed block. **Parameters:** none.

```json
9
```

### getblockhash

The hash of the block at a height on the confirmed chain.
**Parameters:** `height`.

```
$ curl -d '{"jsonrpc":"2.0","id":1,"method":"getblockhash","params":[0]}' "http://localhost:8280/"
```

```json
{"jsonrpc": "2.0", "id": 1, "result": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"}
```

### getblock

A block. **Parameters:** `blockhash`, `verbosity` (1).

| Verbosity | Result |
| --------- | ------ |
| 0 | The block as hex |
| 1 | The block, with transaction hashes |
| 2 | The block, with transaction objects and fees |
| 3 | As 2, with each input's `prevout` |

Verbosity is a number, or a boolean read as 0 (`false`) or 1 (`true`),
and may be named `verbose`. Values below 0 are read as 0, and above 3 as 3.
The `coinbase_tx` field is not included. A block that is not confirmed has
`confirmations` of -1.

### getblockheader

A block header. **Parameters:** `blockhash`, `verbose` (`true`).
**Result:** the header as hex, or with `verbose` an object with its
height, confirmations, median time, chain work and adjacent hashes.

### getblockchaininfo

The state of the chain. **Parameters:** none.

```json
{
    "chain": "main",
    "blocks": 9,
    "headers": 9,
    "bestblockhash": "000000008d9dc510f23c2657fc4f67bea30078cc05a90eb89e84cc475c080805",
    "bits": "1d00ffff",
    "target": "00000000ffff0000000000000000000000000000000000000000000000000000",
    "difficulty": 1,
    "time": 1231473279,
    "mediantime": 1231471428,
    "verificationprogress": 1,
    "initialblockdownload": true,
    "chainwork": "0000000000000000000000000000000000000000000000000000000a000a000a",
    "size_on_disk": <bytes>,
    "pruned": false,
    "warnings": [],
    "bip9_softforks": {}
}
```

`headers` is the top candidate height, and `verificationprogress` the
ratio of `blocks` to `headers`. `size_on_disk` is the size of the store.
`bip9_softforks`, read by btcd clients such as lnd, lists csv, segwit and
taproot, each once it is active, with its `status`, `bit`, `startTime`,
`timeout`, `min_activation_height` and `since` (activation height). The pruning and signet fields are not included.

`chain` names the network of the configured genesis block: `main`,
`test` (testnet3), `testnet4`, `testnet5`, `regtest` or `signet`, and
otherwise `unknown`.

### getblockfilter

A block's client filter. **Parameters:** `blockhash`, `filtertype`
(`basic`). **Result:** `{"filter", "header"}`. Requires client filters,
and returns -1 without them.

### getblockstats

Statistics of a confirmed block, in satoshis. **Parameters:**
`hash_or_height`, `stats` (all). `utxo_size_inc` and
`utxo_size_inc_actual` are not provided.

### getchainstates

The chains being validated. **Parameters:** none. **Result:**
`{"headers", "chainstates"}`, with the confirmed chain, and the candidate
chain while it differs. The cache sizes are 0, and there is no snapshot.

### getchaintips

The tips of the confirmed and candidate chains. **Parameters:** none.
**Result:** the confirmed top as `active`, and the candidate top, if
higher, as `valid-headers` or `headers-only`.

### getchaintxstats

Transaction counts and rate over a window of blocks. **Parameters:**
`nblocks` (one month), `blockhash` (the top). A negative `nblocks` is read
as the default.

### getdeploymentinfo

The deployments at a block. **Parameters:** `blockhash` (the top).
**Result:** `{"hash", "height", "deployments"}`, with each deployment
whose soft forks are configured ([Soft Forks](../configuration/forks)):

- **bip34, bip66 and bip65** are of type `buried`, with their activation
  `height`.
- **csv, segwit, consensuscleanup** (BIP54) **and panic** (`bip360`,
  `bip_csmux`, `bip_panic`, `bip_hashcover`) are of type `bip9`, with a
  `bip9` object of `start_time`, `timeout`, `min_activation_height` and
  `status`, and `bit` while the deployment is signaled (`started` or
  `locked_in`). A deployment active from genesis has a `start_time` of
  -1, and one that is never signaled -2, with status `failed`.

`active` is true from the block below activation, as bitcoind reports
it. Taproot is not reported, as bitcoind no longer reports it.

### getdescriptoractivity

The receives and spends of descriptors, in blocks and in the memory
pool. **Parameters:** `blockhashes` (`[]`), `scanobjects` (`[]`),
`include_mempool` (`true`). `include_mempool` requires the address index,
and returns -1 without it. Blocks are reported in the order given. More
than `bitcoind.maximum_history` entries (if set) for a descriptor returns -37
(`limit_exceeded`).

### getdifficulty

The difficulty of the top block. **Parameters:** none.

### gettxout

An unspent output. **Parameters:** `txid`, `n`, `include_mempool`
(`true`). **Result:** `{"bestblock", "confirmations", "value",
"scriptPubKey", "coinbase"}`, or `null` if spent or unknown. `bs` has no
separate output set: an output is unspent if nothing spends it.

### gettxoutproof

The merkle proof of transactions in a block. **Parameters:** `txids`,
`blockhash` (found from the transactions). No transaction index setting
is required.

### verifytxoutproof

The transactions proven by a proof. **Parameters:** `proof`. **Result:**
an array of transaction hashes, empty if the proof is invalid.

### gettxoutsetinfo

Statistics of the unspent outputs. **Parameters:** `hash_type`
(`hash_serialized_3`), `hash_or_height` (the top), `use_index`
(`true`).

This scans the store, and may take a long time. It returns the fields of
both of bitcoind's forms, with and without the index, at any height and
with any hash type. `muhash` and `none` are also accepted. It requires
`bitcoind.enable_utxo`, and returns -32601 without it. With
`database.turbo`, the scan can be a heavy CPU consumer.

### scantxoutset

The unspent outputs of descriptors. **Parameters:** `action`,
`scanobjects` (`[]`).

| Action | Result |
| ------ | ------ |
| `start` | The outputs found |
| `status` | `null` |
| `abort` | `false` |

With the address index, each script is found directly, and `txouts` is
0. Without it, the store is scanned, which requires
`bitcoind.enable_utxo`, and returns -32601 without it. `desc` in the
result is inferred from the script. More than `bitcoind.maximum_history`
entries (if set) for a script returns -37 (`limit_exceeded`).

### scanblocks

The blocks whose client filters match descriptors. **Parameters:**
`action`, `scanobjects`, `start_height` (0), `stop_height` (the top),
`filtertype` (`basic`), `options` (ignored). Only `start` is supported.
Requires client filters. As filters are probabilistic, some blocks may
not contain a match.

### verifychain

Verifies the chain. **Parameters:** `checklevel` (3), `nblocks` (6).
**Result:** `true`. The store does not need verification, so this does
nothing.

### preciousblock

Prefers a block over another of equal work. **Parameters:** `blockhash`.
**Result:** `null`, once the chain is reorganized. A block already
confirmed returns -5.

### waitforblock

Waits for a block to be confirmed. **Parameters:** `blockhash`, `timeout`
(0, no limit). **Result:** `{"hash", "height"}` of the top. Returns when
the block is confirmed at any depth.

### waitforblockheight

Waits for the top to reach a height. **Parameters:** `height`, `timeout`
(0). **Result:** `{"hash", "height"}` of the top.

### waitfornewblock

Waits for a new top. **Parameters:** `timeout` (0), `current_tip`.
**Result:** `{"hash", "height"}` of the top.

The timeouts are in milliseconds. A connection waits for one of these at
a time.

## 4. Memory pool

The memory pool is the set of unconfirmed transactions that can be
confirmed.

### getmempoolinfo

The size and fee policy of the pool. **Parameters:** none.

| Field | Value |
| ----- | ----- |
| `loaded` | `true` |
| `size`, `bytes`, `total_fee` | The count, virtual size and fees of the pool |
| `usage` | The size of the pool's tables in the store |
| `maxmempool` | The free space of the store's volume |
| `mempoolminfee` | `pool.minimum_fee_rate`, or the maximum while the node is not current |
| `minrelaytxfee` | `pool.minimum_fee_rate` |
| `incrementalrelayfee` | `pool.minimum_fee_rate` |
| `unbroadcastcount` | `0` |
| `fullrbf` | `false` |

### getrawmempool

The transactions in the pool. **Parameters:** `verbose` (`false`),
`mempool_sequence` (`false`). `mempool_sequence` is always 0.

### getmempoolentry

A transaction in the pool. **Parameters:** `txid`. **Result:** its size,
time, height, fees, and ancestor and descendant totals.

### getmempoolancestors

The pooled ancestors of a pooled transaction. **Parameters:** `txid`,
`verbose` (`false`).

### getmempooldescendants

The pooled descendants of a pooled transaction. **Parameters:** `txid`,
`verbose` (`false`).

### gettxspendingprevout

The spenders of outputs. **Parameters:** `outputs`, `options`.
**Result:** each output, with its `spendingtxid` if spent. A pooled
spender is returned before a confirmed one. No index setting is
required.

### savemempool

Writes the pool to `mempool.dat` in the store directory. **Parameters:**
none. **Result:** `{"filename"}`. The file is version 1.

### importmempool

Submits the transactions of a `mempool.dat` file on the server.
**Parameters:** `filepath`, `options` (ignored). **Result:** `{}`.
Transactions that are rejected are skipped.

## 5. Transactions

### getrawtransaction

A transaction, confirmed or unconfirmed. **Parameters:** `txid`,
`verbosity` (0), `blockhash` (ignored).

| Verbosity | Result |
| --------- | ------ |
| 0 | The transaction as hex |
| 1 | The transaction, with its block and confirmations |
| 2 | As 1, with each input's `prevout` and the fee |

No transaction index setting is required. Verbosity is a number, or a
boolean read as 0 (`false`) or 1 (`true`), and may be named `verbose`.

### sendrawtransaction

Submits a transaction to the memory pool. **Parameters:** `hexstring`,
`maxfeerate` (0.10 bitcoin per thousand virtual bytes, 0 disables),
`maxburnamount` (0). **Result:** the transaction hash. The pool accepts
transactions only when the node is current. Errors carry bitcoind's
messages: "TX decode failed. Make sure the tx has at least one input."
(-22), "Unspendable output exceeds maximum configured by user
(maxburnamount)" (-25), "Fee exceeds maximum configured by user (e.g.
-maxtxfee, maxfeerate)" (-25), "Inputs missing or spent" (-25),
"Transaction outputs already in utxo set" (-27), and otherwise the reject
reason (-26).

### testmempoolaccept

Tests whether transactions would be accepted to the memory pool.
**Parameters:** `rawtxs`, `maxfeerate` (0.10 bitcoin per thousand
virtual bytes, 0 disables). **Result:** for each,
`{"txid", "wtxid", "allowed", "reject-reason"}`. The transactions are
tested as one package. As by bitcoind, `reject-reason` is
`txn-already-in-mempool` for a pooled transaction, `txn-already-known` for
a confirmed one with an unspent output, `missing-inputs` for unknown or
spent inputs, `max-fee-exceeded` for one above `maxfeerate`, and
otherwise the reject reason.

### submitpackage

Submits a package of up to 25 transactions to the memory pool.
**Parameters:** `package`, `maxfeerate` (0.10 bitcoin per thousand virtual
bytes, 0 disables), `maxburnamount` (0). An unspendable output above
`maxburnamount` is refused with "Unspendable output exceeds maximum
configured by user (maxburnamount)" (-25), and a transaction whose fee
rate exceeds `maxfeerate` fails the package with "max feerate exceeded".

### createrawtransaction

Creates an unsigned transaction. **Parameters:** `inputs`, `outputs`,
`locktime` (0), `replaceable` (`true`), `version` (2).

### decoderawtransaction

Decodes a transaction. **Parameters:** `hexstring`, `iswitness`.
**Result:** the transaction, including its `hex`.

### decodescript

Decodes a script. **Parameters:** `hexstring`.

### combinerawtransaction

Combines the signatures of partially signed copies of a transaction.
**Parameters:** `txs`.

### createpsbt

Creates a PSBT. **Parameters:** `inputs`, `outputs`, `locktime` (0),
`replaceable` (`true`), `version` (2), `psbt_version` (2).

### converttopsbt

Converts a transaction to a PSBT. **Parameters:** `hexstring`,
`permitsigdata` (`false`), `iswitness`, `psbt_version` (2).

### decodepsbt

Decodes a PSBT, version 0 or 2. **Parameters:** `psbt`.

### analyzepsbt

The state of a PSBT, and its next role. **Parameters:** `psbt`.

### combinepsbt

Combines PSBTs of the same transaction. **Parameters:** `txs`.

### finalizepsbt

Finalizes a PSBT, and optionally extracts its transaction.
**Parameters:** `psbt`, `extract` (`true`).

### joinpsbts

Joins the inputs and outputs of PSBTs. **Parameters:** `txs`.

### utxoupdatepsbt

Adds the previous outputs, and the scripts and derivations of matching
descriptors, to a PSBT. **Parameters:** `psbt`, `descriptors` (`[]`).

## 6. Mining

### getblocktemplate

A template of the block above the confirmed top, from the pool (BIP22,
BIP145). **Parameters:** `template_request`. Only `template` mode is
served, without proposals. `version` signals the configured deployments
([Signaling](../configuration/forks#6-signaling)). `rules` lists each
deployment configured and active at the template (csv, segwit, taproot,
consensuscleanup, panic), and `vbavailable` names each one signaled in
`version`, with its bit. A rule of what the client builds is marked `!`
and must be declared in the request's `rules`, or the error is -8:
segwit while `bip141` is active (the witness commitment), and
consensuscleanup while `bip54_coinbase` is active (the coinbase locktime
and sequence). Other rules apply to the transactions, which the node
selects, and need not be declared. `mintime` is
the earliest time the block can have: past the median time past, at or
after the parent's time before BIP113, and within the timewarp limits of
BIP94 and BIP54 at the edges of a retarget period. On a signet, the
block solution is also built by the client, so the request must declare
`signet`, and the result carries `!signet` and `signet_challenge`. A request carrying the `longpollid` of a previous result
waits until the template is replaced, then answers with the new one; an
id of an earlier top or template is answered at once. Each transaction carries `data`, `txid`,
`hash`, `depends`, `fee`, `sigops` and `weight`, and the result carries
`default_witness_commitment` once segwit is active. Until the node is
current and pooling, the error is -10.

### getmininginfo

The mining state. **Parameters:** none. `networkhashps` is computed from
the difficulty. `pooledtx` is the count of confirmable pool transactions,
and `blockmintxfee` is `pool.minimum_fee_rate`.

### getnetworkhashps

The hash rate over a window of blocks. **Parameters:** `nblocks` (120),
`height` (the top).

### submitblock

Submits a block (BIP22). **Parameters:** `hexdata`, `dummy` (ignored).
**Result:** `null` when the block is accepted, `duplicate`,
`duplicate-invalid`, `duplicate-inconclusive` or `inconclusive`, or the
reject reason. A block that cannot be decoded returns -22. The result is
sent once the block is found confirmable or not, and a block that does
not then extend the candidate chain is `inconclusive`. A submitted block is
always fully validated. One on a weaker branch, with a valid header and a
branch of at least minimum work, is archived, so it can win a later
reorganization. A block whose parent is unconfirmable returns
`bad-prevblk`, and an internal failure returns -32603.

### submitheader

Submits a block header. **Parameters:** `hexdata`. **Result:** `null`.

## 7. Network

### getnetworkinfo

The state of the network. **Parameters:** none. `version` is the
version of the connection (§2.6), and `subversion` its bitcoind user
agent, such as `/Satoshi:32.0.0/`.

### getconnectioncount

The number of peer connections. **Parameters:** none.

### getpeerinfo

The connected peers. **Parameters:** none. `presynced_headers`,
`synced_headers` and `synced_blocks` are -1, and `inflight` and
`permissions` are empty, as they are not tracked per peer.

### getnettotals

The bytes sent and received. **Parameters:** none.

### getnodeaddresses

Addresses from the address pool. **Parameters:** `count` (1, 0 for all),
`network`.

### getaddrmaninfo

The address pool, by network. **Parameters:** none.

### addnode

Connects to a peer. **Parameters:** `node`, `command`, `v2transport`
(`false`). `add` connects now and keeps reconnecting, `onetry` connects
once, and `remove` disconnects.

### getaddednodeinfo

The connected manual peers. **Parameters:** `node`.

### disconnectnode

Disconnects a peer. **Parameters:** `address` or `nodeid`. A manual peer
reconnects.

### setnetworkactive

Suspends or resumes the network. **Parameters:** `state`. **Result:** the
resulting state.

### ping

**Parameters:** none. **Result:** `null`. `bs` pings each peer on its own
schedule.

## 8. Utility

### validateaddress

Validates an address. **Parameters:** `address`. An invalid address
returns only `{"isvalid": false}`.

### createmultisig

Creates a multisig script. **Parameters:** `nrequired`, `keys`,
`address_type` (`legacy`). Up to 16 keys.

### deriveaddresses

Derives addresses from a descriptor. **Parameters:** `descriptor`,
`range`. Up to 10,000 addresses. The checksum is optional.

### getdescriptorinfo

Analyzes a descriptor. **Parameters:** `descriptor`.

### verifymessage

Verifies a signed message. **Parameters:** `address`, `signature`,
`message`.

### estimatesmartfee

The fee rate for a transaction to confirm within a number of blocks.
**Parameters:** `conf_target` (1 to 1008), `estimate_mode` (`economical`,
the default, or `conservative`). **Result:** `feerate`, in BTC per 1000
virtual bytes, and `blocks`, or `errors` and `blocks` without an estimate.

The estimate is the lowest fee rate at which a transaction is projected
into a block within the target, from the memory pool and the fee rates of
recent arrivals: their mean over the last 12 blocks (`economical`), or the
mean of the busiest 32 blocks per block of the target, of the last 144,
and at least the economical value (`conservative`). Each leaves a quarter
of a block below the estimate. A target of 1 is estimated as 2, and
`blocks` is 2, as for bitcoind
([Fee Estimation](../architecture/node/fees/index)). It is never below
`pool.minimum_fee_rate`. Estimates require `peer.enable_relay`.

### getindexinfo

The indexes. **Parameters:** `index_name`. **Result:** `txindex`, and the
basic block filter index when client filters are stored.

## 9. Control

### help

The served methods, as one line, or the usage of a method, at the
version of the connection (§2.6). **Parameters:** `command`.

### rpc.discover

The OpenRPC description of the methods. **Parameters:** `show_hidden`.

### getopenrpcinfo

As [`rpc.discover`](#rpcdiscover).

### getrpcinfo

The active commands and the log path. **Parameters:** none.

### getmemoryinfo

**Parameters:** `mode` (`stats`). **Result:** zeros, as `bs` locks no
memory.

### uptime

Seconds since the server started. **Parameters:** none.

### logging

The log levels of `bs` (see [Admin Console](admin#log_subscribe)), which
can be read but not changed. **Parameters:** `include`, `exclude`.

## 10. Wallet

A wallet watches the addresses of its descriptors, which are public
output script descriptors
([BIP380](https://github.com/bitcoin/bips/blob/master/bip-0380.mediawiki)).
It holds no keys, so it can neither sign nor send, and is served as a
bitcoind wallet with private keys disabled. A wallet belongs to its
connection: it is created on it, lasts until it closes, and is seen by no
other connection. Its balances, coins and transactions are read from the
address index at each request, so a wallet needs no rescan, and its
unconfirmed transactions are those of the pool that can confirm, every
conflicting one included.

A request names its wallet by the HTTP path `/wallet/{name}`, as for
bitcoind. Without one, it is the only wallet of the connection: with none
it is answered with `wallet_not_found`, and with more than one with
`wallet_not_specified`. A ranged descriptor is scanned from index 0 until 20 consecutive
addresses are unused past the last used one.

### createwallet

Creates a wallet. **Parameters:** `wallet_name`,
`disable_private_keys`, `blank`, `passphrase`, `avoid_reuse`,
`descriptors`, `load_on_startup`, `external_signer`. Only a watch-only
descriptor wallet is created (`disable_private_keys` true, `descriptors`
true, no passphrase, no external signer), otherwise it is answered with
`wallet_error`.

### loadwallet

**Parameters:** `filename`, `load_on_startup`. Wallets are not stored, so
a wallet of the connection is answered with `wallet_already_loaded`, and
any other with `wallet_not_found`.

### unloadwallet

Removes a wallet. **Parameters:** `wallet_name`, `load_on_startup`.

### listwallets

The names of the connection's wallets.

### listwalletdir

An empty list, since wallets are not stored.

### getwalletinfo

The wallet's name, transaction count and last processed block, as
bitcoind's, with private keys disabled, no key pool, and `blank` as
created.

### importdescriptors

Adds descriptors to the wallet. **Parameters:** `requests`, each with
`desc`, `timestamp`, and optionally `active`, `internal`, `range`,
`next_index` and `label`. A descriptor must have its checksum and no
private key. An active descriptor must be ranged, and replaces the active
one of its address type and branch (receive or change). A descriptor
already imported is replaced. Each request is answered with its
`success`, and an `error` if it fails.

### listdescriptors

The wallet's descriptors, each with its `timestamp` and `active`, and
`internal`, `range` and `next_index` where they apply. **Parameters:**
`private`, which must be false.

### getbalance

The wallet's balance, in bitcoin. **Parameters:** `dummy` (omitted or
`"*"`), `minconf`, `include_watchonly`, `avoid_reuse`. It is the value of
the outputs to the wallet that are unspent by a confirmed or unconfirmed
transaction, with at least `minconf` confirmations, without immature
coinbase outputs.

### getbalances

The `mine` balances, `trusted` (confirmed), `untrusted_pending`
(unconfirmed) and `immature` (coinbase outputs under 100 confirmations),
and the last processed block.

### listunspent

The wallet's unspent outputs. **Parameters:** `minconf`, `maxconf`,
`addresses`, `include_unsafe`, `query_options`. An unconfirmed output is
`safe: false`, and omitted unless `include_unsafe`. Each output is
`spendable: false`, since the wallet holds no keys.

### getnewaddress

The next unused receive address of the wallet's active descriptor of the
address type. **Parameters:** `label`, `address_type` (`legacy`,
`p2sh-segwit`, `bech32` or `bech32m`, default `bech32`). Each address
issued advances the descriptor past it and past any used address. A
wallet with no active descriptor of the type is answered with
`wallet_keypool_ran_out`.

### getrawchangeaddress

The next unused change address, as for `getnewaddress`. **Parameters:**
`address_type`.

### getaddressinfo

Describes an address. **Parameters:** `address`. `ismine` is true for an
address scanned from one of the wallet's descriptors, with its
`parent_desc` and `ischange`.

### rescanblockchain

**Parameters:** `start_height`, `stop_height`. The address index makes a
rescan unnecessary, so it returns the heights at once.

The other wallet methods, those that sign, send, label or store, are
answered with `method_not_found` (§12).

## 11. Notifications

### getzmqnotifications

The [ZMQ](zeromq) topics and their addresses. **Parameters:**
none. Every topic is published on every `[zmq]` address.

## 12. Methods not served

| Methods | Reason | Error |
| ------- | ------ | ----- |
| Wallet methods other than those of §10, `signrawtransactionwithkey`, `descriptorprocesspsbt`, `signmessagewithprivkey` | Signing belongs in the wallet, so private keys never reach the server | -32601 |
| `prioritisetransaction`, `getprioritisedtransactions`, `getmempoolcluster` | Not yet implemented | -33 |
| `invalidateblock`, `reconsiderblock` | The store does not record a valid block as invalid by command | -32601 |
| `pruneblockchain` | Dynamic pruning is not supported | -1 |
| `dumptxoutset`, `loadtxoutset` | These serve assumeutxo, which starts a node from an output set it has not validated | -32601 |
| `getblockfrompeer` | Refills dynamically pruned blocks, and dynamic pruning is not supported | -32601 |
| `setban`, `listbanned`, `clearbanned` | A peer that violates the protocol is disconnected, and none is banned (see [P2P](p2p#26-misbehavior)) | -20 |
| `exportasmap` | Not yet implemented | -1 |
| `abortprivatebroadcast`, `getprivatebroadcastinfo` | Private broadcast is experimental in bitcoind, and not supported | -32601 |
| `stop` | The server is stopped at its console or by signal, not by a client | -32601 |
| Test methods | These control bitcoind's own test suite | -32601 |