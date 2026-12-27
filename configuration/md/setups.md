# Common Setups

## 1. Sync to a height and stop

```ini
[node]
maximum_height = 900,000
```

`bs` will not download a block above that height.

## 2. Milestone sync

A milestone is a block you have previously validated and therefore know
to be valid, which implies that all preceding blocks are valid. A
milestone sync verifies the identity of the milestone block and all of
its ancestors, and validates the blocks above it. The default milestone
is block 950,000.

```ini
[bitcoin]
milestone = 000000000000000000010b93c9ea1c29fea277383f0f7d1f26de8b5802e885ff:950000
```

Pruning reduces download and store size under a milestone sync. With
`node.limited_blocks`, blocks under the milestone are downloaded and stored
without the input scripts and witnesses of their transactions, other than
the coinbase, which is stored whole. The node serves only blocks above the
milestone to peers.

```ini
[node]
limited_blocks = true
```

> **Fixed at store creation.** The values are recorded in the store when
> the store is created. Each time the store is opened, the recorded
> values are used in place of the configured values, and a configured
> value that differs from its recorded value is logged. Changing them
> requires a new store ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).

### Querying pruned blocks

A pruned block keeps its header, its transaction hashes, every output,
the outpoint and sequence of every input, its coinbase whole, and the
sizes, values and fees of its transactions. So blocks and transactions
can still be listed, outputs and spends followed, and details given, but
a whole pruned block or transaction, or a pruned input's script or
witness, cannot be served:

