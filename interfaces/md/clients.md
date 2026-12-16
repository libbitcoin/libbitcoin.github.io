# Client Compatibility

The interfaces of `bs` are drop-ins for the interfaces of other servers,
so that existing clients can use `bs` unchanged. This matrix shows,
for each client that has been run against `bs`, the interfaces it uses
and how it fares on each.

| Cell | Result |
| :-: | ------ |
| <span class="works">✔</span> | Works: the client did its job end to end. |
| <span class="configurable">✔</span> | Configurable: it works with a `bs` setting other than the default. |
| <span class="partial">◑</span> | Partial: some of its features fail. |
| <span class="blocked">☹</span> | Blocked: protocol non-compliance. |
| <span class="retest">↻</span> | Retest: the failure is fixed in `bs`, and the client has not been run again. |
| <span class="no">⊘</span> | No: the client requires methods on that interface that `bs` does not serve, such as bitcoind's wallet methods (see [Node wallet clients](#node-wallet-clients)). |

A blank cell is an interface the client does not use. Hover over a mark other than ✔ for the reason.

## 1. Tested

Results are for the `bs` master branch on the date given, on mainnet.
Each client links to its notes (§3).
All known incompatibilities are a result of client protocol
non-compliance, with one exception: [Phoenix](#phoenix) is limited to
TLS 1.2, which `bs` does not support for security reasons.

| Client | Kind | Version | Date | [Native](native) | [Electrum](electrum) | [Sparrow](sparrow) | [Bitcoind<br>JSON-RPC](bitcoind-rpc) | [Bitcoind<br>REST](bitcoind-rest) | [ZMQ](zeromq) | [BTCD](btcd) | [Esplora](esplora) | [P2P](p2p) |
| ------ | ---- | ------- | ---- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| [Alby Hub](#alby-hub) | Lightning node | 1.24.8 | <span class="nw">2026-11-30</span> | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | | | | <span class="works" title="Works">✔</span> | |
| [Ashigaru](#ashigaru) | Wallet | 1.2.0 | <span class="nw">2026-11-29</span> | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | | | |
| [BDK](#bdk) | Wallet library | 4.0.0 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | <span class="blocked" title="Blocked: the Rust jsonrpc transport of bitcoincore-rpc does not read chunked responses (fix in bdk-cli#393)">☹</span> | | | | <span class="works" title="Works">✔</span> | <span class="works" title="Works">✔</span> |
| [BitBoxApp](#bitboxapp) | Hardware wallet app | 4.53.1 | <span class="nw">2026-12-05</span> | | <span class="blocked" title="Blocked: the client sends JSON-RPC 1.0 requests but drops responses not marked 2.0 (block-client-go#11)">☹</span> | | | | | | | |
| [Bitcoin Core](#bitcoin-core) | Peer | 31.0 | <span class="nw">2026-10-17</span> | | | | | | | | | <span class="works" title="Works">✔</span> |
| [Bitkit](#bitkit) | Lightning wallet | 3.1.1 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [Blixt](#blixt) | Lightning wallet | 0.9.0 | <span class="nw">2026-12-01</span> | | | | | | | | | <span class="blocked" title="Blocked: neutrino announces transactions with MSG_WITNESS_TX in inv, which BIP144 reserves for getdata, so bs does not request them (lightninglabs/neutrino#384); syncing and receiving work">☹</span> |
| [Blockstream app](#blockstream-app) | Wallet | 5.8.0 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [BlueWallet](#bluewallet) | Wallet | 8.0.4 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [BTCPay Server](#btcpay-server) | Payment processor | 2.4.7 | <span class="nw">2026-12-04</span> | | | | <span class="works" title="Works">✔</span> | | | | | <span class="works" title="Works">✔</span> |
| [btcwallet](#btcwallet) | Wallet daemon | 0.18.1 | <span class="nw">2026-12-05</span> | | | | | | | <span class="works" title="Works">✔</span> | | <span class="partial" title="Partial: SPV mode syncs, receives and restores; sending fails with insufficient funds, also against btcd">◑</span> |
| [Cake Wallet](#cake-wallet) | Wallet | dev | <span class="nw">2026-12-15</span> | | <span class="blocked" title="Blocked: the client parses each TCP chunk as a whole message and drops split or joined responses (fix in cake_wallet#4028)">☹</span> | | | | | | | |
| [Core Lightning](#core-lightning) | Lightning node | 26.06.10 | <span class="nw">2026-11-22</span> | | | | <span class="works" title="Works">✔</span> | | | | | |
| [electrs](#electrs) | Electrum server | 0.12.1 | <span class="nw">2026-12-01</span> | | | | <span class="blocked" title="Blocked: the Rust jsonrpc transport does not read chunked responses (electrs#1376)">☹</span> | <span class="configurable" title="Configurable: the REST client sends no credentials; leave bitcoind.credential unset">✔</span> | | | | |
| [Electrum](#electrum) | Wallet | 4.8.4 | <span class="nw">2026-12-06</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [Fedimint](#fedimint) | Federation | 0.13.1 | <span class="nw">2026-12-01</span> | | | | <span class="blocked" title="Blocked: the Rust jsonrpc transport does not read chunked responses">☹</span> | | | | <span class="works" title="Works">✔</span> | |
| [Floresta](#floresta) | Utreexo node | 0.10.0 | <span class="nw">2026-12-01</span> | | | | | | | | | <span class="no" title="No: requires Utreexo proofs from its peers; headers, blocks and v2 transport work">⊘</span> |
| [Fulcrum](#fulcrum) | Electrum server | 2.1.3 | <span class="nw">2026-10-16</span> | | | | <span class="blocked" title="Blocked: Fulcrum requires a Content-Length header, and bs sends chunked responses">☹</span> | | <span class="works" title="Works">✔</span> | | | |
| [kassiber](#kassiber) | Accounting | 1.0.0-alpha.3 | <span class="nw">2026-12-08</span> | | <span class="works" title="Works">✔</span> | | <span class="no" title="No: keeps the wallet in the node and requires bitcoind wallet methods">⊘</span> | | | | <span class="works" title="Works">✔</span> | |
| [LDK Node](#ldk-node) | Lightning library | 0.7.1 | <span class="nw">2026-12-01</span> | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | <span class="configurable" title="Configurable: the REST client sends no credentials; leave bitcoind.credential unset">✔</span> | | | <span class="works" title="Works">✔</span> | |
| [Liana](#liana) | Wallet | 16.0 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | <span class="no" title="No: keeps the wallet in the node and requires bitcoind wallet methods">⊘</span> | | | | | |
| [lnd](#lnd) | Lightning node | 0.21.8 | <span class="nw">2026-11-29</span> | | | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | <span class="works" title="Works">✔</span> | | <span class="blocked" title="Blocked: neutrino announces transactions with MSG_WITNESS_TX in inv, which BIP144 reserves for getdata, so bs does not request them (lightninglabs/neutrino#384); syncing and receiving work">☹</span> |
| [mempool](#mempool) | Explorer | 3.3.2 | <span class="nw">2026-11-21</span> | | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | | | | | |
| [Nunchuk](#nunchuk) | Wallet | 2.9.6 | <span class="nw">2026-12-06</span> | | <span class="works" title="Works">✔</span> | | <span class="no" title="No: Core RPC mode keeps the wallet in the node and requires bitcoind wallet methods">⊘</span> | | | | | |
| [ord](#ord) | Index | 0.29.1 | <span class="nw">2026-11-29</span> | | | | <span class="blocked" title="Blocked: the Rust jsonrpc transport does not read chunked responses">☹</span> | | | | | |
| [Phoenix](#phoenix) | Lightning wallet | master | <span class="nw">2026-11-29</span> | | <span class="partial" title="Partial: the methods work, but Phoenix for Android requires TLS and its TLS client is limited to TLS 1.2; bs speaks only TLS 1.3">◑</span> | | | | | | | |
| [SatSage](#satsage) | Wallet analysis | 1.0.3 | <span class="nw">2026-12-08</span> | <span class="works" title="Works">✔</span> | <span class="works" title="Works">✔</span> | | <span class="works" title="Works">✔</span> | | | | | <span class="works" title="Works">✔</span> |
| [Sparrow Wallet](#sparrow-wallet) | Wallet | 2.5.8 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | <span class="works" title="Works">✔</span> | | | | | | |
| [Specter Desktop](#specter-desktop) | Wallet | 2.3.0 | <span class="nw">2026-11-16</span> | | <span class="works" title="Works">✔</span> | | <span class="no" title="No: Core mode keeps the wallet in the node and requires bitcoind wallet methods">⊘</span> | | | | | |
| [Stack Wallet](#stack-wallet) | Wallet | 2.7.5 | <span class="nw">2026-12-01</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [Trezor Suite](#trezor-suite) | Hardware wallet app | 26.11.2 | <span class="nw">2026-12-05</span> | | <span class="works" title="Works">✔</span> | | | | | | | |
| [Wasabi Wallet](#wasabi-wallet) | Wallet | 2.8.5 | <span class="nw">2026-11-29</span> | | | | <span class="works" title="Works">✔</span> | | | | | |
| [Zeus](#zeus) | Lightning wallet | 13.2.5 | <span class="nw">2026-12-05</span> | | | | | | | | <span class="works" title="Works">✔</span> | <span class="works" title="Works">✔</span> |

## 2. Notes

Five faults recur across clients and have to be fixed in the clients.
Each has a tracker issue that links the reports made to each client:

| Fault | Clients | Tracker |
| ----- | ------- | ------- |
| TLS limited to 1.2, a security risk | [Phoenix](#phoenix) | [libbitcoin-server#1255](https://github.com/libbitcoin/libbitcoin-server/issues/1255) |
| Chunked HTTP responses not read | [BDK](#bdk), [Fulcrum](#fulcrum), [ord](#ord), [Fedimint](#fedimint), [electrs](#electrs) | [libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253) |
| [Conflicting pool transactions](../developers/wallets.html#1-unconfirmed-conflicts) misrepresented | [Sparrow Wallet](#sparrow-wallet), [Electrum](#electrum), [Blockstream app](#blockstream-app), [BlueWallet](#bluewallet), [BDK](#bdk), [Zeus](#zeus), [BitBoxApp](#bitboxapp), [Bitkit](#bitkit), [Nunchuk](#nunchuk), [Trezor Suite](#trezor-suite), [Liana](#liana), [btcwallet](#btcwallet) | [libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254) |
| Electrum connection not opened with `server.version` | [Blockstream app](#blockstream-app), [Bitkit](#bitkit), [Alby Hub](#alby-hub), [Liana](#liana), [Cake Wallet](#cake-wallet) | [libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256) |
| Transactions announced with `MSG_WITNESS_TX` in `inv`, which BIP144 reserves for `getdata` (neutrino) | [Blixt](#blixt), [lnd](#lnd) | [libbitcoin-node#1301](https://github.com/libbitcoin/libbitcoin-node/issues/1301) |

### Alby Hub

**Status:** works over bitcoind JSON-RPC, Esplora, and Electrum.

Alby Hub 1.24.8 for Linux, with its built-in LDK Node, ran on regtest
with `bs` as its only chain source. Bitcoin Core mined, and an lnd node
was the channel peer. On each source, Alby Hub received a payment
on-chain, opened a channel to lnd, paid and was paid over it, saw lnd
close it cooperatively, accepted a channel from lnd, force-closed it,
swept its output after lnd's delay of 144 blocks, and sent all its funds
back on-chain.

Over bitcoind JSON-RPC every step worked, as it did with Bitcoin Core as
the source. Over Electrum, LDK Node does not negotiate the protocol
version, as in [Bitkit](#bitkit)
([libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256)),
and with a protocol minimum of 1.0, the earlier default, Alby Hub did
not start. With `electrum.protocol_minimum = 1.4`, the default since
[libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285), every step worked.

Over Esplora every step worked. LDK Node checks each confirmed channel
transaction with `GET /block/:hash/status` and requires the block height
in the reply, which `bs` sends.

Alby Hub can also run on an [lnd](#lnd) or [Core Lightning](#core-lightning)
node instead of its built-in one. See also [LDK Node](#ldk-node).

### Ashigaru

**Status:** works through its Dojo backend, tested on testnet5.

Ashigaru Mobile 1.2.0 connects only to a Dojo server (1.29.3), which
reads the chain over bitcoind JSON-RPC and ZMQ and address histories
over Electrum. Dojo ran with its own Bitcoin Core and indexer turned
off and all three interfaces pointed at `bs`. Dojo synced 8,548 blocks
in 14 minutes. The wallet paired with Dojo over Tor and registered its
accounts. It received coins, saw new pool transactions through ZMQ
within seconds, and sent all of its outputs to an external address
through Dojo, which broadcast the transaction through `bs`. Addresses
imported from earlier tests showed the known coins and balances.

Dojo opens about 20 bitcoind JSON-RPC connections, so
`bitcoind.connections` must allow them. When every connection is in
use, `bs` closes a new connection without a response, and Dojo reports
the node as unreachable.

Two Dojo settings stop it on testnet5, with any node. Dojo ignores pool
transactions below height 49,000, its threshold for testnet. Its fee
estimator also requests block templates without the BIP54 rules, which
testnet5 requires, and Ashigaru then fails to load the wallet's unspent
outputs. Both were adjusted in the Dojo container for the test. `bs`
names the BIP54 rules `bip54_timewarp`, `bip54_timespan`,
`bip54_sigops`, `bip54_txsize` and `bip54_coinbase`, where Bitcoin Core
uses `consensuscleanup`.

Ashigaru Terminal is based on Sparrow and connects to an Electrum
server directly, without Dojo. It was not run.

### BDK

**Status:** works over Electrum, Esplora and P2P. Bitcoind JSON-RPC is
blocked by chunked responses.

With `bdk-cli`, full scans of BIP84 and BIP86 test wallets.
**Electrum** and **Esplora:** 285 and 32 transactions, identical in
content, heights, balance and next unused address to the public
Blockstream servers. **P2P:** a light client on `bdk_kyoto` 0.17, with
`bs` as its only peer, found the same transactions from client filters
(with a wallet lookahead of 250, as the default of 25 drops some), and
`bs` filters are byte-identical to BIP158 filters rebuilt from the
blocks. Kyoto requests header announcements (`sendheaders`) before its
header sync is complete, and drops a peer whose announcement of a new
block does not connect to its partial chain, so a sync from a single
peer can stop when a block arrives.

**Bitcoind JSON-RPC:** `bs` sends its responses with chunked transfer
encoding, and the default transport of the Rust `jsonrpc` crate, used
by `bitcoincore-rpc`, does not read chunked responses
([bitcoindevkit/bdk-cli#392](https://github.com/bitcoindevkit/bdk-cli/issues/392),
[libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253)).
A client change that uses the crate's `minreq` transport is approved
by a reviewer and awaits a maintainer:
[bitcoindevkit/bdk-cli#393](https://github.com/bitcoindevkit/bdk-cli/pull/393).
With it, full scans over JSON-RPC work against `bs`. The latest release,
4.0.0, does not include it.

A real-coin test on mainnet (2026-11-30) used a `bdk-cli` wallet with
only `bs` as its Esplora server. It received a payment from Zeus, paid
part of it to Zeus at 1 sat/vB with replace-by-fee signaled, raised the
fee to 6 sat/vB with `bump_fee`, and sent the rest back with send all,
all broadcast through `bs` (`POST /tx` without a `Content-Type`) and
confirmed. While the payment and its replacement were both unconfirmed,
BDK kept the original, which the network had dropped: its transaction
list held the original, its balance counted the original's change
(20,603 sat, where the replacement left 19,901), and its unspent list
offered that change. BDK keeps one side of a conflict, the one seen
last; its Esplora sync gives every unconfirmed transaction the same
time, so the side kept is decided by transaction id. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[bitcoindevkit/bdk#2481](https://github.com/bitcoindevkit/bdk/issues/2481)).
Once the replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, the
same case on regtest was correct. A wallet paid with replace-by-fee
signaled and raised the fee at a rate where the original wins BDK's
order. The wallet that had synced the original and a wallet scanned
afresh both showed only the replacement, its change in the balance and
the unspent list. Against `bs` with `esplora.conflicts = true`, both
kept the original, as on mainnet.

### BitBoxApp

**Status:** blocked over Electrum by a client fault. With a two-line
client change, the app's own end-to-end tests pass.

Tested on regtest with the BitBox02 simulator, as the app uses the
simulator only off mainnet. The app's Electrum client sends its requests
as JSON-RPC 1.0 (without the `jsonrpc` member) and drops every response
that is not marked 2.0. `bs` answers a 1.0 request in 1.0, as the
Electrum protocol allows, so the app never receives the `server.version`
response and reports the server as down
([BitBoxSwiss/block-client-go#11](https://github.com/BitBoxSwiss/block-client-go/issues/11)).
electrs and ElectrumX mark every response 2.0.

With the client sending its requests as 2.0, the app's Playwright tests
on regtest, with `bs` in place of its two electrs servers, passed 12 of
12: wallets on the simulated BitBox02, receiving, sending all to a
second account (signed by the simulator, broadcast through `bs`, relayed
to the miner and confirmed), watch-only accounts, AOPP and account
details.

A further test on regtest had Bitcoin Core pay the app 1 BTC with
replace-by-fee and then raise the fee (`bumpfee`). While the payment and
its replacement were both unconfirmed, the app listed both as received
and showed 2 BTC incoming, where 1 BTC is correct; `get_balance` from
`bs` reported 1 BTC. The app counts every output it holds that is not
spent, without detecting conflicts. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[BitBoxSwiss/bitbox-wallet-app#4651](https://github.com/BitBoxSwiss/bitbox-wallet-app/issues/4651)).
Once the replacement confirmed, the wallet was correct. The app has no
fee-bump action, so only the receiving side was tested.

With `bs` presenting one outcome of each conflict, the default, the
same test listed only the replacement while both were unconfirmed, and
showed 1 BTC incoming.

### Bitcoin Core

**Status:** works, with identical block decisions and reorganizations.

A differential test fed the same blocks, valid and invalid, to `bs` and
to Bitcoin Core over P2P: 15 of 15 decisions identical. Reorganization
tests against Bitcoin Core on regtest (depths 1 to 1000, ties, double
spends, restarts mid-reorganization): 35 of 35 passed.

### Bitkit

**Status:** works over Electrum.

Bitkit's wallet is an embedded LDK Node (Synonym's build 0.7.0-rc.83),
which reads the chain only from an Electrum server set in the app.
Bitkit 3.1.1 for Android ran in an emulator with `bs` as that server,
over TCP: Bitkit checks a TLS certificate against the host name. Before
it switches servers, Bitkit itself opens with `server.version` and
checks the genesis hash from `server.features`, which passes. LDK Node
then connects with `rust-electrum-client` 0.24.1, which never
negotiates the protocol version with `server.version`, and then relies
on 1.4 behaviour. A connection that does not negotiate gets the
configured minimum, 1.4 by default since [libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285).
At 1.0, the earlier default and the version that had no negotiation,
`bs` returns headers from `blockchain.headers.subscribe` in the 1.0
format. LDK Node drops each connection after that reply, and the app
reports the server as disconnected. LDK Node's current code uses version 0.25 of that library,
which negotiates the version on connect (see
[Blockstream app](#blockstream-app), [libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256)).
Reported to Bitkit in
[synonymdev/bitkit-android#2206](https://github.com/synonymdev/bitkit-android/issues/2206).

With `server.version` sent first on each connection, the wallet synced,
read fee estimates, and received a payment on mainnet, and Bitkit's own
send max broadcast a transaction through `bs` with
`blockchain.transaction.broadcast`.

A BDK wallet paid Bitkit on mainnet and then raised the fee of that
payment (see [BDK](#bdk)). While both were unconfirmed, Bitkit showed
one incoming payment of the right amount, under the transaction id of
the original, which the network had dropped, and offered to boost it.
LDK Node keeps its on-chain wallet in BDK, which chose that side
([bitcoindevkit/bdk#2481](https://github.com/bitcoindevkit/bdk/issues/2481)).
Switched to Bitkit's default server, which reports only the
replacement, Bitkit marked the original as replaced and showed the
replacement. Switched back to `bs`, it marked both as removed from the
mempool and kept the payment in its balance. Once the replacement
confirmed, the wallet was correct. Reported to Bitkit in
[synonymdev/bitkit-android#2216](https://github.com/synonymdev/bitkit-android/issues/2216).

With `bs` presenting one outcome of each conflict, the default, a
repeat on mainnet, with the original chosen to win BDK's tie, showed
the payment under the transaction id of the replacement, with nothing
marked as replaced or removed, and its coins could be sent once it
confirmed.

### Blixt

**Status:** syncs and receives over P2P. It cannot broadcast through
`bs`, because neutrino, the light client inside it, violates BIP144.

Blixt 0.9.0 runs an embedded lnd (0.20.0 with Blixt's patches) on the
neutrino backend, the only chain backend of its release builds. Tested
for Android in an emulator on mainnet, with `bs` as the only Bitcoin node
set in the app. The release is built for arm64 only and was repacked to
extract its native libraries, which the emulator's ARM translation
needs; its code is unchanged. Blixt starts lnd with its default peers
before the node setting applies, so the chain data was deleted and
synced again: headers and filter headers from the genesis block to the
top came from `bs` alone in about 5 minutes. A payment to the wallet
appeared on its on-chain screen once confirmed; neutrino does not see
unconfirmed transactions. lnd 0.20.0 with the configuration Blixt writes
also synced from `bs` alone, in about 4 minutes.

Sending fails. neutrino announces a transaction with an `inv` of type
`MSG_WITNESS_TX`. BIP144 reserves that type for `getdata` and requires
`MSG_TX` in `inv`, so `bs` does not request the transaction, and it never
leaves the wallet. Bitcoin Core and btcd tolerate the violation, which is
why it went unnoticed. The bug is in neutrino and therefore in every
wallet built on it: all neutrino releases up to 0.18.0 announce this way,
lnd 0.20 and 0.21 pin neutrino 0.16.1 and 0.17.1, and Blixt embeds lnd
0.20. neutrino has fixed it on its master branch
([lightninglabs/neutrino#384](https://github.com/lightninglabs/neutrino/issues/384)),
not yet in a release
([libbitcoin-node#1301](https://github.com/libbitcoin/libbitcoin-node/issues/1301)).
With a public btcd node added as a second peer in the app, the stuck
payment went out within seconds and confirmed.

Blixt's default fee estimate URL (`nodes.lightning.computer`) served a
certificate for another host, as in [Zeus](#zeus).

### Blockstream app

**Status:** works over Electrum.

The app's single-sig wallets read the chain over Electrum through its
wallet library, GDK. Its multisig wallets also require Blockstream's own
server, so they were not tested. GDK 0.78.2, the library of app 3.7.0
(desktop) and 5.8.0 (Android), was run without the app, with the BIP39
test mnemonic, and app 5.8.0 for Android was run with real coins. GDK
never negotiates the protocol version with `server.version`, and then
relies on 1.4 behaviour. A connection that does not negotiate gets the
configured minimum, 1.4 by default since [libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285).
At 1.0, the earlier default and the version that had no negotiation,
`server.ping` and the script hash methods are unknown, so GDK reports
the server as down. GDK uses
`rust-electrum-client` 0.24.2, and version 0.25.0 of that library
negotiates the version on connect
([libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256)).
Reported to Blockstream in
[Blockstream/gdk#235](https://github.com/Blockstream/gdk/issues/235).

With `server.version` sent first on each connection, GDK synced the
wallet's six accounts from `bs` in 8 seconds: 498 transactions, each
identical in height, fee, type and amount to Blockstream's own Electrum
server.

With `server.version` sent the same way, app 5.8.0 for Android created a
wallet, received a mainnet payment, sent part of it at 0.128 sat/vB with
replace-by-fee signaled, raised the fee of that send to 6 sat/vB ("Speed
up Transaction"), and returned the rest with send max, all broadcast
through `bs` and confirmed. While the original send and its replacement
were both unconfirmed, the app listed both as outgoing and counted the
change of both in its balance (35,874 sat, where the correct balance was
17,523). `bs` then reported both sides of a conflict (see
[Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[Blockstream/gdk#236](https://github.com/Blockstream/gdk/issues/236)).
Once the replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, a
repeat on mainnet listed only the replacement as outgoing, also after a
second replacement, and the balance counted only its change.

### BlueWallet

**Status:** works.

BlueWallet's own integration tests, which check balances, histories and
outputs of known mainnet wallets and addresses against fixed values,
were run with `bs` as the app's Electrum server. Against `bs` and against
BlueWallet's own servers, the same 103 tests passed and none failed:
legacy, P2SH-SegWit, native SegWit and watch-only wallets, batched and
single requests, fee estimates and transactions. The other 26 tests need
the project's private test wallets or Lightning services, and were
skipped on both. BlueWallet opens with `server.version`.

A real-coin test on mainnet used BlueWallet's own wallet, transaction and
broadcast code, connected only to `bs`. A new native SegWit wallet
received a payment, then sent all of it (send max, 2 sat/vB) back to the
sender. The transaction was broadcast through `bs` and confirmed in the
next block.

App 8.0.2 for Android, with `bs` as its only Electrum server, received a
mainnet payment, sent part of it at 1 sat/vB, raised the fee of that
send to 6 sat/vB ("Speed Up"), and returned the rest with "Use Full
Balance", all broadcast through `bs` and confirmed. While the original
send and its replacement were both unconfirmed, the app listed both as
pending, Coin Control offered the change of both, and with both selected
it built a transaction spending both, which cannot confirm. The wallet
balance showed 0, the sum of the worst case `bs` then reported for each
address, where at least 16,337 sat would remain. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[BlueWallet/BlueWallet#9149](https://github.com/BlueWallet/BlueWallet/issues/9149)).
Once the replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, a
repeat on mainnet listed only the replacement as pending, the balance
was its change (1,416 sat), coin control listed only that coin, and it
could be sent once the replacement confirmed.

### BTCPay Server

**Status:** works. Invoices are paid and settle.

BTCPay Server 2.4.7 with NBXplorer 2.6.23, whose indexer reads the chain
and pool over P2P and checks them over bitcoind JSON-RPC. NBXplorer
synced, and the store, wallet, invoice addresses and the UTXO rescan of
an xpub (`scantxoutset`, identical outputs to Bitcoin Core) worked. Every
five minutes NBXplorer tests its pending transactions with
[`testmempoolaccept`](bitcoind-rpc#testmempoolaccept), and `bs` gives
Bitcoin Core's reject reasons for pooled, confirmed and conflicted
transactions, so pending payments stay pending. NBXplorer warns that it
is not whitelisted by the node, which is harmless.

Invoices were tested on regtest with BTCPay Server and NBXplorer on `bs`,
which followed Bitcoin Core 32.1 over P2P, and the same pair on Bitcoin
Core as the reference, both with the same wallet. Paid and overpaid
invoices went through the same states on both: an unconfirmed payment
marked the invoice processing, it stayed processing across NBXplorer's
five-minute pool check, and the next block settled it. An invoice paid
in two parts was marked partially paid on both, with BTCPay's network
fee for the second payment added to the amount due.

An invoice paid by a transaction that the payer then replaced
(`bumpfee`) settled on both with the replacement only. `bs` does not
replace pooled transactions, so it keeps the original in its pool next
to the replacement, and until the replacement is confirmed BTCPay counts
both payments and shows the invoice as overpaid. Once the replacement is
confirmed, `bs` rejects the original as Bitcoin Core does
([`testmempoolaccept`](bitcoind-rpc#testmempoolaccept) `missing-inputs`,
`sendrawtransaction` error -25), and BTCPay drops that payment.

### btcwallet

**Status:** works over the [btcd](btcd) interface. Its SPV mode syncs
and receives over P2P but cannot send.

Tested with btcwallet 0.18.1 on regtest, alongside btcd 0.27.0 as the
reference: two wallets from the same seed, one on `bs` and one on btcd,
and the same pair in SPV mode (`--usespv`). Payments to legacy,
P2SH-SegWit and bech32 addresses, a send broadcast through `bs`, a
restart with blocks and a payment mined while the wallet was stopped,
and a restore from the seed all gave the same transactions, coins and
balance on `bs` as on btcd, in both modes. Over the btcd interface the
wallet shows an incoming payment as soon as it is in the pool, as on
btcd.

While a payment and its replacement (Bitcoin Core `bumpfee`) were both
unconfirmed, the wallet counted both, twice the amount received. It does
the same on btcd: btcd sends the replacement and has no notification for
the replaced transaction, and the wallet, which records that both spend
the same input, removes one only once the other confirms. `bs` notifies
both sides of a conflict by design, whatever `btcd.conflicts` (see
[Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[btcsuite/btcwallet#1595](https://github.com/btcsuite/btcwallet/issues/1595)).
Once the replacement confirmed, the wallet was correct. A retest with the
default settings gave the same result, on `bs` as on btcd, and so did
btcwallet master (095f368).

In SPV mode the wallet sees no unconfirmed transactions, and sending
fails with "insufficient funds" while it shows a confirmed balance,
against `bs` and against btcd alike. Its light client is neutrino, which
announces transactions in a way `bs` does not request (see
[Blixt](#blixt)).

### Cake Wallet

**Status:** blocked by a fault in the client's Electrum message handling.
With that corrected, its wallet history is complete and correct on `bs`.

Cake Wallet's own Bitcoin wallet and Electrum code, at commit 4d7e517 of
its development branch (after release 6.6.1), restored a public test
wallet on mainnet with 89 used addresses and 492 transactions, over TLS.
The result was compared with the transactions themselves. The client
parses each chunk it reads from the socket as a complete message, while
the Electrum protocol ends a message with a newline and TCP may split or
join messages anywhere
([cake-tech/cake_wallet#4025](https://github.com/cake-tech/cake_wallet/issues/4025),
fix in [cake-tech/cake_wallet#4028](https://github.com/cake-tech/cake_wallet/pull/4028)).
`bs` writes the response to a batch one element at a time, so the client
discarded the pieces, requests timed out, and no transaction was stored,
although the wallet ended as synchronized. Against Cake Wallet's own
server (Fulcrum 2.1.4), 484 transactions were stored, 105 of them with
wrong outputs.

With messages split at the newline, 477 transactions were stored from
either server, all with correct outputs. The other 15 have an output
script that ends in a push of 1 to 7 bytes, such as a short `OP_RETURN`,
which the client's script parser rejects
([cake-tech/cake_wallet#4026](https://github.com/cake-tech/cake_wallet/issues/4026),
fix in [cake-tech/bitcoin_base#17](https://github.com/cake-tech/bitcoin_base/pull/17)).
With both corrected, all 492 transactions from `bs` had the correct
outputs and dates.

The same requests sent to `bs` and to Cake Wallet's server returned the
same histories, balances and coins for 571 addresses, and the same 492
transactions. The client opens with `server.ping` and not with
`server.version`
([libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256)),
which works with the default `electrum.protocol_minimum` of 1.4.

Scanning for silent payments needs a server with
`blockchain.tweaks.subscribe`, which `bs` does not have; the client then
connects to Cake Wallet's own server instead. The released apps and
sending were not tested.

### Core Lightning

**Status:** works, with the same results as on Bitcoin Core.

Core Lightning calls `bitcoin-cli` for `getnetworkinfo`,
`getblockchaininfo`, `getblockhash`, `getblock`, `estimatesmartfee`,
`getmempoolinfo`, `gettxout`, `sendrawtransaction` and `getpeerinfo`,
and requires amounts with exactly eight decimal places. Against an
instance of the same version on Bitcoin Core 32.1: startup, chain
height, fee rates, `newaddr`, `getrawblockbyheight`, `getutxout` (found
and spent), `getchaininfo`, and `sendrawtransaction` of pooled and
confirmed transactions all gave the same results. Core Lightning logs
an unusual fee rate where the `bs` estimate for 100 blocks exceeds that
for 12 blocks.

### electrs

**Status:** blocked on bitcoind JSON-RPC by chunked responses. Its block
index works over bitcoind REST with `bitcoind.credential` unset.

electrs 0.12.1, built from its release tag, ran on regtest against `bs`
alone. It builds its index from bitcoind REST (`blockhashbyheight`,
`headers`, `block`, `spenttxouts`, `blockpart`), which `bs` serves; the
REST client sends no credentials, so `bitcoind.credential` must be
unset. For everything else, such as the top of the chain, the pool, fee
estimates and broadcasts, it uses bitcoind JSON-RPC through the
`simple_http` transport of the Rust `jsonrpc` crate (0.21), which does
not read chunked responses (see [BDK](#bdk),
[libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253),
[romanz/electrs#1376](https://github.com/romanz/electrs/issues/1376)):
electrs stops at start with "The server replied with a chunked response
which is not supported". HTTP/1.1 requires every recipient to read
chunked responses (RFC 9112, section 6.1).

Through a proxy that sized the responses, electrs indexed the chain and
answered as expected: the top matched Bitcoin Core, a confirmed payment
showed the same height and amount, `blockchain.transaction.get` returned
the transaction byte for byte, an unconfirmed payment appeared with its
fee, and a transaction broadcast through electrs reached Bitcoin Core's
pool. Version 0.12 no longer reads blocks over P2P, and `bs` reports
`pruned` false.

### Electrum

**Status:** works.

A watch-only wallet of 45 addresses (P2PKH, P2SH, P2WPKH, P2WSH, P2TR,
from 2015 to the pool, up to 150 transactions each) synced in 30
seconds. All 541 transactions it shared with a public Electrum server
were identical in amount, fee, height, position and confirmations, the
confirmed balance matched, and the wallet verified every header and
merkle proof. Retested over TLS, with the wallet pinning the
self-signed certificate of `bs`: all 615 transactions and 69 unspent
outputs of the wallet, and its balance, were identical to a public
Electrum server.

Sending was tested on testnet5, with testnet5 added to Electrum
([eynhaender/electrum](https://github.com/eynhaender/electrum/tree/feature/testnet5)).
The wallet received coins, broadcast a payment through `bs`, which
relayed it to other nodes within 20 seconds, and replaced it with a
higher fee (RBF). The wallet showed the correct history and balance
after the replacement confirmed.

`blockchain.scripthash.get_balance` reports as unconfirmed the change
the pool makes to the confirmed balance, negative where a pool
transaction spends a confirmed output. Where pool transactions
conflicted, it then reported the outcome of least value, as
`electrum.balance = pessimistic` now does. Of 54 addresses with pool
transactions, each whose pool transactions were the same on both servers
had the same unconfirmed amount as a public Electrum server, 17 of them
negative.

The conflict tests on this page ran with `bs` reporting every
confirmable pool transaction, which includes transactions that conflict
with each other, such as a transaction and its replacement:
`get_mempool` listed both and `listunspent` returned the outputs of
both, until one of them confirmed. By default `bs` now presents one
outcome of each conflict, the one its own block template takes, and
`electrum.conflicts = true` presents them all
([Service Settings](../configuration/services#6-unconfirmed-conflicts),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254)).
A transaction that conflicts with a confirmed one, such as the loser of
a double spend, is not reported either way.
[Wallets: Unconfirmed conflicts](../developers/wallets.html#1-unconfirmed-conflicts)
explains why a wallet sees conflicts with any server, and the choices
it has for presenting and spending around them.

Electrum keeps one side of a conflict in its wallet. On regtest, two
conflicting trees, each a transaction and its child, paid one wallet,
worth 1.5 BTC to it either way. Electrum showed the side that arrived
last and changed sides at restarts and history updates. At times it
showed the child of one side with the other side, a balance of 2.0 BTC,
and its send max then spent both sides, which cannot confirm. Once one
side confirmed, the child of the other remained in the wallet as a local
transaction, counted in its balance
([spesmilo/electrum#11319](https://github.com/spesmilo/electrum/issues/11319)).

With `bs` presenting one outcome of each conflict, the default, the
same test showed the side of the higher fee once it arrived, 1.5 BTC,
and a payment to an address of the other side no longer changed sides.
Once that side confirmed, no local transaction remained. `bs` now also
notifies the addresses of the side that loses a conflict, and answers
`blockchain.transaction.get` for that side with an error, as for a
transaction it does not have
([libbitcoin-server#1303](https://github.com/libbitcoin/libbitcoin-server/issues/1303),
[libbitcoin-server#1302](https://github.com/libbitcoin/libbitcoin-server/issues/1302)).
In 49 restarts over four repeats the wallet always showed the side of
the higher fee, 1.5 BTC. Before, its stored history brought the other
side back after the first restart, next to the child of the higher fee,
2.0 BTC.

### Fedimint

**Status:** works over Esplora. Blocked on bitcoind JSON-RPC by chunked
responses.

Fedimint 0.13.1, from the project's container images, ran on regtest as
a federation of four guardians, each with `bs` as its only chain source,
while Bitcoin Core mined. Only the guardians read the chain: they scan
blocks six deep and broadcast the federation's transactions. Clients
get everything from the guardians. A client joined, deposited two
payments from Bitcoin Core on-chain, sent ecash to a second client,
which redeemed it, and withdrew to Bitcoin Core on-chain. Over Esplora
every step worked, with the same amounts as with Bitcoin Core as the
source.

Over bitcoind JSON-RPC the guardians use the Rust `jsonrpc` crate, which
does not read the chunked responses of `bs` (see [BDK](#bdk),
[libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253),
[fedimint/fedimint#9657](https://github.com/fedimint/fedimint/issues/9657)), so
they never connect. Through a proxy that sized the responses, every step
worked. Given both, the guardians read bitcoind JSON-RPC first and fall
back to Esplora, so that setup works through Esplora alone.

On regtest Fedimint uses a fixed fee rate and does not request fee
estimates, so fee estimation was not tested. The Lightning gateway
(`gatewayd`) was not tested; it runs Fedimint's build of LDK Node 0.7.1
(see [LDK Node](#ldk-node)) or connects to an lnd node (see
[lnd](#lnd)).

### Floresta

**Status:** cannot run on `bs` alone: it requires Utreexo proofs from
its peers, which `bs` does not serve. Alongside a Utreexo peer, `bs`
serves it headers and blocks over encrypted (v2) transport.

Floresta 0.10.0, built from source, ran on mainnet with `bs` added as a
peer next to the peers Floresta found itself: Bitcoin Core nodes and
Utreexo bridges. Floresta connects only over encrypted transport
(BIP324) unless told otherwise, and every connection to `bs` was
encrypted. It took headers from whichever peer was fastest: 430 of its
490 header requests went to `bs`, from the genesis block to the top. Of
the 1,640 blocks it downloaded, 365 came from `bs`, more than from any
other peer. The bridges serve only the proofs, not blocks. `bs` closed
the connection twice, once for a store snapshot and once at the end of
its channel lifetime, and Floresta reconnected each time.

Floresta validates each block with its Utreexo proof, which only the
bridges provide. The proof for one block was never delivered, so it
stopped 95 blocks short of the top. Compact block filters, which `bs`
serves and Floresta requests once it is synced, were therefore not
tested.

### Fulcrum

**Status:** blocked on bitcoind JSON-RPC by chunked responses. Worked
with a test build.

Fulcrum requires a `Content-Length` header on each bitcoind JSON-RPC response, and
`bs` sends single responses with chunked transfer encoding, which
HTTP/1.1 allows ([libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253)). With a test build that sized single responses, Fulcrum
indexed half of mainnet (to height 483,000) at about 9 blocks a second,
with ZMQ block notifications. `bs` serves the Electrum interface itself,
so Fulcrum is not needed in front of it.

### kassiber

**Status:** works over Electrum and Esplora. Bitcoind JSON-RPC needs a
node wallet.

**Electrum** and **Esplora:** 458 of 458 transactions of an address, a
BIP84 and a BIP86 wallet were identical to a public Fulcrum server, with
amounts, fees and timestamps. Version 0.22.78 finds no transactions on
any Esplora server, which is fixed in the 1.0 pre-release tested
([kassiber#811](https://github.com/bitcoinaustria/kassiber/issues/811)).

**Bitcoind JSON-RPC:** requires a wallet in the node. The watch-only
wallets of `bs` exist only on the connection that created them, and
kassiber imports descriptors on another. It also requires `importmulti`,
`listsinceblock`, `listtransactions` and `gettransaction`, which `bs`
does not implement.

### LDK Node

**Status:** works over bitcoind JSON-RPC, bitcoind REST, Esplora, and
Electrum.

LDK Node is the Lightning node library built into [Alby Hub](#alby-hub),
[Bitkit](#bitkit) and [Zeus](#zeus). Release 0.7.1 from crates.io ran on
regtest with `bs` as its only chain source, in the same test as Alby
Hub: Bitcoin Core mined, an lnd node was the channel peer, and LDK Node
received a payment on-chain, opened a channel to lnd, paid and was paid
over it, saw lnd close it cooperatively, accepted a channel from lnd,
force-closed it, swept its output after lnd's delay of 144 blocks, and
sent all its funds back on-chain.

Over bitcoind JSON-RPC and Esplora every step worked. Over bitcoind REST,
which LDK Node uses for blocks with JSON-RPC for the rest, every step
worked. LDK Node's REST client sends no credentials, as Bitcoin Core's
REST interface has none, while `bs` requires a configured
`bitcoind.credential` on REST requests as well, so REST works when no
credential is configured.

Over Electrum, LDK Node does not negotiate the protocol version
([libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256)),
and with a protocol minimum of 1.0, the earlier default, it cannot sync,
as in Alby Hub and Bitkit. With `electrum.protocol_minimum = 1.4`, the
default since [libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285), it works.

### Liana

**Status:** works over Electrum. Its bitcoind mode needs a node wallet.

Tested with Liana 16.0, its daemon `lianad` and `liana-cli`, on regtest,
with a wallet that key A spends at any time and key B after 10 blocks.
Liana opens each Electrum connection with `server.ping` and does not
negotiate the protocol version (`electrum-client` 0.24), as in
[Bitkit](#bitkit)
([libbitcoin-server#1256](https://github.com/libbitcoin/libbitcoin-server/issues/1256),
[wizardsardine/liana#2420](https://github.com/wizardsardine/liana/issues/2420)),
so with a protocol minimum of 1.0, the earlier default, `lianad` does
not start. With `electrum.protocol_minimum = 1.4`, the default since
[libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285),
it starts and received payments, spent with key A,
spent through the recovery path once the timelock had passed, and raised
the fee of a payment (`rbfpsbt`), all broadcast through `bs` and
confirmed. In bitcoind mode Liana keeps its wallet in the node, which
requires bitcoind's wallet methods.

While a payment and its replacement were both unconfirmed, Liana kept
one side, chosen by transaction id: it gives every unconfirmed
transaction of a sync the same time, so the choice falls to BDK's
ordering (see [BDK](#bdk)). When the original came first in that order,
both the wallet that had replaced it and a wallet started fresh listed
the original's change as a coin. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[wizardsardine/liana#2419](https://github.com/wizardsardine/liana/issues/2419)).
Once the replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, the
same test with the original first in that order was correct: the wallet
that had replaced it and a wallet started fresh both listed only the
replacement's change, and their own coin selection spent it in a
transaction Bitcoin Core accepted.

### lnd

**Status:** works on the bitcoind (JSON-RPC and ZMQ) and btcd backends.
On the neutrino (P2P) backend it syncs and receives but cannot broadcast
through `bs`, a fault of neutrino (see [Blixt](#blixt)).

**bitcoind backend:** wallet creation, `newaddress` (P2WKH, NP2WKH,
P2TR), restart with addresses, graph sync and channel validation, and
wallet recovery work. ZMQ blocks arrive within a second of validation.

**neutrino backend:** recovery of a wallet from 2019 (366,000 blocks) took
about 15 minutes and found every reference transaction. Requires a store
created with `node.provide_filters`. lnd 0.20.0 on regtest could not
send: neutrino announced the transaction with an `inv` of type
`MSG_WITNESS_TX`, `bs` did not request it, and lnd logged that no peer
replied. lnd 0.21 uses neutrino 0.17.1, which announces the same way.

**btcd backend:** lnd syncs its wallet with [`rescan`](btcd#rescan),
which `bs` answers from the address index. A wallet with addresses
finishes syncing within a second of start, including after a restart,
and `newaddress` (P2WKH, NP2WKH, P2TR) works. Recovery of the wallet from
2019 (370,000 blocks, 228 addresses) took under 5 minutes and found the
same 403 transactions as the neutrino backend, each at the same height
and with the same amount. The chain notifier found the past spend of an
output in 28 ms by outpoint and in 11 seconds by script alone, the same
spend as the neutrino backend reports. Requires the address index.

**Retest with 0.21.8:** sync, `newaddress` and restart work on the
bitcoind and neutrino backends, and the chain notifier delivered every
confirmation and spend notification for pool transactions when their
block arrived. Republishing a transaction that is already pooled or
confirmed (`wallet publishtx`) succeeds on the bitcoind and btcd
backends, as the [btcd](btcd) interface reports btcd's reject reasons.

### mempool

**Status:** works in its `electrum` mode. Its `esplora` mode is not
supported.

The mempool backend in its `electrum` mode, which reads blocks,
transactions and the pool over bitcoind JSON-RPC and addresses over Electrum.
It indexed the latest blocks, followed new ones, loaded the pool and
served fee recommendations. Against mempool.space: block headers,
transaction lists, transactions, their hex and merkle proofs, the
confirmation status of transactions, fee recommendations, projected
blocks and the 126 unspent outputs of an address all identical.

The pool loaded without errors and held the same transactions as the
`bs` pool (17,054). For 40 sampled pool transactions the fee, weight,
size and status matched [`getmempoolentry`](bitcoind-rpc#getmempoolentry),
and the ancestors and descendants matched
[`getmempoolancestors`](bitcoind-rpc#getmempoolancestors) and
[`getmempooldescendants`](bitcoind-rpc#getmempooldescendants), except
where `bs` holds two spends of one output: mempool links one spender,
so it lists one relative fewer. Address pool totals were zero, as the
Electrum balance reported no unconfirmed amount. `bs` now reports one
(see [Electrum](#electrum)), not yet retested with mempool.

The differences from mempool.space are those of this backend mode,
and the same with Bitcoin Core: spent outputs without the spending
transaction, address totals without output counts (received shows the
balance, sent shows zero), address histories in pages of 10, and no
block status. Each page reads the full address history, so an address
of 462,000 transactions exceeds the frontend's 60 s timeout, although
`bs` answers its history in under 4 s. The pool held fewer transactions
than mempool.space, which reflects the pool of the node, not the
interface; it was within 10% of the pool of Bitcoin Core 32.1 on the
same host.

The `esplora` mode of mempool, which lifts these limits, is not
supported. It calls endpoints of mempool's own electrs fork that are not
part of the [Esplora](esplora) API. `bs` serves `POST /internal/txs`,
`POST /internal/mempool/txs` and the two `/internal/txs/outspends`
lookups, but not `GET /internal/mempool/txs` (the pool in pages),
`GET /internal/block/{hash}/txs` or `GET /address/{address}/txs/summary`.

The backend makes one request per transaction, and per input for its
previous output, one after another, so it should run close to the node:
at a round trip of 186 ms one block took several minutes, on the same
host about a second.

### Nunchuk

**Status:** works over Electrum. Its Core RPC mode needs a node wallet.

Tested with libnunchuk, the library behind Nunchuk's desktop and mobile
apps, at the version in desktop 2.9.6. On mainnet, test wallets in all
four single-sig address types and a 2-of-2 multisig were synced with
`bs` as the Electrum server and with Nunchuk's own server. All 201
transactions, the balances and the coins were the same on both, over TCP
and TLS. On regtest, a single-sig wallet and a 2-of-3 multisig wallet
each sent their balance, signed with one and two keys. The transactions
were broadcast through `bs`, relayed to the miner and confirmed. In Core
RPC mode Nunchuk keeps its wallets in the node, which requires
bitcoind's wallet methods.

Nunchuk sends batched requests only to servers it knows by name. Desktop
2.9.6 does not know `bs` and sends one request at a time. libnunchuk
recognizes `bs` since
[nunchuk-io/libnunchuk#54](https://github.com/nunchuk-io/libnunchuk/pull/54),
which is not yet in a release. With libnunchuk main (8e64806), the same
mainnet sync sent `bs` 106 messages, 90 of them batches, as many
batches as to Nunchuk's own server, and the results were the same over TCP
and TLS.

On regtest, a wallet sent a payment and raised its fee with Nunchuk's
replace function, and Bitcoin Core paid a second wallet and raised that
fee (`bumpfee`). While each payment and its replacement were both
unconfirmed, the sending wallet was correct, as Nunchuk marks its own
replaced transaction. The receiving wallet listed both and counted 0.6
BTC unconfirmed, where 0.3 is correct, and the sending wallet, restored
from its seed, listed both and counted the change of both. In both, send
max spent the outputs of both sides, which cannot confirm. Nunchuk
detects a conflict only once one side confirms. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[nunchuk-io/libnunchuk#58](https://github.com/nunchuk-io/libnunchuk/issues/58)).
Once the replacements confirmed, the wallets were correct.

With `bs` presenting one outcome of each conflict, the default, the
same test with desktop 2.9.6 and with libnunchuk main showed only the
replacements in the wallets restored from their seeds, with the correct
balances, and send max spent one side. The receiving wallet had synced
the payment before its fee was raised. After a history update, Nunchuk
requests each of its pending transactions with
`blockchain.transaction.get` and drops one the server cannot return.
`bs` now answers that request with an error for a replaced transaction
([libbitcoin-server#1302](https://github.com/libbitcoin/libbitcoin-server/issues/1302)).
With libnunchuk main the receiving wallet then dropped the original,
counted 0.3 BTC unconfirmed and send max spent the replacement, as
against Fulcrum. Desktop 2.9.6 keeps the original despite the error,
and still listed both and counted 0.6 BTC.

### ord

**Status:** blocked on bitcoind JSON-RPC by chunked responses. `ord
wallet` requires a node wallet.

ord reads the chain over bitcoind JSON-RPC (`getblockchaininfo`,
`getblockcount`, `getblockhash`, `getblock`, `getblockheader`,
`getrawtransaction` and `gettxout`) with the Rust `jsonrpc` crate, which
does not read the chunked responses of `bs` (see [BDK](#bdk),
[libbitcoin-server#1253](https://github.com/libbitcoin/libbitcoin-server/issues/1253)), so ord
0.29.1 stops at its first request. Through a proxy that sized the
responses, ord indexed a regtest chain of 288 blocks, with sats,
addresses and runes, and its server reported the same block hashes as
`bs`.

`ord wallet` keeps its wallet in the node. It loads a named wallet
(`listwallets`, `loadwallet`) and uses `importdescriptors`,
`listdescriptors`, `listunspent`, `lockunspent`,
`signrawtransactionwithwallet` and `walletprocesspsbt`, which `bs` does
not serve (see [Node wallet clients](#node-wallet-clients)). `ord wallet
create` failed with `method_not_found`.

### Phoenix

**Status:** partial over Electrum: the methods work, but Phoenix for
Android cannot connect to `bs` over TLS.

Phoenix reads the chain only over Electrum, through ACINQ's
lightning-kmp library, and opens with `server.version`. The library's
own Electrum client tests (lightning-kmp master, 21 tests on mainnet)
were run against ACINQ's Electrum server and against `bs`. Over TCP,
`bs` passed 20: fee estimates, transactions, headers, Merkle proofs,
header and script hash subscriptions, history, unspent outputs and
parallel requests. The other test expects the server to name itself
`ElectrumX 1.15.0`.

Over TLS, every connection failed in the handshake. On Android (and on
the JVM), lightning-kmp uses the TLS client of Ktor, which is limited to
TLS 1.2, and the TLS of `bs` speaks only TLS 1.3 and does not downgrade.
ACINQ's server agreed TLS 1.2. Phoenix for Android requires TLS for a
custom server on a host name or IP address, so it cannot connect to
`bs` ([libbitcoin-server#1255](https://github.com/libbitcoin/libbitcoin-server/issues/1255)). Phoenix for iOS uses Apple's network stack, which speaks TLS 1.3,
and was not tested. The app itself was not tested.

### SatSage

**Status:** works.

A tax and holding period analyzer for xpub wallets. Each interface was
compared with a public Electrum server, for an address with 131 unspent
outputs and the history of a BIP84 wallet (300 addresses).

**Native REST:** SatSage recognizes `bs` by `libbitcoin` in the
`server.version` name and finds the address index in
[`configuration`](native#configuration). The outputs of the address,
their transactions and their previous outputs were identical, 131 of 131.
Version 1.0.3 also asks for block times at `block/height/<height>/header`,
which is `block/confirmed/<height>/header` on `bs`, and then gets them
over Electrum.

**Electrum:** the outputs and transactions of the address, 131 of 131,
and the history of the wallet, 150 of 150 entries, were identical.

**Bitcoind JSON-RPC:** `scantxoutset` returned the same 131 outputs, from
the address index, and `getrawtransaction` the same transactions.

**P2P:** SatSage scans client filters and fetches the matching blocks
from `bs` as its only peer. The newest 2,016 blocks and the first 15,000
from the SegWit height were compared. The scan found the 6 outputs the
public server has there, and discarded its two false positives.

Its import of xpubs from a node wallet (`listdescriptors`) requires a
node wallet.

### Sparrow Wallet

**Status:** works.

Wallets load, and silent payment wallets are scanned and notified over
`blockchain.silentpayments.subscribe`. Requires the address index, and
for silent payments `node.silent_start_height`.

Sparrow 2.5.8's own wallet code, run without its interface, synced a
BIP84 wallet over both the Electrum and the Sparrow interface: the same
283 transactions, at the same heights and with the same fees, as from a
public Electrum server. A wallet with keys received coins, and sent them
through `bs` with Sparrow's send max.

While a transaction and its replacement were both pending, Sparrow listed
both, counted the outputs of both in its balance (99,067 sat, where the
public server gave 49,425), and its send max spent both, which cannot
confirm. `bs` then reported both sides of a conflict (see
[Electrum](#electrum)), and Sparrow does not resolve them
([sparrowwallet/sparrow#2140](https://github.com/sparrowwallet/sparrow/issues/2140),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254)). Once the
replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, the
same wallet code synced over the Sparrow interface while a transaction
and its replacement were both pending listed only the replacement, with
its output as the balance, and its send max spent only that output.
With `sparrow.conflicts = true` it again listed both and its send max
spent both. Once the replacement confirmed, both were correct.

### Specter Desktop

**Status:** works in Spectrum mode over Electrum. Core mode needs a node
wallet.

In Spectrum mode (Spectrum 0.8.0), Specter negotiates protocol 1.4. A
watch-only BIP84 wallet imported by descriptor, with 600 receive and
change addresses, synced 285 confirmed transactions, every one at the
same height as a public Electrum server reports for the same addresses,
and the same balance. Spectrum makes its requests one at a time, so its
sync time grows with the round trip time to the server. In Core mode
Specter keeps its wallets in the node, which requires bitcoind's wallet
methods.

### Stack Wallet

**Status:** works over Electrum.

Stack Wallet 2.7.5 for Linux ran on mainnet against `bs`, restoring the
public BIP39 test wallet ("abandon … about"); its Android app uses the
same Electrum code. Stack Wallet opens each connection with
`server.version` without arguments. The protocol defines that call as
`server.version(client_name="", protocol_version="1.4")`, so the request
asks for 1.4. `bs` negotiates a missing protocol version at
`electrum.protocol_minimum`. At 1.0, the earlier default, it rejects the
wallet's `blockchain.scripthash.get_history` requests, and the restore
fails with "JSON-RPC error 1: bad_request".

With the request's arguments supplied as `["", "1.4"]`, the restore
completed without errors, and the balance and transaction history were
identical to those from Stack Wallet's own server. With
`electrum.protocol_minimum = 1.4`, the default since
[libbitcoin-server#1285](https://github.com/libbitcoin/libbitcoin-server/pull/1285), `bs` negotiates
the request without arguments at 1.4.

### Trezor Suite

**Status:** works.

Tested with the Suite desktop app, which alone takes a custom Electrum
server, and the Trezor Safe 5 emulator. On mainnet, a test wallet with
20 Bitcoin accounts (native SegWit, Taproot, P2SH-SegWit and legacy) was
discovered with `bs` as its Electrum server and with Trezor's own
servers. Accounts and transactions were the same on both: every
transaction height, amount and fee, and full histories of 381
transactions. TCP and TLS gave the same result.

On regtest, Suite found the funded account through `bs` and sent a
payment signed on the emulator. The transaction was broadcast through
`bs`, relayed to the miner and confirmed, and Suite showed it with the
new balance.

A further test on regtest had Suite send a payment and raise its fee
with its own "Bump fee", and Bitcoin Core pay the account and raise that
fee (`bumpfee`). While each payment and its replacement were both
unconfirmed, the account balance was correct, but Suite listed all four
as pending, offered to speed up or cancel the replaced payment, and
composed send max from the outputs of both sides of each, an amount
above the balance that it then refused. `bs` then reported both sides of a conflict (see [Electrum](#electrum),
[libbitcoin-server#1254](https://github.com/libbitcoin/libbitcoin-server/issues/1254),
[trezor/trezor-suite#35755](https://github.com/trezor/trezor-suite/issues/35755)).
Once the replacements confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, the
same test listed only the two replacements as pending, also after a
fresh profile rediscovered the account, and composed send max from
their outputs.

### Wasabi Wallet

**Status:** works on bitcoind JSON-RPC, including a payment received and
sent with real coins.

Wasabi 2.8.5 removed its own indexer and reads compact block filters
from the node with `getblockfilter`, in batches of 100 with
`getblockhash`. It also fetches matching blocks with `getblock`, fee
estimates with `estimatesmartfee`, and broadcasts with
`sendrawtransaction`. Requires `node.provide_filters`. A wallet
recovered from 2017 history synced 496,000 filters from the SegWit
height in 17 minutes. All 225 transactions it lists were identical, with
heights, to a public Electrum server. The others it leaves out are dust
below its 5,000 sat threshold. A new wallet received a payment, and sent
it back through `bs`, which relayed it to the network, where it
confirmed in the next block. Fee estimates matched Bitcoin Core.

Wasabi takes unconfirmed transactions and its fallbacks from P2P peers
it chooses from the network, not from the node, and its coinjoins from a
coordinator. These were not tested.

### Zeus

**Status:** works over Esplora (LDK Node) and P2P (embedded lnd).

New Zeus wallets run an embedded LDK Node, which reads the chain from
an Esplora server set in the app. Zeus 13.2.5 for Android, in an
emulator with only `bs` as its Esplora server, synced a new wallet and
received a payment on mainnet; the transaction, its confirmation and
the fee estimates came from `bs`, identical to Blockstream's Esplora.
Zeus showed the confirmed payment as pending until the app restarted,
with `bs` and with Blockstream's server.

LDK Node broadcasts through the Rust `esplora-client` crate, which
posts the transaction to `POST /tx` as hex with no `Content-Type`. `bs`
first read a body only for a known content type and dropped these
broadcasts; it now reads a body without a content type
([libbitcoin-server#1252](https://github.com/libbitcoin/libbitcoin-server/issues/1252)).
Retested on 2026-11-30 with a new wallet: Zeus received a payment, sent
all of it to a BDK wallet, and later sent all it held back to the
sender, all broadcast through `bs` and confirmed.

The BDK wallet paid Zeus and then raised the fee of that payment (see
[BDK](#bdk)). While both were unconfirmed, Zeus showed one incoming
payment of the right amount, under the transaction id of the original,
which the network had dropped. LDK Node keeps its on-chain wallet in
BDK, which chose that side
([bitcoindevkit/bdk#2481](https://github.com/bitcoindevkit/bdk/issues/2481)).
Once the replacement confirmed, the wallet was correct.

With `bs` presenting one outcome of each conflict, the default, a
repeat on mainnet, with the original chosen to win BDK's tie, showed
the incoming coin as an output of the replacement, and its coins could
be sent through `bs` once it confirmed.

The other wallet type, an embedded lnd node, uses Neutrino. lnd 0.21.8
with the configuration Zeus writes, connected only to `bs` over P2P,
synced to the top in about a minute, passed the two filter header
checks that Zeus sets, and created addresses across restarts. Zeus's
default fee estimate URL (`nodes.lightning.computer`) served a
certificate for another host. Zeus's peer latency test, an HTTP request
to port 8333, reports a peer that closes the connection in under 100 ms
as unreachable, as `bs` does on a local network.

### Node wallet clients

Some clients keep their wallet in the node, and call bitcoind's wallet
methods to create it, import descriptors or addresses, list and lock
unspent outputs, fund, sign and send. `bs` implements only some of them,
for watch-only wallets that exist only on the connection that created
them (see [bitcoind JSON-RPC](bitcoind-rpc#12-methods-not-served)), and
these clients have no other backend, so they cannot be run on `bs`:

| Client | Kind | Wallet methods required |
| ------ | ---- | ----------------------- |
| [Eclair](https://github.com/ACINQ/eclair) | Lightning node | `fundrawtransaction`, `walletprocesspsbt`, `listunspent`, `lockunspent`, `getnewaddress`, `sendtoaddress`, … |
| [JoinMarket](https://github.com/JoinMarket-Org/joinmarket-clientserver) | Coinjoin | `importmulti` (legacy wallet), or `importdescriptors` in JoinMarket-NG, and `listunspent` |

Liana, Nunchuk, Specter Desktop and kassiber also need a node wallet on bitcoind JSON-RPC,
and work over Electrum instead, so they stay in the matrices with **No**
on bitcoind JSON-RPC.
`ord wallet` also needs a node wallet, where ord's index and server do
not (see [ord](#ord)).
