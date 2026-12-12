# BX Settings

## 1. The configuration file

Bitcoin Explorer (`bx`) runs with built-in mainnet defaults, and reads no
configuration file unless one is given. Every command accepts
`-c <path>` (`--config <path>`), or the path can be set in the `BX_CONFIG`
environment variable:

```
$ bx fetch-height --config bx.cfg
$ export BX_CONFIG=~/bx.cfg
$ bx fetch-height
```

A command line option takes precedence over a configuration setting.
The file uses the same syntax as the `bs` configuration file
([Configuration File](file)).

## 2. Displaying settings

`bx settings` prints every setting with the value in effect, in
configuration file form:

```
$ bx settings --config bx.cfg
```

## 3. Settings

`bx` has four sections. `[bitcoin]`, `[forks]` and `[prefix]` have the
names and network defaults of the same sections of `bs`
([Settings Reference](reference)), so one network is configured alike in
both.

### 3.1 `[bitcoin]`

| Setting | Default | Purpose |
| ------- | ------- | ------- |
| `bitcoin.network` | `mainnet` | The network of the defaults: `mainnet`, `testnet3`, `testnet4`, `regtest`, `signet` or `testnet5`. |

The network is that of `-n` (`--network`) on the command line, otherwise
`bitcoin.network`, otherwise mainnet. It selects the default of each
`[forks]` and `[prefix]` setting, and so of each command option that
falls back to one. A configured setting overrides the network's default.

### 3.2 `[forks]`

The consensus rules, by the names and network defaults of the `bs`
`[forks]` settings ([Soft Forks](forks)). `script-decode` renders a
script under the rules of the configured forks, unless `--flags` is
given. Every rule of the network is enabled by default, and the proposed
rules (`bip360`, `bip_csmux`, `bip_panic`, `bip_hashcover`) are
disabled.

### 3.3 `[prefix]`

The prefixes and versions with which `bx` reads and writes addresses,
keys and descriptors, and the BIP44 coin type of the accounts it derives.

| Setting | Mainnet | Test networks | Purpose |
| ------- | ------- | ------------- | ------- |
| `prefix.coin` | `0` | `1` | The BIP44 coin type. |
| `prefix.hd_private` | `76066276` | `70615956` | The extended private key prefix (`xprv`, `tprv`). |
| `prefix.hd_public` | `76067358` | `70617039` | The extended public key prefix (`xpub`, `tpub`). |
| `prefix.p2kh` | `0` | `111` | The pay-to-public-key-hash address prefix. |
| `prefix.p2sh` | `5` | `196` | The pay-to-script-hash address prefix. |
| `prefix.silent` | `sp` | `tsp` | The silent payment address prefix. |
| `prefix.silent_scan` | `spscan` | `tspscan` | The silent payment scan key prefix. |
| `prefix.silent_spend` | `spspend` | `tspspend` | The silent payment spend key prefix. |
| `prefix.wif` | `128` | `239` | The wallet import format (WIF) prefix. |
| `prefix.witness` | `bc` | `tb` | The witness address prefix, `bcrt` on regtest. |

### 3.4 `[server]`

| Setting | Default | Purpose |
| ------- | ------- | ------- |
| `server.url` | `http://wormer.libbitcoin.net:8180`, `http://carmine.libbitcoin.net:8180` | The `bs` native interfaces used by the online commands, tried in order, multiple allowed. |
| `server.connect_retries` | `0` | The number of times to retry each server. |
| `server.connect_timeout_seconds` | `5` | The time limit for each step of a request. |
| `server.cert_auth` | empty | The trusted server certificate directory (`*.PEM`), enables server authentication. |
| `server.cert_path` | empty | The client certificate file (`.PEM`), enables client authentication. |
| `server.key_path` | empty | The client private key file (`.PEM`). |
| `server.key_pass` | empty | The password of the client private key file, optional. |
| `server.credential` | empty | The `username:password` sent as HTTP Basic authorization. |

A relative `cert_auth`, `cert_path` or `key_path` is resolved from the
directory of the configuration file.

By default the online commands use the community servers
([Community Servers](public)), each tried in turn until one answers. An
online command also accepts a server URL on its command line, which is
then the only server used.

## 4. Secure and authorized servers

An `https` or `wss` URL connects over TLS. With `cert_auth`, the server's
certificate must chain to one in that directory and match the URL's host
name. Without it the connection is encrypted, but the server is not
authenticated. A client certificate and key are presented where the
server requires client authentication (`cert_auth` of the `bs`
service), and a credential where it requires one (`credential` of the
`bs` service):

```ini
[server]
url = https://node.example.com:8143
cert_auth = certs
credential = alice:secret
```

The credential is not encrypted on a clear (`http`) URL.

## 5. Another network and a local server

`-n` selects a network for one command, and `bitcoin.network` for every
command. For testnet3, with a local `bs` serving its native interface
([Block explorer](setups#6-block-explorer)):

```ini
[bitcoin]
network = testnet3

[server]
url = http://127.0.0.1:18180
```

```
$ bx settings -n testnet3
```

shows the defaults of a network. The server port is the `bs` native port
on the chain: `18180` on testnet3, `48180` on testnet4, `58180` on
testnet5, `38180` on signet and `28180` on regtest
([Conventional Ports](ports)).