| Interface | Refused for a pruned block or transaction |
| --------- | ----------------------------------------- |
| [Native](../interfaces/native#25-pruned-blocks) | `block`, `block_tx`, `block_tx_input_script`, `tx`, `input_script` and `input_witness` return 404. `inputs` and `input` return each input's `point` and `sequence`, as JSON only. |
| [Bitcoind RPC](../interfaces/bitcoind-rpc) | `getblock`, `getblockstats` and `getdescriptoractivity` return "Block not available (pruned data)" or -1; `getrawtransaction`, and `gettxspendingprevout` with `return_spending_tx`, return -5. |
| [Bitcoind REST](../interfaces/bitcoind-rest) | `block`, `block/notxdetails`, `blockpart` and `tx` return 404. |
| [BTCD](../interfaces/btcd) | `rescanblocks` and `searchrawtransactions` return -5. |
| [Electrum](../interfaces/electrum) | `blockchain.transaction.get` returns a daemon error. |
| [Esplora](../interfaces/esplora) | A transaction, a raw block, a page of block transactions, or a page of address transactions that includes one, returns 404. |
| [P2P](../interfaces/p2p#notfound) | A requested block is not served, as not found. |

The coinbase of a block pruned before schema 4.0.33 was stored without
its script, and is refused as well
([Store Migration](migration)).

## 3. Full validation

To validate every block, set the milestone to the genesis block:

```ini
[bitcoin]
milestone = 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f:0
```

> **Fixed at store creation.** The value is recorded in the store when
> the store is created. Each time the store is opened, the recorded
> value is used in place of the configured value, and a configured
> value that differs from it is logged. Changing it requires a new
> store ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).

## 4. Checkpoints

Checkpoints are consensus checks, and removing them is a hard fork.
However, to do so set a checkpoint to the genesis block:

```ini
[bitcoin]
checkpoint = 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f:0
```

## 5. Admin site

`bs` serves its own administrative site. The admin service also serves
the full native REST interface, which the site uses, so `[native]` need
not be enabled. It is enabled by default, for the local machine only
(`127.0.0.1`), on port 8080 on mainnet ([Conventional Ports](ports)). Setting `bind`
replaces the default address. To also listen on the IPv6 loopback:

```ini
[admin]
bind = 127.0.0.1
bind = [::1]
```

To disable the admin site, set `connections = 0`. To reach it from
other machines, bind an external address such as `0.0.0.0`, and
secure it ([Secure connections](services#2-secure-connections)).

To view the admin site open `http://localhost:8080` in a browser. The site
makes its admin and native requests over one websocket to the address it
was loaded from. Its pages
are admin REST queries rendered as HTML, the default for a browser request.
The same paths return data when JSON is requested, with `format=json` or an
`Accept: application/json` header.

The site's navigation is Mining, Logs, Events, Explorer and Wallet, and
its title opens the Overview. Mining lists each rig of the mining pool
by service, with its hash rate, shares and rejections, and the blocks
found ([`mining_subscribe`](../interfaces/admin#mining_subscribe)). A
rig's dot is blue, and green once it has found a block, and the Mining
link turns green on a new block. Faults are always subscribed:
the Logs link turns red while any is uncleared, until Clear faults.
Logs shows faults only by default, filtered at the server by the
selected levels. Pausing ends the subscription, and nothing logged while
paused is replayed. Logs and Events keep the newest 1,000 entries of
each level or event. With browser notifications enabled, which require
https or localhost, each new block or fault raises one.

The Explorer link, and the Overview's top, pool size and fee rate, open
the block explorer at an http or https `native.advertise` URL, of the
page's scheme if there is one. The Wallet link opens the explorer's
wallet page, given the `wallet.account` descriptors
([Block explorer](#6-block-explorer)). By default `[native]` is
advertised at `localhost`, which serves a browser on the same machine.
For a browser elsewhere, advertise the address at which it reaches the
explorer:

```ini
[native]
advertise = explorer.example.com
```

An `advertise` URL without a scheme is advertised as both http and https,
each on its port. Without one, or with `[native]` disabled, the links
are disabled.

To serve a custom admin site from a directory instead of the embedded site,
set `folders.admin`. A request for `/` returns `admin.default`
(`index.html`).

The admin interface is libbitcoin's own, and provides:

- HTTP and websocket on each port. Over a websocket, each frame is one
  request path, `log_subscribe` and `event_subscribe` stream the node's
  log and events, and `mining_subscribe` its mining rigs.
- The full [native interface](../interfaces/native), under the `[admin]`
  settings.
- TLS on its `safe` addresses ([Secure connections](services#2-secure-connections)), with optional client certificates
  ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)), restricted by REST method names.

## 6. Block explorer

The native REST interface serves the block explorer. It is enabled by
default, for the local machine only (`127.0.0.1`), on port 8180 on
mainnet. Setting `bind` replaces the default address. To also listen on
the IPv6 loopback:

```ini
[native]
bind = 127.0.0.1
bind = [::1]
```

To disable it, set `connections = 0`. To view the block explorer open
`http://localhost:8180` in a browser. By default it is available once the
chain is current ([Until current](services#until-current)).

The explorer is the native REST interface rendered as HTML, the default for a
browser request. The same paths return each result in any of four formats,
chosen with `format=` or the `Accept` header:

| Format | Media type | Result |
| ------ | ---------- | ------ |
| `html` | `text/html` | The explorer page |
| `json` | `application/json` | JSON |
| `text` | `text/plain` | Hex encoded bytes |
| `data` | `application/octet-stream` | Raw bytes |

For example, the genesis block header as JSON:

```
http://localhost:8180/v1/block/confirmed/0/header?format=json
```

returns:

```json
{
    "hash": "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f",
    "version": 1,
    "previous": "0000000000000000000000000000000000000000000000000000000000000000",
    "merkle_root": "4a5e1e4baab89f3a32518a88c31bc87f618f76673e2cc77ab2127b7afdeda33b",
    "timestamp": 1231006505,
    "bits": 486604799,
    "nonce": 2083236893
}
```

Every path, with examples, is documented in
[Native REST](../interfaces/native).

Query options, besides `format`:

| Option | Applies to | Purpose |
| ------ | ---------- | ------- |
| `witness=false` | block, transaction and input paths | Omit witness data |
| `turbo=false` | address paths | Run the query on one thread instead of all (see `database.turbo`) |
| `stop=true` | subscribe paths | End the subscription |

Each block and template page has Previous and Next links across
heights; Next from the confirmed top opens the template of the next
block. "Blocks" in the navigation draws the confirmed chain, the
candidate headers above it and each stored weak branch beside it, with
the template at the top, and "Transactions" lists the confirmable
transactions of the pool, each with when it was received. A block or template page's Details
section draws the block's or template's transactions as a treemap, area
by virtual size and color by fee rate, outlined by cluster, with a panel
for each transaction.

An input or output path, such as `/v1/output/{tx hash}/{index}`, opens
its transaction's page with that row highlighted. An input or output
shows its script type, its script as mnemonic or hex, its witness stack
and its sequence, an OP_RETURN output shows as Unspendable, and clicking
its number copies its point (`{tx hash}:{index}`).

The wallet (`/v1/wallet`) watches accounts by their public output
script descriptors ([`account`](../interfaces/native#account)), entered
on the page or, when opened from the admin site, its `wallet.account`
descriptors. It shows each account's balance, transactions, unconfirmed
outcomes and conflicts, kept current over a websocket, with a browser
notification for each change. The accounts are kept for the life of the
browser tab. An account's page (`/v1/account/{descriptor}`) shows one
account the same way. Neither holds a private key.

The web miner (`/v1/miner`) mines in the browser over the advertised
`stratum_v1` WS/WSS URL, or `stratum_v2` where it is advertised and
chosen in its settings. A page served over https can reach only a WSS
service.

To serve a custom block explorer from a directory instead of the embedded
site, set `folders.native`. A request for `/` returns `native.default`
(`index.html`).

The native interface is libbitcoin's own, and provides:

- HTTP and websocket on each port. Over a websocket, each frame is one
  request path, and the `subscribe` paths (top, block, transaction,
  output, address and template) push notifications.
- Data, text, JSON and HTML formats for each path.
- TLS on its `safe` addresses ([Secure connections](services#2-secure-connections)), with optional client certificates
  ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)), restricted by REST method names.

## 7. Electrum server

Electrum on its assigned ports ([Conventional Ports](ports)), clear and secure ([Secure connections](services#2-secure-connections)):

```ini
[electrum]
bind = 0.0.0.0
safe = 0.0.0.0
connections = 100
cert_path = server.pem
key_path = server.key
```

Beyond the standard Electrum transports (TCP and TLS), `bs` provides:

- HTTP and websocket on the same ports. Subscriptions need a full duplex
  transport (TCP or websocket), so an HTTP connection's subscriptions
  are held until it upgrades to a websocket.
- Client certificates on its `safe` addresses ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)), restricted by RPC method names. A credential
  refuses raw TCP clients.

## 8. Bitcoind RPC

The RPC service listens on its default port, 8280, here limited to
the local machine.

```ini
[bitcoind]
bind = 127.0.0.1
bind = [::1]
connections = 10
credential = user:password
```

A credential may end with a list of the methods it permits ([Authentication](services#3-authentication)), here
three RPC methods and the matching REST block request:

```ini
[bitcoind]
credential = reader:password:getblockcount,getblockhash,getblock,block
```

Beyond the standard bitcoind interfaces (JSON-RPC over HTTP, and REST),
`bs` provides:

- JSON-RPC over websocket and raw TCP on the same ports.
- TLS on its `safe` addresses ([Secure connections](services#2-secure-connections)), with optional client certificates
  ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)) for REST as well as RPC, restricted by RPC and REST
  method names, which are distinct. A credential refuses raw TCP clients.

## 9. BTCD RPC

The btcd RPC service listens on its default port, 8480, here limited
to the local machine:

```ini
[btcd]
bind = 127.0.0.1
bind = [::1]
connections = 10
credential = user:password
```

The BTCD interface is the Bitcoind RPC interface ([Bitcoind RPC](#8-bitcoind-rpc)) with btcd's
methods added. Unlike btcd's own implementation, the methods it inherits
behave exactly as they do in `[bitcoind]`.

A websocket or raw TCP client may authenticate after connecting, with
btcd's `authenticate` method. A failed `authenticate` closes the
connection. A request for a method the credential does not permit returns
an invalid parameters error.

Beyond the standard btcd transports (HTTP and websocket, with TLS),
`bs` provides:

- JSON-RPC over raw TCP on the same ports.
- Client certificates on its `safe` addresses ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)), restricted by RPC method names. Raw TCP clients
  authenticate with `authenticate`.

## 10. ZMQ notifications

ZMQ publishes on its default port, 8380, here limited to the local
machine.

```ini
[zmq]
bind = 127.0.0.1
bind = [::1]
connections = 10
```

Beyond the standard bitcoind notifications, `bs` provides CurveZMQ on its
`safe` addresses ([Secure connections](services#2-secure-connections)): encrypted notifications, optionally only to
the client keys listed in `zmq.cert`.

## 11. Esplora

The Esplora service, on its assigned port:

```ini
[esplora]
bind = 0.0.0.0
connections = 100
```

To serve existing Esplora clients, bind it to the port they expect
instead ([Conventional Ports](ports)). `esplora.maximum_history` limits the entries returned for
one address.

Beyond the standard Esplora interface, `bs` provides:

- Websocket on the same ports. Each frame is one request path, and a
  request with a body (a broadcast) follows the path with a newline and
  the body.
- TLS on its `safe` addresses ([Secure connections](services#2-secure-connections)), with optional client certificates
  ([Authentication](services#3-authentication)).
- Credentials ([Authentication](services#3-authentication)), restricted by REST method names.

## 12. Client filters (BIP157/158)

```ini
[node]
provide_filters = true
```

A store created with `provide_filters` indexes client filters. A store
created without it cannot serve them, and `provide_filters = true` then
stops `bs` at startup. Client filters require unpruned blocks
(`node.limited_blocks = false`).

> **Fixed at store creation.** The value is recorded in the store when
> the store is created. Each time the store is opened, the recorded
> value is used in place of the configured value, and a configured
> value that differs from it is logged. Changing it requires a new
> store ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).

## 13. Disable the address index

The address index is enabled by default. Setting the `outs` table's
buckets to 0 disables it:

```ini
[table.outs]
buckets = 0
```

> **Fixed at store creation.** The value is recorded in the store when
> the store is created. Each time the store is opened, the recorded
> value is used in place of the configured value, and a configured
> value that differs from it is logged. Changing it requires a new
> store ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).

## 14. Silent payments

Silent payments are indexed from `node.silent_start_height`, and never below
taproot activation, so 0 indexes from there. The index is served to Sparrow
by the `[sparrow]` service, the Electrum protocol with silent payment
extensions:

```ini
[node]
silent_start_height = 0

[sparrow]
bind = 0.0.0.0
safe = 0.0.0.0
connections = 100
cert_path = server.pem
key_path = server.key
```

The Sparrow interface is the Electrum interface with silent payment and
block statistics methods added, and provides the same transports and
security as `[electrum]` ([Electrum server](#7-electrum-server)).

> **Fixed at store creation.** The value is recorded in the store when
> the store is created. Each time the store is opened, the recorded
> value is used in place of the configured value, and a configured
> value that differs from it is logged. Changing it requires a new
> store ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).

## 15. Anonymizing networks

`bs` connects to peers over Tor and I2P as well as the clear network, and
can bridge between them.

### Tor

Outbound through Tor's SOCKS5 proxy, inbound through a Tor hidden service
(`HiddenServiceDir` and `HiddenServicePort` in `torrc`) pointing at the node's
listening port, and onion address gossip:

```ini
[outbound]
socks = 127.0.0.1:9050
seed = <first seed onion address>.onion
seed = <second seed onion address>.onion

[inbound]
self = <hidden service onion address>.onion

[peer]
gossip_tor = true
```

`inbound.self` advertises the hidden service address to peers, so they can
connect to the node over Tor. Seeds are connected through the proxy, so the default seeds work where Tor
can reach them. An onion-only node lists onion seeds.

`outbound.socks` proxies the outbound session and its seeds. Manual peers
([Fixed peers](#16-fixed-peers)) use their own `manual.socks`. Each takes an optional
`username` and `password`.

### I2P

Outbound through the SOCKS5 proxy pointed at an I2P router's SOCKS port,
inbound through the router's SAM bridge, and I2P address gossip. The
destination key file is created if it does not exist, and the I2P address
derived from it is advertised to peers, so `inbound.self` is not needed:

```ini
[outbound]
socks = 127.0.0.1:4447
seed = <first seed destination>.b32.i2p
seed = <second seed destination>.b32.i2p

[inbound]
sam = 127.0.0.1:7656
key_path = i2p.key

[peer]
gossip_i2p = true
```

Seeds are connected through the proxy, which reaches only I2P destinations,
so an I2P node lists I2P seeds. I2P has no ports, so none is given.

`outbound.socks` proxies the outbound session and its seeds. Manual peers
([Fixed peers](#16-fixed-peers)) use their own `manual.socks`. Each takes an optional
`username` and `password`.

### Bridging

`bs` can reach peers on the clear network (IPv4 and IPv6), Tor and I2P. A
node on more than one of them is a bridge: it relays blocks, transactions
and addresses between them. Three things place a node on a network:

- **Gossip.** The `peer.gossip_*` settings select the address types the
  node accepts, keeps, connects to and relays. An address of a network
  that is not gossiped is dropped when it is received or loaded.
- **Outbound.** With `outbound.socks`, every outbound connection goes
  through the proxy, clear addresses included (for Tor, through exit
  relays). Without it, outbound connects directly, and only to IP
  addresses. An onion or I2P address that is gossiped but cannot be
  connected to is still kept and relayed. Manual peers use their own
  `manual.socks`.
- **Inbound.** The node accepts on each `inbound.bind` (by default
  `0.0.0.0:8333`, every IPv4 adapter), on a Tor hidden service that
  forwards to a binding, and on the I2P SAM bridge when `inbound.sam` is
  set.

| Setting | Default | Addresses |
| ------- | ------- | --------- |
| `gossip_ipv4` | true | IPv4 |
| `gossip_ipv6` | false | IPv6 and CJDNS |
| `gossip_tor` | false | Tor v3 onion |
| `gossip_i2p` | false | I2P |

Onion and I2P addresses are relayed only in address v2 messages (BIP155,
`peer.enable_address_v2`, on by default).

Every gossiped `inbound.self`, and the I2P address derived from
`inbound.key_path`, is sent to every peer in address messages, on every
network. The first `inbound.self` is also sent in each version message
when it is an IP address. A node that advertises a clear address and an
onion address therefore tells every peer, onion peers included, that both
are the same node.

**Bridging, desired.**

Bridges are necessary to the network. Without them, Tor-only and I2P-only
nodes would form separate networks, each with its own blocks and
transactions, unable to reach the rest of Bitcoin. Tor and I2P nodes
reach blocks and transactions from the clear network through bridges,
and their addresses reach clear nodes. A bridge suits a node whose IP address is already public,
such as a server, since bridging gives up the anonymity of its onion or
I2P address. Clear outbound and inbound, with Tor peers accepted through a
hidden service:

```ini
[inbound]
bind = 0.0.0.0
self = <public IP address>
self = <hidden service onion address>.onion

[peer]
gossip_ipv4 = true
gossip_tor = true
```

Outbound connections go directly to clear peers, without Tor's latency.
Onion peers connect in through the hidden service, and onion addresses
are relayed to clear peers. Adding `outbound.socks` would also connect
out to onion peers, but would send every clear outbound connection
through Tor exit relays.

**Bridging, avoided.**

A node run for privacy stays on one anonymity network:

- Advertising a clear address beside an onion or I2P address links them,
  as above.
- Clear connections expose the node's IP address, and a node seen on
  both networks can be linked by what and when it relays.
- Clear peers reached through Tor exit relays depend on those relays,
  which can observe, delay or filter the traffic. Onion peers are reached
  without exit relays.

A Tor-only node:

```ini
[outbound]
socks = 127.0.0.1:9050
seed = <first seed onion address>.onion
seed = <second seed onion address>.onion

[inbound]
bind = 127.0.0.1
self = <hidden service onion address>.onion

[peer]
gossip_ipv4 = false
gossip_tor = true
```

- `gossip_ipv4 = false` keeps clear addresses out of the address pool,
  so no connection goes through an exit relay and no clear address is
  relayed.
- The loopback binding accepts only connections from the hidden service
  (`HiddenServicePort 8333 127.0.0.1:8333` in `torrc`), not from the clear
  network.
- Only the onion address is advertised.
- Manual peers connect directly unless `manual.socks` is set.

An I2P-only node is the same with the I2P proxy and seeds
(above), `gossip_i2p = true` in place of `gossip_tor`, and the
loopback binding, since inbound I2P connections arrive through the SAM
bridge.

**Tor and I2P together.**

A node can accept on both, through a hidden service and the SAM bridge,
but its one outbound proxy reaches only one network. With gossip of the
other network on, its addresses are relayed, and outbound attempts to
them through the proxy fail. Advertising both addresses links them, as
with a clear address.

## 16. Fixed peers

```ini
[manual]
peer = 192.168.0.10
peer = 192.168.0.11

[outbound]
connections = 0

[inbound]
connections = 0
```

Manual peers are automatically reconnected after a delay
(`network.retry_timeout_seconds`) when they drop.
`outbound.connections = 0` disables the outbound session, which otherwise
connects to peers from the address pool, and `inbound.connections = 0`
disables the inbound session, which otherwise accepts peers that connect to
the node. The node then exchanges only with the peers listed.

## 17. Peer services and policy

What the node provides to and requires of its peers, and its transaction
policy:

```ini
[node]
limited_blocks  = true      # pruned blocks
provide_blocks  = true      # provides blocks
require_blocks  = true      # requires blocks
provide_witness = true      # provides witnesses (bip144)
require_witness = true      # requires witnesses (bip144)
provide_filters = false     # serves client filters (bip157)
provide_privacy = true      # opportunistic encryption (bip324)
delay_inbound = true

[pool]
minimum_fee_rate = 0.000001
cutoff_rate = 0
bytes_per_sigop = 20
maximum_outcomes = 1024

[mine]
coinbase_weight = 2000
maximum_chunk_depth = 25
```

- `node.limited_blocks` prunes blocks under the milestone ([Milestone sync](#2-milestone-sync)), and the
  node then serves only blocks above it.
- `node.provide_filters` requires a store created with it ([Client filters (BIP157/158)](#12-client-filters-bip157158)).
- `node.require_witness` is fixed at store creation ([Settings fixed at store creation](store#3-settings-fixed-at-store-creation)).
- `node.delay_inbound` refuses inbound peers, and client services other
  than `[admin]` and `[accounting]`, until the chain is current.
- `pool.minimum_fee_rate` is the lowest fee rate, in BTC per thousand
  virtual bytes, of an unconfirmed transaction the node accepts. It is
  reported to clients as the relay fee and as the incremental relay fee,
  and no fee estimate is below it.
- `pool.bytes_per_sigop` is the virtual size charged for each signature
  operation. A transaction's size for its fee rate is the greater of its
  virtual size and its signature operations times this value.
- `pool.maximum_outcomes` limits the outcomes evaluated for a set of
  conflicting transactions, where each outcome is one choice of which
  conflicting transactions to keep. A transaction whose conflicts with
  pooled transactions have more outcomes is not accepted. A block template
  or fee estimate uses the best outcome among at most this many.
- `pool.cutoff_rate` is the fee rate, in BTC per thousand virtual bytes,
  charged for block space when a block template chooses among conflicting
  transactions. At 0 the choice is by total fee. It may not exceed
  `pool.minimum_fee_rate`, or `bs` stops with "cutoff rate exceeds the
  minimum fee rate".
- `mine.coinbase_weight` and `mine.coinbase_sigops` are the weight and
  signature operations reserved in a block template for the miner's
  coinbase transaction. With a stratum service enabled, those not
  configured are derived from its coinbase.
- `mine.maximum_chunk_depth` limits the generations of ancestors that
  enter a block template together with a transaction (its ancestors not
  already in the template). A transaction with more generations of such
  ancestors is not taken until enough of them are in the template.

Fee estimates are available while `peer.enable_relay` is `true`, once the
transaction pool has started. A target is at most 1,008 blocks.

Which peer messages the node sends and accepts:

```ini
[peer]
enable_relay = true         # in/out transaction announcements
enable_alert = false        # send/log alert messages (no send option)
enable_reject = false       # send/log reject messages
enable_compact = true       # in/out compact block announcements
enable_address = true       # in/out address messages (false disables address v1 and v2)
enable_address_v2 = true    # in/out address v2 messages (drops down to v1 if gossip is IP only)
enable_witness_tx = true    # in/out wtxid for tx announcements
enable_memory_pool = true   # respond to mempool message with full pool
enable_not_found = true     # send not_found messages (vs. dropping peer for requesting what we don't have)
```

## 18. Integrated load balancing

`outbound.bind` balances outbound peer connections across network
adapters. Each binding is the address of an adapter, and each outbound
connection slot is assigned one binding in turn. With this integrated load
balancing, combining several adapters or internet connections needs no
dedicated load balancer: no multi-WAN router, link aggregation or
balancing appliance.

### Without bindings

`outbound.bind` is empty by default, and the operating system chooses the
adapter of each connection from its routing table. With several adapters
that is the adapter of the preferred default route, so every outbound
connection uses one adapter and the others carry none. On a machine with
two 2.5 Gbps adapters, one on a fiber provider and one on a cable provider,
all 98 peer connections used the fiber adapter, and download was limited
to that one adapter and provider.

### Balancing

One binding per adapter splits the connections evenly:

```ini
[outbound]
bind = 192.168.0.20
bind = 192.168.0.21
connections = 100
```

Each adapter carries 50 connections. A slot always reconnects on its own
adapter, so the split holds for as long as the node runs.

### Shaping

The split follows the list, so an address listed more than once gets a
proportionally larger share. Two bindings of the first adapter and one of
the second give the first twice the connections of the second:

```ini
[outbound]
bind = 192.168.0.20
bind = 192.168.0.20
bind = 192.168.0.21
connections = 99
```

The first adapter carries 66 connections and the second 33, for example
to match a 2 Gbps connection and a 1 Gbps connection. Connections are
spread by count, not by bandwidth, so the weights are set by the list.

### Restricting adapters

The bindings are also a whitelist. Outbound connections use only the
listed adapters, so an adapter left out of the list carries no peer
connections. On a machine with a wired adapter and WiFi, binding only the
wired address keeps peers off WiFi, even when WiFi holds the preferred
default route:

```ini
[outbound]
bind = 192.168.0.20
```

On Linux this also needs the routing rule for the wired address
(below), or connections bound to it still leave through the default
route. The whitelist applies to the outbound connections of `bs`, not to
other traffic on the machine, and not to inbound connections (below).

### Notes

- Give the address without a port. The operating system assigns the
  source port.
- An IPv4 binding connects only to IPv4 peers, and an IPv6 binding only
  to IPv6 peers. List one address per adapter to balance by adapter.
- Seed connections use `outbound.bind`. Manual peers use `manual.bind`,
  assigned in the order the peers are listed.
- Through a SOCKS5 proxy, the binding applies to the connection to the
  proxy.
- The slots of an adapter that is down stay idle and retry until it
  returns.

Outbound bindings do not affect inbound connections, which are accepted
on the `inbound.bind` addresses. Inbound defaults to `0.0.0.0:8333`, and
accepts connections on every IPv4 adapter. To accept peers only on the same adapters, bind
inbound to the same addresses:

```ini
[inbound]
bind = 192.168.0.20
bind = 192.168.0.21
```

Whether a bound connection actually leaves through its adapter depends on
the operating system:

- **Windows** routes a connection through the adapter that owns its
  bound address. The bindings are sufficient.
- **macOS** scopes the route lookup to the adapter that owns the bound
  address. The bindings are sufficient.
- **Linux** routes by destination and ignores the bound address, so every
  connection leaves through the adapter of the preferred default route.
  Each adapter needs its own routing table and a rule that selects it by
  source address.

For two Linux adapters on one subnet, `eth0` at 192.168.0.20 and `eth1`
at 192.168.0.21, with gateway 192.168.0.1:

```
$ sudo ip route add default via 192.168.0.1 dev eth0 table 100
$ sudo ip route add default via 192.168.0.1 dev eth1 table 200
$ sudo ip rule add from 192.168.0.20 lookup 100
$ sudo ip rule add from 192.168.0.21 lookup 200
$ sudo sysctl -w net.ipv4.conf.all.arp_filter=1 net.ipv4.conf.all.arp_ignore=1 net.ipv4.conf.all.arp_announce=2
```

All five lines are required. The tables and rules send each connection
out through its bound adapter. The last line makes each adapter answer
only for its own address, so that replies also arrive on that adapter.
Adapters on separate networks need only the tables and rules, each with
its own gateway. Confirm the route of a bound address with:

```
$ ip route get 1.1.1.1 from 192.168.0.21
```

These commands do not persist across a reboot. Add the same tables and
rules to the distribution's network configuration (netplan,
systemd-networkd or NetworkManager).

Adapters on one subnet share its gateway, so their combined bandwidth is
also limited by the gateway's uplink.

### Two internet connections

Adapters on separate networks, each with its own gateway and internet
provider, add their providers' bandwidth. For `enp11s0` at 192.168.0.219
(gateway 192.168.0.1) and `enp12s0` at 192.168.1.67 (gateway
192.168.1.1):

```ini
[outbound]
bind = 192.168.0.219
bind = 192.168.1.67
```

```
$ sudo ip route add default via 192.168.0.1 dev enp11s0 table 100
$ sudo ip rule add from 192.168.0.0/24 table 100 priority 100
$ sudo ip route add default via 192.168.1.1 dev enp12s0 table 101
$ sudo ip rule add from 192.168.1.0/24 table 101 priority 101
```

Without the rules, connections from the second address leave through the
first gateway, whose NAT drops them. Rules that match the subnet, rather
than the address, remain valid when a DHCP lease changes the address.
With NetworkManager the same tables and rules persist, set once per
connection:

```
$ sudo nmcli connection modify "<connection 1>" ipv4.routes "0.0.0.0/0 192.168.0.1 table=100" ipv4.routing-rules "priority 100 from 192.168.0.0/24 table 100"
$ sudo nmcli connection modify "<connection 2>" ipv4.routes "0.0.0.0/0 192.168.1.1 table=101" ipv4.routing-rules "priority 101 from 192.168.1.0/24 table 101"
$ sudo nmcli device reapply enp11s0
$ sudo nmcli device reapply enp12s0
```

Each bound address should then reach the internet through its own
provider, and report that provider's public address:

```
$ curl --interface 192.168.0.219 https://api.ipify.org
$ curl --interface 192.168.1.67 https://api.ipify.org
```

Reverse-path filtering must be loose (`net.ipv4.conf.*.rp_filter = 2`,
the Ubuntu default), since strict filtering (`1`) can drop replies on a
host with several adapters. Windows and macOS need no routing changes.

On the fiber and cable machine above (Ubuntu 26.04), with both bindings
the peers split 40 and 35, and one minute of download measured 191 MB/s
on fiber and 250 MB/s on cable, about 3.5 Gbps in all, more than one
2.5 Gbps adapter carries.

![Download rate of one 50,000-block download batch, before and after load balancing](../performance/load-balance-overlay.png)

The chart overlays one 50,000-block download batch from each of two full
validation runs, which download in bursts, aligned at the start of the
batch. Without bindings (fiber only, blocks 550,000
to 600,000) the batch took 4.6 minutes at a mean of 206 MB/s, below the
312.5 MB/s of one 2.5 Gbps link. With both bindings (fiber and cable,
blocks 750,000 to 800,000) it took 3.6 minutes at a mean of 368 MB/s,
about 1.8 times the rate: about 40% more data in about 20% less time. The
block ranges differ, and the later blocks are larger.

- A change to the bindings or routing applies only to new connections.
  Restart `bs` to rebalance.
- A multipath default route (kernel ECMP) is not a substitute. It hashes
  each new connection to a route, so the split depends on the hash
  rather than on the bindings.
- A host with several adapters can end up with a global IPv6 address on
  one adapter and its IPv6 default route on another, which leaves IPv6
  unusable. Seed names resolve to IPv6 first, so seeding then times out
  ("seeding unsuccessful"). Correct the adapter configuration, or prefer
  IPv4 in name resolution with `precedence ::ffff:0:0/96 100` in
  `/etc/gai.conf`.

### Inbound

Inbound connections are not balanced by `bs`, since the remote peer
chooses which address to connect to. `bs` can make each connection
reachable and advertise it:

```ini
[inbound]
self = 203.0.113.10
self = 198.51.100.20
```

- Each provider's router forwards port 8333 to its adapter's address.
- Each `inbound.self` is a provider's public address. Every one is sent
  in address messages, and the first in the version message. Peers relay
  them, and each peer chooses one to connect to.
- The split follows the peers' choices and cannot be shaped. Listing an
  address twice does not change it.
- On Linux the same routing tables and rules are required, since replies
  leave from the address the connection arrived on.

## 19. Solo mining

Stratum v1 on its default port, 8880, mining to one address, for a
miner on the local network ([Stratum v1](../interfaces/stratum-v1)):

```ini
[stratum_v1]
bind = 0.0.0.0
connections = 10
payout_address = bc1q...
minimum_difficulty = 230000
```

Point the miner at `stratum+tcp://<host>:8880`, with any worker name and
password. Each job is a template of the next block from the transaction
pool, and a share that meets the network target is submitted as a block
paying `payout_address`. Without `payout_address`, each miner's worker
name, `<address>.<worker>`, is its payout.

- `minimum_difficulty` is the starting difficulty and its floor. Set it
  near the miner's rate (hash rate times `share_interval_seconds`, 10,
  divided by 2<sup>32</sup>), here for about 100 TH/s; leave it at 1 for a
  small miner ([Start difficulty](../interfaces/stratum-v1#start-difficulty)).
- Connections have no time limits by default; a nonzero
  `inactivity_minutes` must exceed the time between a miner's shares.
- Miners connect over raw TCP, and a configured `credential` is checked
  in-band, against the worker name up to any dot and the password of
  `mining.authorize`. Access may also be limited by `bind` address or
  firewall ([Authentication](services#3-authentication)).
- Like the other services, the binding accepts connections only once the
  chain is current ([Until current](services#until-current)).
- The admin site's Mining page shows each miner's hash rate and shares,
  and the blocks found ([Admin site](#5-admin-site)).

## 20. Faucet

The Native interface pays coins to any address on request, from the
address of one key, for a test network such as signet or testnet4:

```ini
[wallet]
faucet_private_key = <wif>

[native]
bind = 0.0.0.0
```

- The key is a compressed WIF of the configured network. The faucet pays
  from its P2WPKH address, and returns change to it, so fund that
  address. It is a hot wallet: fund it only with what can be lost.
- A claim pays `faucet_amount`, 100,000 satoshis, at `faucet_fee_rate`,
  1 satoshi per virtual byte. A client address or a payee address may
  claim once in `faucet_cooldown_minutes`, 10, and the faucet pays at
  most `faucet_daily_limit`, 10,000,000 satoshis, fees excluded, in a
  day ([Settings Reference](reference#6-prefix-and-wallet)).
- The cooldown and daily limit are held in memory and reset when `bs`
  restarts. Behind a reverse proxy every client has the proxy's address,
  so all share one cooldown.
- The faucet requires the address index
  ([Disable the address index](#13-disable-the-address-index)) and
  transaction relay (`peer.enable_relay`), both on by default, and pays
  only once the transaction pool opens.
- `[native]` binds `127.0.0.1` by default, so a public faucet binds it on
  every adapter, as above.

The faucet page is `/v1/faucet` on the native site. Its state and claim
are the [`faucet`](../interfaces/native#faucet) and
[`faucet_claim`](../interfaces/native#faucet_claim) methods.
