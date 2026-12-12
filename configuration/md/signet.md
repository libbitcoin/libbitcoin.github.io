# Signet

Signet is a public test network whose blocks are signed by its operators
instead of being mined competitively, so it produces blocks steadily, about
321,000 to date.

Start the node on signet:

```
$ bs -n signet
```

`-n signet` applies the built-in signet defaults below, and keeps its files
in a `signet` directory under the working directory (or `folders.root`),
apart from any other network's: the store in `signet/store`, and the log
files and the peer address cache (`peers.cache`) in `signet`. Every run
selects the network the same way. Without `-n signet`,
`bitcoin.network = signet`, or the signet genesis block in
`bitcoin.genesis_block`, `bs` uses mainnet defaults and the `mainnet`
directory.

## Defaults

These are the settings in which the signet defaults differ from mainnet, as
displayed by `bs -n signet --settings`. The derived bucket counts of the
other tables also differ, as do the service ports ([Ports](#ports)).

```ini
[bitcoin]
network = signet
bip16_activation_time = 1329264000
bip34_activation_sample = 0
bip34_activation_threshold = 0
bip34_enforcement_threshold = 0
bip34_freeze = 0
bip65_freeze = 0
bip66_freeze = 0
bip9_activation_period = 0
bip9_bit0_start = 4294967295
bip9_bit0_threshold = 0
bip9_bit0_timeout = 0
bip9_bit1_start = 4294967295
bip9_bit1_threshold = 0
bip9_bit1_timeout = 0
bip9_bit2_activation_height = 0
bip9_bit2_speedy_trial = false
bip9_bit2_start = 4294967295
bip9_bit2_threshold = 0
bip9_bit2_timeout = 0
bip9_bit4_activation_height = 0
bip9_bit4_start = 0
bip9_bit4_threshold = 0
bip9_bit4_timeout = 0
checkpoint = 00000008819873e925422c1ff0f99f7cc9bbb232af63a077a480a3633bee1ef6:0
genesis_block = 0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a008f4d5fae77031e8ad222030101000000010000000000000000000000000000000000000000000000000000000000000000ffffffff4d04ffff001d0104455468652054696d65732030332f4a616e2f32303039204368616e63656c6c6f72206f6e206272696e6b206f66207365636f6e64206261696c6f757420666f722062616e6b73ffffffff0100f2052a01000000434104678afdb0fe5548271967f1a67130b7105cd6a828e03909a67962e0ea1f61deb649f6bc3f4cef38c4f35504e51ec112de5c384df7ba0b8d578a4c702b6bf11d5fac00000000
milestone = 00000002a5e0ba0498f1e9f4591af0b66b63c654665efe65206fd0ae7bbaf923:321295
minimum_work = 00000000000000000000000000000000000000000000000000001090e9dc1520
proof_of_work_limit = 503543726
signet_challenge = 1 [03ad5e0edad18cb1f0fc0d28a3d4f1f3e445640337489abb10404f2d1e086be430] [0359ef5021964fe22d6f8e05b2463c9540ce96883fe3b278760f048f5189f2e6c4] 2 checkmultisig

[forks]
signet = true

[peer]
identifier = 1087308554

[prefix]
hd_private = 70615956
hd_public = 70617039
p2kh = 111
p2sh = 196
silent = tsp
silent_scan = tspscan
silent_spend = tspspend
wif = 239
witness = tb

[inbound]
bind = 0.0.0.0:38333

[outbound]
seed = signet.libbitcoin.net:38333
seed = seed.signet.bitcoin.sprovoost.nl:38333
seed = seed.signet.achownodes.xyz:38333

[table.header]
expected = 330000
size = 0

[table.txs]
buckets = 330001
size = 0

[table.tx]
expected = 35000000
size = 0

[table.ins]
expected = 90000000
size = 0

[table.outs]
expected = 175000000
size = 0

[table.input]
size = 0

[table.output]
size = 0

[table.candidate]
buckets = 330001

[table.confirmed]
buckets = 330001

[table.state]
buckets = 330001

[table.pool]
expected = 25000

[table.wtxid]
expected = 25000
```

- `[bitcoin]` replaces the chain parameters: genesis block, soft fork
  activations, checkpoint, milestone, minimum work and proof of work limit.
- `bitcoin.signet_challenge` is the script that each block's signature must
  satisfy, here a 1 of 2 multisig of the signet operators.
- `forks.signet` requires the block signatures (BIP325).
- `peer.identifier` is the signet network magic.
- `[outbound]` replaces the mainnet seeds.
- `[prefix]` sets the testnet address and key prefixes used by the server
  ([Settings Reference](reference#6-prefix-and-wallet)).
- `[table.*]` sizes the chain-height tables for about 330,000 blocks and
  starts every table body empty.

## Configuration

A configuration file is needed only to change a default, and network
operation needs none. The admin console and the block explorer are served
locally by default, on ports 38080 and 38180. This file selects the
network:

```ini
[bitcoin]
network = signet
```

Save it as `signet.cfg` and start the node with it:

```
$ bs -c signet.cfg
```

`bitcoin.network` in the file selects the network, so `-n` is not needed.
The store is the same `signet` store.

## Mining

The public signet can be synced and served, but not mined: its challenge
is a 1 of 2 multisig of its operators, so only they can sign its blocks.
To mine, run a signet of your own. Every signet has the same genesis
block, but its challenge defines its chain, and its network magic is
derived from the challenge, so a signet with another challenge is a
separate network.

Configuring a challenge other than the public signet's resets the public
signet defaults that are of its chain, unless each is configured:

- `bitcoin.milestone` becomes the genesis block.
- `bitcoin.minimum_work` becomes zero.
- `outbound.seed` is cleared, so other nodes join by `[manual]` peer or
  configured seeds.
- `node.currency_window_minutes` becomes zero, since a new chain is far
  behind the clock.

The files are kept in the `signet` directory, as for the public signet,
so a machine that runs both sets a separate `folders.root` for each.
Signet requires segwit: with `forks.bip141 = false` startup fails with
`signet requires witness`.

### Open signet

Anyone can mine an open signet. Its challenge is `1` (`OP_TRUE`), which
an empty solution satisfies:

```ini
[bitcoin]
network = signet
signet_challenge = 1
```

Every miner works as on any other network: stratum with full extranonce,
time and version rolling, and `getblocktemplate`.

### Signed signet

Only the holders of its keys can mine a signed signet. Its challenge is a
public key (P2PK) or a bare multisig, and each node of the signet
configures the same challenge. The node that mines over stratum also
holds the keys, in WIF:

```ini
[bitcoin]
network = signet
signet_challenge = [0370f0fbaffdef4f4708a98d5f6ce0ffe8eb41ab914cac7e91f4e63c328c3e1aae] checksig

[signet]
key = cSi6iP2nLc7cJso3H9C6CRec3nEvEzMP3PhuNqdQaq4HRj5KmcLU
```

A multisig challenge, such as `1 [key1] [key2] 2 checkmultisig`, takes
one `signet.key` for each signer, in any order. A key can be made with
`bx`:

```
$ bx seed | bx ec-new
$ bx ec-to-wif --version 239 <secret>
$ bx ec-to-public <secret>
```

Startup fails with `invalid configuration [signet]` if the challenge is
not P2PK or bare multisig, a key is not in the challenge or is repeated,
the keys are fewer than the multisig requires, or stratum is enabled on
a signed challenge without a key.

Each kind of miner works as follows on a signed signet:

- **Stratum v1 and v2.** The node signs the coinbase of each job (the
  BIP325 solution in the witness commitment), so the miner rolls only the
  nonce. Stratum v1 sends an `extranonce2_size` of zero and a version
  rolling mask of zero, and stratum v2 extended channels get no
  extranonce range. Each job is signed and issued again every second,
  with a later time. A share with a changed time, version or extranonce
  is rejected (`invalid signet block solution`). CPU, GPU and the web
  miner fit this. ASICs do not, since they roll the fields that BIP325
  signs, which no signed signet allows.
- **`getblocktemplate`.** The miner builds the coinbase, so it signs the
  solution with its own key, for example with Bitcoin Core's
  `contrib/signet/miner`. The template carries `signet_challenge`, and the
  request must declare the `signet` rule
  ([getblocktemplate](../interfaces/bitcoind-rpc#getblocktemplate)). The
  node needs no key.
- **Web miner.** Stratum v1, v2 and local work with the jobs the node signs. Its
  `getblocktemplate` modes stop with `This signet requires block
  signatures; use stratum (v1 or v2).`, since the browser holds no key.

### Serving miners

The stratum services are off until `connections` is set. This adds
stratum v1 and v2, and serves the admin console with its mining page and
the native site with its web miner on every interface, rather than the
local machine only:

```ini
[stratum_v1]
bind = 0.0.0.0:38880
connections = 10
advertise = http://localhost:38880
minimum_difficulty = 0.0001
start_difficulty = 0.0001

[stratum_v2]
bind = 0.0.0.0:38980
connections = 10
advertise = http://localhost:38980
minimum_difficulty = 0.0001
start_difficulty = 0.0001

[admin]
bind = 0.0.0.0:38080
connections = 10

[native]
bind = 0.0.0.0:38180
connections = 10
advertise = http://localhost:38180
```

- `advertise` gives the web miner the URL of each stratum service, and
  the admin console the URL of the native site. Use the host's public
  name where miners connect from other machines.
- `minimum_difficulty` and `start_difficulty` set share difficulty below
  that of a block, so not every share is a block and progress shows.
  Share difficulty never exceeds that of the block, and the default floor
  of 1 is above that of a new signet, so without them every share is a
  block.

The coinbase pays the miner's account: the stratum v1 username up to its
first dot, an address of the signet, or `payout_address` where it is set
([Stratum v1](../interfaces/stratum-v1#miningauthorize),
[Stratum v2](../interfaces/stratum-v2)).

## Ports

On signet, each service listens by default on its
mainnet port plus 30,000 ([Conventional Ports](ports)):

| Service | Section | Clear | Secure |
| ------- | ------- | ----- | ------ |
| P2P network | `[inbound]` | 38333 | 38333 |
| Admin web | `[admin]` | 38080 | 38043 |
| Native web and REST | `[native]` | 38180 | 38143 |
| Bitcoind RPC and REST | `[bitcoind]` | 38280 | 38243 |
| ZMQ | `[zmq]` | 38380 | 38343 |
| BTCD RPC | `[btcd]` | 38480 | 38443 |
| Electrum | `[electrum]` | 38580 | 38543 |
| Sparrow | `[sparrow]` | 38680 | 38643 |
| Esplora | `[esplora]` | 38780 | 38743 |
| Stratum v1 | `[stratum_v1]` | 38880 | 38843 |
| Stratum v2 | `[stratum_v2]` | 38980 | – |
| Stratum Local | `[stratum_sl]` | 39080 | 39043 |
| Accounting | `[accounting]` | 39180 | 39143 |
