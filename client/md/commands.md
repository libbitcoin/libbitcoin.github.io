# BX Commands

<div class="banner"><strong>Bitcoin Explorer (<code>bx</code>) for version 4 is in development.</strong> Commands may be incomplete or change before release.</div>

Bitcoin Explorer (`bx`) is the libbitcoin command line client. Its
commands work offline, on keys, addresses, transactions, scripts and
encodings, and online, querying a libbitcoin server. It is built on
libbitcoin-explorer, which depends on libbitcoin-system and
libbitcoin-network (see
[Developers](../developers/index)).

Each command is run as `bx <command>`, with `bx <command> --help`
describing its arguments. Every command takes `-n` (`--network`), one of
`mainnet`, `testnet3`, `testnet4`, `regtest`, `signet` or `testnet5`,
whose prefixes, versions and forks are then the defaults of its options,
such as `-x` (`--prefix`) for a witness address
([BX Settings](../configuration/bx)). Commands read their main argument from the
command line or from standard input, so they can be piped together. For
example, the key at BIP32 path `m/0'/1` of a seed, and its legacy and
segwit addresses:

```
$ bx hd-new 000102030405060708090a0b0c0d0e0f | bx hd-private --hard --index 0 | bx hd-private --index 1 | bx hd-to-ec | bx ec-to-public
03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c

$ bx ec-to-address 03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c
1JQheacLPdM5ySCkrZkV66G2ApAXe1mqLj

$ bx ec-to-witness 03501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c
bc1qhm6697d9d2224vfyt8mj4kw03ncec7a7fdafvt
```

## 1. Commands

197 commands, by category:

