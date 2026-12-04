# BX Commands

<div class="banner"><strong>Bitcoin Explorer (<code>bx</code>) for version 4 is in development.</strong> Commands may be incomplete or change before release.</div>

Bitcoin Explorer (`bx`) is the libbitcoin command line client. Its
commands work offline, on keys, addresses, transactions, scripts and
encodings, and online, querying a libbitcoin server. It is built on
libbitcoin-explorer, which depends on libbitcoin-system and
libbitcoin-network (see
[Developers](../developers/index)).

Each command is run as `bx <command>`, with `bx <command> --help`
describing its arguments. Commands read their main argument from the
command line or from standard input, so they can be piped together. For
example, the key at BIP32 path `m/0'/1` of a seed, and its legacy and
segwit addresses:

```
$ bx hd-new 000102030405060708090a0b0c0d0e0f | bx hd-private --hard --index 0 | bx hd-private --index 1 | bx hd-to-ec | bx ec-to-public
03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c

$ bx ec-to-address 03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c
1JQheacLPdM5ySCkrZkV66G2ApAXe1mqLj

$ bx ec-to-witness bc 03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c
bc1qhm6697d9d2224vfyt8mj4kw03ncec7a7fdafvt
```

## 1. Commands

178 commands, by category:

| Category | Commands |
| -------- | -------- |
| [Wallet](#2-wallet) | 42 |
| [Key encryption](#3-key-encryption) | 9 |
| [Stealth](#4-stealth) | 3 |
| [Transaction](#5-transaction) | 11 |
| [Messaging](#6-messaging) | 2 |
| [Online](#7-online) | 30 |
| [Properties](#8-properties) | 44 |
| [Encoding](#9-encoding) | 12 |
| [Hash](#10-hash) | 6 |
| [Math](#11-math) | 15 |
| [Meta](#12-meta) | 4 |

## 2. Wallet

| Command | Description |
| ------- | ----------- |
| `address-decode` | Convert a payment address to its component parts. |
| `address-embed` | Create a pay-to-public-key-hash payment address with an embedded record of binary data. WARNING: any coin spent to this address is lost. |
| `address-encode` | Convert a RIPEMD160 value to a payment address. |
| `address-to-key` | Derive the payments search key of a payment address. |
| `address-to-script` | Derive the output script of a payment address, as plain text tokens. |
| `dice-entropy` | Convert a sequence of dice rolls to Base16 entropy. Each roll is one character, the face value 0 to 15 as a hexadecimal digit, so the rolls of a sixteen-sided die are their own Base16 encoding. Subtract one from each roll of a die with faces numbered from one, writing a six-sided roll of 1 to 6 as 0 to 5. |
| `dice-rolls` | Get the number of dice rolls that dice-entropy requires for an entropy size, the count least likely to be rejected and rolled again. |
| `ec-decompress` | Decompress a compressed EC public key. |
| `ec-new` | Create a new Base16 EC private key from entropy. |
| `ec-to-address` | Create a pay-to-public-key-hash address from an EC public key. |
| `ec-to-public` | Derive the EC public key of an EC private key. Defaults to the compressed public key format. |
| `ec-to-taproot` | Create a BIP341 pay-to-taproot address from an EC public key, the internal key, committed to an optional script tree merkle root. |
| `ec-to-wif` | Convert an EC private key to a WIF private key. The result associates with the compressed public key format by default. |
| `ec-to-witness` | Create a BIP173 pay-to-witness-public-key-hash address from an EC public key. |
| `electrum-decode` | Convert an Electrum mnemonic to its numeric entropy. Entropy round-trips with the electrum-new command. |
| `electrum-new` | Create an Electrum mnemonic from entropy. After the mnemonic is created, entropy round-trips with the electrum-decode command. |
| `electrum-to-prefix` | Identify the type of an Electrum mnemonic, 'standard', 'witness', '2fa' or '2faw'. Electrum words that also form an Electrum v1 or BIP39 mnemonic are 'old' or 'bip39', and any other words are 'none'. |
| `electrum-to-seed` | Convert an Electrum dictionary-based mnemonic to a wallet seed. Entropy cannot be derived from the seed. WARNING: mnemonic should be created from properly generated entropy. |
| `electrum-v1-decode` | Convert an Electrum v1 mnemonic to its numeric entropy. Entropy round-trips with the electrum-v1-encode command. |
| `electrum-v1-encode` | Convert numeric entropy to its Electrum v1 mnemonic, the format of Electrum wallets prior to version 2. Entropy round-trips with the electrum-v1-decode command. |
| `electrum-v1-to-seed` | Convert an Electrum v1 mnemonic to its master private key, as Base16. The master public key is the EC public key of the master private key. Electrum accepts a mnemonic that was not encoded from entropy, and so does this command. |
| `hd-new` | Create a new HD (BIP32) private key from entropy. |
| `hd-private` | Derive a child HD (BIP32) private key from another HD private key. |
| `hd-public` | Derive a child HD (BIP32) public key from another HD public or private key. |
| `hd-to-ec` | Convert a HD (BIP32) public or private key to the equivalent EC public or private key. |
| `hd-to-public` | Derive the HD (BIP32) public key of a HD private key. |
| `mnemonic-decode` | Convert a BIP39 mnemonic to its numeric entropy. |
| `mnemonic-encode` | Convert numeric entropy to its BIP39 mnemonic. |
| `mnemonic-to-seed` | Convert a BIP39 dictionary-based mnemonic to a wallet seed. Entropy cannot be derived from the seed. WARNING: mnemonic should be created from properly generated entropy. |
| `qrcode` | Create a square QRCODE PNG file for text, such as a Bitcoin URI, an address or a key. |
| `script-to-address` | Create a BIP16 pay-to-script-hash address from a script. |
| `script-to-key` | Derive the payments search key of an output script. |
| `script-to-witness` | Create a BIP173 pay-to-witness-script-hash address from a script. |
| `slip39-combine` | Recover a master secret from SLIP39 shares, as Base16. A threshold of shares from each of a threshold of groups is required. |
| `slip39-decode` | Decode the metadata of a SLIP39 share, as JSON. |
| `slip39-split` | Split a master secret into groups of SLIP39 shares, one share per line, in group order. |
| `uri-decode` | Decompose a Bitcoin URI into its parts. |
| `uri-encode` | Compose a Bitcoin URI from specified parts. |
| `wif-to-ec` | Convert a WIF private key to an EC private key. |
| `wif-to-public` | Derive the EC public key from a WIF private key. |
| `witness-to-key` | Derive the payments search key of a witness address. |
| `witness-to-script` | Derive the output script of a witness address, as plain text tokens. |

## 3. Key encryption

| Command | Description |
| ------- | ----------- |
| `ec-to-ek` | Encrypt an EC private key as an encrypted private key (BIP38). |
| `ek-address` | Create a payment address derived from an intermediate passphrase token (BIP38). |
| `ek-new` | Create an encrypted private key from an intermediate passphrase token (BIP38). |
| `ek-public` | Create an encrypted public key from an intermediate passphrase token (BIP38). |
| `ek-public-to-address` | Extract the payment address of an encrypted public key (BIP38). |
| `ek-public-to-ec` | Extract the EC public key of an encrypted public key (BIP38).  |
| `ek-to-address` | Extract the payment address of an encrypted private key (BIP38). |
| `ek-to-ec` | Recover the EC private key from an encrypted private key (BIP38). |
| `token-new` | Create an intermediate passphrase token for deferred encrypted key generation (BIP38). |

## 4. Stealth

| Command | Description |
| ------- | ----------- |
| `stealth-public` | Derive the stealth public key necessary to address and to identify a stealth payment. |
| `stealth-secret` | Derive the stealth private key necessary to spend a stealth payment. |
| `stealth-shared` | Derive the secret shared between an ephemeral key pair and a scan key pair. Provide scan SECRET and ephemeral PUBKEY, or ephemeral SECRET and scan PUBKEY. |

## 5. Transaction

| Command | Description |
| ------- | ----------- |
| `input-set` | Assign a script to an existing transaction input. |
| `input-sign` | Create an endorsement for a transaction input. |
| `input-validate` | Validate a transaction input endorsement. |
| `script-decode` | Decode a script to plain text tokens. |
| `script-encode` | Base16 encode a plain text script. |
| `taproot-control` | Create the BIP341 control block of a tapscript leaf for an internal EC public key, for a script path witness. |
| `taproot-root` | Calculate the BIP341 script tree merkle root of a tapscript leaf and its path. |
| `tx-decode` | Decode a Base16 transaction. |
| `tx-encode` | Encode an unsigned transaction as Base16. |
| `witness-decode` | Decode a witness to bracketed Base16 data tokens. |
| `witness-encode` | Base16 encode a witness of bracketed Base16 data tokens. |

### Taproot signing

`input-sign --taproot` (`-t`) creates the BIP341 Schnorr signature of a
taproot input, for a key path or a script path spend:

| Option | Purpose |
| ------ | ------- |
| `-t`, `--taproot` | Sign a taproot input. The CONTRACT is the tapscript leaf of a script path spend, or empty (`""`) for a key path spend. |
| `-p`, `--prevout` | The previous output of each input, in input order, as `SCRIPT:SATOSHI`. Required, one for every input of the transaction, since a taproot signature commits to them all. |
| `-r`, `--root` | The script tree merkle root committed by the output, for a key path spend of an output that has one. |
| `-x`, `--auxiliary` | The 32 bytes of auxiliary randomness (BIP340), defaults to zero, so the signature is deterministic. |
| `-s`, `--sign_type` | `default`, `all`, `none` or `single`, defaults to `all`. |
| `-a`, `--anyone` | Add anyone can pay to `all`, `none` or `single`. |
| `-i`, `--index` | The input to sign, defaults to 0. |

The signature is 64 bytes with `default`, which commits to the whole
transaction as `all` does, and 65 bytes otherwise, the sighash type
appended. `default` cannot be combined with `--anyone`. The `--segwit`
and `--value` options are of version 0 witness inputs, and are not used.

For a key path spend, the private key is the internal key, which the
command tweaks to the output key, with the merkle root where there is
one. The witness is the signature alone:

```
$ bx ec-to-public e8f32e723decf4051aefac8e2c93c9c5b214313817cdb01a1494b917c8436b35
0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2

$ bx ec-to-taproot bc 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2 | bx bech32-decode | bx get-program
f1ab61b4cb4b994dbb8abdc1a228330d370c1f73c0ad418dfa1439f1ce25a084

$ bx tx-encode -v 2 -i 6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d:0 -o "1 [f1ab61b4cb4b994dbb8abdc1a228330d370c1f73c0ad418dfa1439f1ce25a084]:99000"
02000000011da0af1706a31185763837b33f1d90782c0a78bbe644a59c987ab3ff9c0b346e0000000000ffffffff01b882010000000000225120f1ab61b4cb4b994dbb8abdc1a228330d370c1f73c0ad418dfa1439f1ce25a08400000000

$ bx input-sign -t -s default -p "1 [f1ab61b4cb4b994dbb8abdc1a228330d370c1f73c0ad418dfa1439f1ce25a084]:100000" e8f32e723decf4051aefac8e2c93c9c5b214313817cdb01a1494b917c8436b35 "" <tx>
794812d5b280260fea7dbcfd568b2f7bca2508c5f391a61d2b9e374e0eda313aa4a3771eaf0f5b7a7d876ff2a6b33f55eb612c9830198f567c93cb14493967c5

$ bx input-set -w "[<signature>]" "" <tx>
```

For a script path spend, the private key is that of the leaf, and the
CONTRACT is the leaf script. `taproot-root` gives the merkle root that
`ec-to-taproot --root` commits to, and `taproot-control` the control
block, each with `--path` for the hashes of a leaf's path in a larger
tree. The witness is the signature, the encoded leaf script and the
control block:

```
$ bx taproot-root "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig"
722fa633ac8ea27156b70b6b3372d5e30be4970de56f7d6f725fbbbf053559b3

$ bx ec-to-taproot -r 722fa633ac8ea27156b70b6b3372d5e30be4970de56f7d6f725fbbbf053559b3 bc 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2
bc1p9zd3tq058hhmtzguuneu02r8kxr8xaq82wk9h243856z5knypfjsrkxsp0

$ bx taproot-control 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2 "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig"
c139a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2

$ bx script-encode "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig"
2046d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3ac

$ bx input-sign -t -s default -p "1 [289b1581f43defb5891ce4f3c7a867b18673740753ac5baab13d342a5a640a65]:100000" 4fc6ae5c33415fd18790365b8ef664010d8b0291d6cc316f0f25d06144917dc7 "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig" <tx>

$ bx input-set -w "[<signature>] [2046d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3ac] [c139a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2]" "" <tx>
```

## 6. Messaging

| Command | Description |
| ------- | ----------- |
| `message-sign` | Create a message signature. |
| `message-validate` | Validate a message signature. |

## 7. Online

An online command queries the `bs` native interface
([Native](../interfaces/native)) and prints its JSON response, which the
property commands read. The servers are those of `server.url`, tried in
order, or the URL given on the command line
([BX Settings](../configuration/bx#3-settings)).

```
$ bx fetch-height
978482

$ bx fetch-header --height 0 | bx get-timestamp
1231006505
```

| Command | Description |
| ------- | ----------- |
| `fetch-balance` | Get the balance in satoshi of a payment address. Requires a Libbitcoin server connection. |
| `fetch-block` | Get the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-block-hashes` | Get the transaction hashes of the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-block-height` | Get the block height from the specified hash. Requires a Libbitcoin server connection. |
| `fetch-block-tx` | Get the transaction at the specified position of the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-configuration` | Get the configuration of the server. Requires a Libbitcoin server connection. |
| `fetch-fees` | Get the fee estimates and fee histogram of the transaction pool. Requires a Libbitcoin server connection. |
| `fetch-filter` | Get the compact filter of the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-filter-hash` | Get the compact filter hash of the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-filter-header` | Get the compact filter header of the block from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-header` | Get the block header from the specified hash or height. Height is ignored if both are specified. Requires a Libbitcoin server connection. |
| `fetch-height` | Get the last block height. Requires a Libbitcoin server connection. |
| `fetch-history` | Get list of output points, values, and spends for a payment key. Requires a Libbitcoin server connection. |
| `fetch-pool` | Get the hashes of the unconfirmed transactions of the transaction pool. Requires a Libbitcoin server connection. |
| `fetch-spend` | Get the input point that spends the output, from the confirmed chain. Requires a Libbitcoin server connection. |
| `fetch-spenders` | Get the input points of all known transactions that spend the output, confirmed or not. Requires a Libbitcoin server connection. |
| `fetch-template` | Get the block template for the specified height. Requires a Libbitcoin server connection. |
| `fetch-top` | Get the checkpoint and header of the top of the confirmed or candidate chain. Requires a Libbitcoin server connection. |
| `fetch-tops` | Get the checkpoints and headers of the tops of the confirmed and candidate chains. Requires a Libbitcoin server connection. |
| `fetch-tx` | Get a transaction by its hash. Requires a Libbitcoin server connection. |
| `fetch-tx-index` | Get the block height and index of a transaction. Requires a Libbitcoin server connection. |
| `fetch-utxo` | Get enough unspent transaction outputs from a payment address to pay a number of satoshi. Requires a Libbitcoin server connection. |
| `send-tx` | Broadcast a transaction to the Bitcoin network via a Libbitcoin server. |
| `subscribe-block` | Watch the network for all blocks. Requires a Libbitcoin server connection. |
| `subscribe-template` | Watch the server for new block templates, writing the height of each. Requires a Libbitcoin server connection. |
| `subscribe-top` | Watch the server for changes to the tops of the confirmed and candidate chains. Requires a Libbitcoin server connection. |
| `subscribe-tx` | Watch the network for all transactions. Requires a Libbitcoin server connection. |
| `validate-tx` | Determine if a transaction is valid for submission to the blockchain. Requires a Libbitcoin server connection. |
| `watch-key` | Watch the network for transactions in which a payment key participates. Requires a Libbitcoin server connection. |
| `watch-tx` | Watch the network for a transaction by hash. Requires a Libbitcoin server connection. |

## 8. Properties

A property command reads a JSON object from its argument or standard
input, as printed by the online and decoding commands, and prints one of
its properties.

| Command | Description |
| ------- | ----------- |
| `get-address` | Get the address of a decoded URI. |
| `get-amount` | Get the amount of a decoded URI. |
| `get-bits` | Get the bits of a block header. |
| `get-chain` | Get the chain of a top, confirmed or candidate. |
| `get-checksum` | Get the checksum of a decoded address or checked value. |
| `get-coinbase` | Get the coinbase flag of transaction details. |
| `get-confirmed` | Get the confirmation of header context state or transaction details. |
| `get-count` | Get the transaction count of block details, header context state or fees. |
| `get-estimates` | Get the fee estimates of fees. |
| `get-fee` | Get the fee of transaction details or fees. |
| `get-fees` | Get the fees of block details. |
| `get-hash` | Get the hash of a block header, transaction, point, top, header context or block details. |
| `get-header` | Get the header of a block or top. |
| `get-height` | Get the height of a top, header context, block details or confirmation. |
| `get-histogram` | Get the fee histogram of fees. |
| `get-index` | Get the index of a point. |
| `get-input` | Get an input of a transaction. |
| `get-label` | Get the label of a decoded URI. |
| `get-locktime` | Get the locktime of a transaction. |
| `get-merkle-root` | Get the merkle root of a block header. |
| `get-message` | Get the message of a decoded URI. |
| `get-mtp` | Get the median time past of header context. |
| `get-nonce` | Get the nonce of a block header. |
| `get-output` | Get an output of a transaction. |
| `get-payload` | Get the payload of a decoded address or checked value. |
| `get-point` | Get the previous output point of an input. |
| `get-position` | Get the position of a confirmation. |
| `get-prefix` | Get the prefix of a decoded bech32 address. |
| `get-previous` | Get the previous block hash of a block header. |
| `get-program` | Get the program of a decoded bech32 address. |
| `get-reward` | Get the reward of block details. |
| `get-scheme` | Get the scheme of a decoded URI. |
| `get-script` | Get the script of an input or output. |
| `get-sequence` | Get the sequence of an input. |
| `get-size` | Get the size of header context state. |
| `get-spend` | Get the spend of transaction details. |
| `get-state` | Get the state of header context. |
| `get-subsidy` | Get the subsidy of block details. |
| `get-timestamp` | Get the timestamp of a block header. |
| `get-tx` | Get a transaction of a block. |
| `get-value` | Get the value in satoshi of an output. |
| `get-version` | Get the version of a block header, transaction, decoded address, checked value or bech32 address. |
| `get-weight` | Get the weight of header context state, block details or transaction details. |
| `get-witness` | Get the witness of an input. |

## 9. Encoding

| Command | Description |
| ------- | ----------- |
| `base16-decode` | Convert a Base16 value to binary data. |
| `base16-encode` | Convert binary data to Base16. |
| `base32-decode` | Convert a Base32 value to binary data. |
| `base32-encode` | Convert binary data to Base32. |
| `base58-decode` | Convert a Base58 value to Base16. |
| `base58-encode` | Convert a Base16 value to Base58. |
| `base64-decode` | Convert a Base64 value to binary data. |
| `base64-encode` | Convert binary data to Base64. |
| `bech32-decode` | Validate the checksum of a bech32 witness address and recover its prefix, version and Base16 program. |
| `bech32-encode` | Encode a Base16 witness program with a prefix and version as a bech32 witness address, bech32m for version 1 and above. |
| `checked-decode` | Validate the bitcoin checksum of Base16 data and recover its version and payload. |
| `checked-encode` | Add a version byte and bitcoin checksum to Base16 data. |

## 10. Hash

| Command | Description |
| ------- | ----------- |
| `bitcoin160` | Perform a RIPEMD160 hash of a SHA256 hash of Base16 data. |
| `bitcoin256` | Perform a SHA256 hash of a SHA256 hash of Base16 data and then reverse the byte order. |
| `ripemd160` | Perform a RIPEMD160 hash of Base16 data. |
| `sha160` | Perform a SHA160 (also known as SHA-1) hash of Base16 data. |
| `sha256` | Perform a SHA256 hash of Base16 data. |
| `sha512` | Perform a SHA512 hash of Base16 data. |

## 11. Math

| Command | Description |
| ------- | ----------- |
| `btc-to-satoshi` | Convert BTC to satoshi. |
| `curve-new` | Create a Base85 Curve ZMQ private key for use with a Libbitcoin server from entropy. |
| `curve-public` | Derive a Base85 Curve ZMQ public key for use with a Libbitcoin server. |
| `ec-add` | Calculate the EC function POINT + (SECRET * curve-generator-point). |
| `ec-add-secrets` | Calculate the EC function (SECRET + SECRET) % curve-order. |
| `ec-multiply` | Calculate the EC product (POINT * SECRET). |
| `ec-multiply-secrets` | Calculate the EC function (SECRET * SECRET) % curve-order. |
| `match-address` | Determine whether the provided client filter probabilistically matches the provided payment address. |
| `match-script` | Determine whether the provided client filter probabilistically matches the provided script. |
| `noise-cert` | Create a Base58Check Stratum v2 Noise authority certificate for a server static public key, for use with a Libbitcoin server. |
| `noise-new` | Create a Base58Check Stratum v2 Noise private key from entropy, for a server static key or an authority key. |
| `noise-public` | Derive the Base58Check Stratum v2 Noise public key of a Noise private key, of a server static key or of an authority key for use by Stratum v2 miners. |
| `satoshi-to-btc` | Convert satoshi to BTC. |
| `tls-cert` | Create a self-signed PEM TLS certificate for a P-384 or P-256 private key, for use with a Libbitcoin server. |
| `tls-new` | Create a PEM P-384 or P-256 TLS private key for use with a Libbitcoin server from entropy. |

## 12. Meta

| Command | Description |
| ------- | ----------- |
| `hardware` | Display hardware compatibility. |
| `help` | Get the list of commands. |
| `settings` | Display all configuration settings. |
| `version` | Display version information. |