| Category | Commands |
| -------- | -------- |
| [Wallet](#2-wallet) | 50 |
| [Key encryption](#3-key-encryption) | 9 |
| [Stealth](#4-stealth) | 3 |
| [Silent payment](#5-silent-payment) | 8 |
| [Transaction](#6-transaction) | 13 |
| [Messaging](#7-messaging) | 2 |
| [Online](#8-online) | 30 |
| [Properties](#9-properties) | 44 |
| [Encoding](#10-encoding) | 12 |
| [Hash](#11-hash) | 6 |
| [Math](#12-math) | 16 |
| [Meta](#13-meta) | 4 |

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
| `dsc-accounts` | List the watch-only accounts that a BIP39 or Electrum mnemonic, or a HD (BIP32 or SLIP-132) key, may represent, as JSON with the receive and change descriptors of each. A BIP39 mnemonic yields its BIP44, BIP49, BIP84 and BIP86 accounts, an Electrum mnemonic its own account, a SLIP-132 key its own script type and a BIP32 key each single key script type. Account discovery requires the chain and is not performed. |
| `dsc-decode` | Validate a BIP380 output script descriptor, as JSON with its checksummed expression, checksum and properties, and for a silent payment (BIP392) descriptor its address, scan secret, spend key and scan height. A checksum, if present, must be valid. |
| `dsc-derive` | Derive the output scripts of a BIP380 output script descriptor, as JSON with the index, script and address (if any) of each. A ranged descriptor is derived at each of count indexes, an unranged descriptor once. |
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
| `hd-convert` | Convert a HD (BIP32) key to the SLIP-132 version of an output script type, such as an xpub to a zpub. The key is unchanged apart from its version. |
| `hd-derive` | Derive a HD (BIP32) key along a path, such as m/84'/0'/0'/0/5, from another HD key. The derived key retains the SLIP-132 version of the key. |
| `hd-new` | Create a new HD (BIP32) private key from entropy. |
| `hd-private` | Derive a child HD (BIP32) private key from another HD private key. |
| `hd-public` | Derive a child HD (BIP32) public key from another HD public or private key. |
| `hd-to-account` | Derive the BIP44, BIP49, BIP84 or BIP86 account m/purpose'/coin'/account' of a HD (BIP32) master private key, as JSON with its SLIP-132 public key and its receive and change descriptors. The master key of a BIP39 mnemonic is the hd-new key of its mnemonic-to-seed seed. |
| `hd-to-ec` | Convert a HD (BIP32) public or private key to the equivalent EC public or private key. |
| `hd-to-public` | Derive the HD (BIP32) public key of a HD private key. |
| `mnemonic-decode` | Convert a BIP39 mnemonic to its numeric entropy. |
| `mnemonic-encode` | Convert numeric entropy to its BIP39 mnemonic. |
| `mnemonic-to-seed` | Convert a BIP39 dictionary-based mnemonic to a wallet seed. Entropy cannot be derived from the seed. WARNING: mnemonic should be created from properly generated entropy. |
| `p2mr-address` | Create a BIP360 pay-to-merkle-root address from a script tree merkle root. |
| `p521-new` | Create a new Base16 P-521 secret from entropy, as its leading 521 bits. |
| `p521-public` | Derive the packed P-521 schnorr public key of a secret. |
| `qrcode` | Create a square QRCODE PNG file for text, such as a Bitcoin URI, an address or a key. |
| `script-to-address` | Create a BIP16 pay-to-script-hash address from a script. |
| `script-to-key` | Derive the payments search key of an output script. |
| `script-to-witness` | Create a BIP173 pay-to-witness-script-hash address from a script. |
| `shrincs-public` | Derive the SHRINCS public key of a secret, with the stateful path disabled unless depth is set. |
| `slip39-combine` | Recover a master secret from SLIP39 shares, as Base16. A threshold of shares from each of a threshold of groups is required. |
| `slip39-decode` | Decode the metadata of a SLIP39 share, as JSON. |
| `slip39-split` | Split a master secret into groups of SLIP39 shares, one share per line, in group order. |
| `uri-decode` | Decompose a Bitcoin URI into its parts. |
| `uri-encode` | Compose a Bitcoin URI from specified parts. |
| `wif-to-ec` | Convert a WIF private key to an EC private key. |
| `wif-to-public` | Derive the EC public key from a WIF private key. |
| `witness-to-key` | Derive the payments search key of a witness address. |
| `witness-to-script` | Derive the output script of a witness address, as plain text tokens. |

### Accounts and descriptors

`hd-to-account` derives a BIP44, BIP49, BIP84 or BIP86 account
(`--purpose`, 84 by default) of a master private key, with its SLIP-132
public key and the BIP380 descriptors of its receive and change chains:

```
$ bx hd-new 000102030405060708090a0b0c0d0e0f | bx hd-to-account
{"type":"p2wpkh","key":"zpub6qfp6hKyMTw1jdnUQGr4xihYxp7rQmAPp67pk4YYAcZBdRisqyaqh1Z2N1RVCNtEVW6c4eLuPZctjUx3QVBQEQPFNaR5uvumrzUbGRQ8voQ","path":"m/84h/0h/0h","receive":"wpkh([3442193e/84h/0h/0h]xpub6C1HVMz946r433QEjZGpYYWYcspxXXBPys5PBGkmQboRXE6RLfFiStEkKbWKCZaPgDrzZh9nUEunxuiuy6MNdw23du2Ek7GoKYMJVH8eK5E/0/*)#ve9j2qeg","change":"wpkh([3442193e/84h/0h/0h]xpub6C1HVMz946r433QEjZGpYYWYcspxXXBPys5PBGkmQboRXE6RLfFiStEkKbWKCZaPgDrzZh9nUEunxuiuy6MNdw23du2Ek7GoKYMJVH8eK5E/1/*)#adqnh4fs"}
```

`dsc-derive` gives the scripts and addresses of a descriptor, from
`--index` for `--count` (`-t`) indexes of a ranged one:

```
$ bx dsc-derive -t 2 "wpkh([3442193e/84h/0h/0h]xpub6C1HVMz946r433QEjZGpYYWYcspxXXBPys5PBGkmQboRXE6RLfFiStEkKbWKCZaPgDrzZh9nUEunxuiuy6MNdw23du2Ek7GoKYMJVH8eK5E/0/*)#ve9j2qeg"
[{"index":0,"script":"zero [0f0d117a87e7e06468b90afbdb72c3ef66072da6]","address":"bc1qpux3z758ulsxg69eptaakukraanqwtdxe5yy4c"},{"index":1,"script":"zero [22c6787a1649f46f631fd3b0befcb700fa35f1e7]","address":"bc1qytr8s7skf86x7ccl6wctal9hqrartu085r9mr5"}]
```

`dsc-decode` checks a descriptor and its checksum, and `dsc-accounts`
lists the accounts that a mnemonic or extended key may hold, each with
its descriptors. `hd-derive` derives along a path such as
`m/84'/0'/0'/0/5` (a hardened index marked `'` or `h`), and `hd-convert`
changes the SLIP-132 version of a key, such as an `xpub` to a `zpub`.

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
| `stealth-shared` | Derive the secret shared between an ephemeral key pair and a scan key pair. Provide scan SECRET and ephemeral PUBLIC_KEY, or ephemeral SECRET and scan PUBLIC_KEY. |

## 5. Silent payment

| Command | Description |
| ------- | ----------- |
| `sp-address-decode` | Decode a BIP352 silent payment address, as JSON with its prefix, scan key and spend key. |
| `sp-address-encode` | Encode a silent payment scan key and spend key as a BIP352 silent payment address. A labeled address has a spend key tweaked by its label. |
| `sp-input-hash` | Derive the BIP352 input hash of a transaction, from the outpoints of all of its inputs and the sum of its eligible input public keys. |
| `sp-key-decode` | Decode a BIP392 silent payment scan or spend key, as JSON with its key prefix, scan secret, spend key, spend secret (spend key only) and silent payment address. |
| `sp-label` | Derive the BIP352 spend key tweak of a silent payment label. Adding the tweak to the spend key yields the labeled spend key. |
| `sp-scan-encode` | Encode a silent payment scan secret and spend public key as a BIP392 spscan key, which detects but cannot spend payments. |
| `sp-shared` | Derive the BIP352 output tweak of the secret shared between a transaction and a scan key pair. Provide scan SECRET and prevouts summary PUBLIC_KEY, or input SECRET (times input hash) and scan PUBLIC_KEY. Adding the tweak to the spend key yields the output key. |
| `sp-spend-encode` | Encode silent payment scan and spend secrets as a BIP392 spspend key, which detects and spends payments. |

The silent payment keys and addresses take the prefixes of the network
(`[prefix] silent`, `silent_scan` and `silent_spend`), each changeable by
its option.

A receiver finds the key of an output paid to it from the transaction
alone: the sum of its eligible input public keys, the input hash of its
outpoints and that sum, and their product, the prevouts summary. With the
receiver's scan secret, the summary gives the tweak of its first output,
which added to its spend key is the output key. For the first test vector
of BIP352:

```
$ bx ec-add-points 025a1e61f898173040e20616d43e9f496fba90338a39faa1ed98fcbaeee4dd9be5 03bd85685d03d111699b15d046319febe77f8de5286e9e512703cdee1bf3be3792
032562c1ab2d6bd45d7ca4d78f569999e5333dffd3ac5263924fd00d00dedc4bee

$ bx sp-input-hash -p f4184fc596403b9d638783cf57adfe4c75c605f6356fbc91338530e9831e9e16:0 -p a1075db55d416d3ca199f55b6084e2115b9345e16c5cf302fc80e9d5fbf5d48d:0 032562c1ab2d6bd45d7ca4d78f569999e5333dffd3ac5263924fd00d00dedc4bee
5bfe5321d759e01a2ac9292f0f396ff9c3d8b58d89ccb21a6922e84bb7ad0668

$ bx ec-multiply 032562c1ab2d6bd45d7ca4d78f569999e5333dffd3ac5263924fd00d00dedc4bee 5bfe5321d759e01a2ac9292f0f396ff9c3d8b58d89ccb21a6922e84bb7ad0668
024ac253c216532e961988e2a8ce266a447c894c781e52ef6cee902361db960004

$ bx sp-shared 0f694e068028a717f8af6b9411f9a133dd3565258714cc226594b34db90c1f2c 024ac253c216532e961988e2a8ce266a447c894c781e52ef6cee902361db960004
f438b40179a3c4262de12986c0e6cce0634007cdc79c1dcd3e20b9ebc2e7eef6

$ bx ec-add 025cc9856d6f8375350e123978daac200c260cb5b5ae83106cab90484dcd8fcf36 f438b40179a3c4262de12986c0e6cce0634007cdc79c1dcd3e20b9ebc2e7eef6
033e9fce73d4e77a4809908e3c3a2e54ee147b9312dc5044a193d1fc85de46e3c1
```

A further output paying the receiver is found with `sp-shared --index 1`,
and so on. Adding the tweak to the spend secret with `ec-add-secrets`
gives the secret that spends the output. A sender derives the same tweak
from the sum of its input secrets times the input hash, and the
receiver's scan key. For a labeled address, `sp-label` gives the tweak
that `ec-add` applies to the spend key, and the label 0 is reserved for
change.

## 6. Transaction

| Command | Description |
| ------- | ----------- |
| `input-set` | Assign a script to an existing transaction input. |
| `input-sign` | Create an endorsement for a transaction input. |
| `input-validate` | Validate a transaction input endorsement. |
| `p2mr-control` | Create the BIP360 control block of a script tree leaf, for a pay-to-merkle-root witness. |
| `p521-sign` | Create a P-521 schnorr endorsement for a leaf version 0xc2 script tree leaf of a transaction input. |
| `script-decode` | Decode a script to plain text tokens. |
| `script-encode` | Base16 encode a plain text script. |
| `shrincs-sign` | Create a SHRINCS endorsement for a leaf version 0xc2 script tree leaf of a transaction input, stateless unless depth is set. |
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

$ bx ec-to-taproot 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2 | bx bech32-decode | bx get-program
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

$ bx ec-to-taproot -r 722fa633ac8ea27156b70b6b3372d5e30be4970de56f7d6f725fbbbf053559b3 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2
bc1p9zd3tq058hhmtzguuneu02r8kxr8xaq82wk9h243856z5knypfjsrkxsp0

$ bx taproot-control 0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2 "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig"
c139a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2

$ bx script-encode "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig"
2046d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3ac

$ bx input-sign -t -s default -p "1 [289b1581f43defb5891ce4f3c7a867b18673740753ac5baab13d342a5a640a65]:100000" 4fc6ae5c33415fd18790365b8ef664010d8b0291d6cc316f0f25d06144917dc7 "[46d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3] checksig" <tx>

$ bx input-set -w "[<signature>] [2046d433ebea98424a107f98540bd897452bb1c5f8b6cf5cfaf3b6d449307039c3ac] [c139a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2]" "" <tx>
```

### Pay to merkle root, SHRINCS and P-521

`p2mr-address` encodes a BIP360 pay-to-merkle-root address of a script
tree root, which `taproot-root` calculates, with `--version` for a leaf
of another version:

```
$ bx taproot-root "[501e454bf00751f24b1b489aa925215d66af2234e3891c3b21a52bedb3cd711c] checksig" | bx p2mr-address
bc1z84sl0ksafrr6uttu3nkdm9g7hp77gl5cpaan3sq08flclxuswkqscgmrf8
```

`p2mr-control` makes the control
block of a leaf, with `--path` for each hash of its path in a larger
tree. `shrincs-public` derives the public key of a SHRINCS secret, and
`shrincs-sign` signs a leaf of version `0xc2` of a transaction input
with it, statelessly unless `--depth` is set. A stateful signature takes
the count of signatures the key has made (`--count`), and a count must
never be used twice. `p521-new` creates a P-521 secret, `p521-public`
derives its public key, and `p521-sign` signs a leaf of version `0xc2`
with it. A sign type of `default` omits the `hash_type` byte. These
outputs are spendable only where the `bip360` and `bip_csmux` forks, and
`bip_panic` for SHRINCS or `bip_p521` for P-521, are active
([PANIC](../proposals/panic), [Soft Forks](../configuration/forks)).

## 7. Messaging

| Command | Description |
| ------- | ----------- |
| `message-sign` | Create a message signature. |
| `message-validate` | Validate a message signature. |

## 8. Online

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

## 9. Properties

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

## 10. Encoding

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

## 11. Hash

| Command | Description |
| ------- | ----------- |
| `bitcoin160` | Perform a RIPEMD160 hash of a SHA256 hash of Base16 data. |
| `bitcoin256` | Perform a SHA256 hash of a SHA256 hash of Base16 data and then reverse the byte order. |
| `ripemd160` | Perform a RIPEMD160 hash of Base16 data. |
| `sha160` | Perform a SHA160 (also known as SHA-1) hash of Base16 data. |
| `sha256` | Perform a SHA256 hash of Base16 data. |
| `sha512` | Perform a SHA512 hash of Base16 data. |

## 12. Math

| Command | Description |
| ------- | ----------- |
| `btc-to-satoshi` | Convert BTC to satoshi. |
| `curve-new` | Create a Base85 Curve ZMQ private key for use with a Libbitcoin server from entropy. |
| `curve-public` | Derive a Base85 Curve ZMQ public key for use with a Libbitcoin server. |
| `ec-add` | Calculate the EC function POINT + (SECRET * curve-generator-point). |
| `ec-add-points` | Calculate the EC function POINT + POINT. |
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

## 13. Meta

| Command | Description |
| ------- | ----------- |
| `hardware` | Display hardware compatibility. |
| `help` | Get the list of commands. |
| `settings` | Display all configuration settings. |
| `version` | Display version information. |
