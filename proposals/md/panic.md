```
  BIP: ?
  Layer: Consensus (soft fork)
  Title: Post-AI Newly Integrated Crypto [PANIC]
  Authors: Eric Voskuil <eric@voskuil.org>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-2-Clause
  Version: 0.5.0
  Requires: 9, 340, 341, 342, 360, 363
```

## Abstract

This document specifies the deployment of two consensus proposals as one soft fork: pay to merkle root (P2MR, BIP360) and tapscript leaf version `0xc2` with SHRINCS and P-521 public keys (0xc2). Together they are Hashstone. Each is specified by its own document, and neither specifies activation. This document divides 0xc2 into one rule for the leaf version and one for each key type that it adds, states the dependencies between the rules, and gives the activation parameters.

The working name of this proposal is `bip_panic`, which is also the name of its SHRINCS rule. The working names `bip_csmux` and `bip_p521` stand for the other rules of 0xc2, which has no number. They are replaced by numbers when they are assigned.

## Motivation

A signature scheme that resists a quantum adversary is usable in Bitcoin only when three things are in consensus:

- an output type that cannot be spent by an elliptic curve key alone,
- a way for script to verify a signature of a scheme other than BIP340, and
- the scheme itself.

These are specified in documents by different authors. BIP360 defines the output type and leaves signature schemes to other proposals. 0xc2 defines the script interface, the CHECKSIG multiplexer (CHECKSIGMUX) of leaf version `0xc2`, and binds two schemes to it: SHRINCS (BIP363), and P-521, an elliptic curve scheme with a larger security margin than secp256k1. It leaves its deployment to be determined. A node needs a single statement of what is enforced, in which combination, and from when. That statement is this document.

## Specification

### Referenced proposals

| Proposal | Document | Status |
| -------- | -------- | ------ |
| Pay-to-Merkle-Root (P2MR) | [bip-0360.mediawiki](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki) | Draft, BIP 360 |
| Tapscript Leaf Version 0xc2: SHRINCS & P-521 Keys | [bip-tapscript-c2.md](https://github.com/bitcoin-hashstone/bips/blob/hashstone/bip-tapscript-c2.md) | Draft, not submitted |
| SHRINCS: A Compact Hash-Based Signature Scheme | [bitcoin/bips pull request 2407](https://github.com/bitcoin/bips/pull/2407) | Draft, BIP 363 |
| Schnorr Signatures over P-521 | [bip-p521-schnorr.md](https://github.com/bitcoin-hashstone/bips/blob/hashstone/bip-p521-schnorr.md) | Draft, not submitted |

BIP360 is enforced by `bip360`, and 0xc2 by `bip_csmux`, `bip_panic` and `bip_p521` together. SHRINCS and P-521 Schnorr have no rules of their own: 0xc2 binds them to script, and `bip_panic` and `bip_p521` enforce them there. Where this document and a referenced document differ, the referenced document governs.

### Rules

**`bip360`** enforces witness version 2 outputs with a 32 byte program as pay to merkle root (P2MR). The program is the merkle root of a script tree. There is no key path: the witness is the script arguments, the leaf script and a control block of 1 + 32m bytes. Leaf version `0xc0` is tapscript, as under BIP342. Any other leaf version is unencumbered by this rule.

**`bip_csmux`** enforces leaf version `0xc2` in every output type that carries a script tree, as 0xc2 specifies. The stack element size limit is 6000 bytes. `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and `OP_CHECKSIGADD` select the signature scheme by the size of the public key. A 32 byte key is BIP340, with key version `0x00` and a cost of 50. A key of any other size but zero is an unknown type, satisfied by any non-empty signature at a cost of 50, unless a rule below defines it. A signature is `signature_data`, or `signature_data || hash_type` with a `hash_type` other than zero. The signature message is that of BIP342 with the key version of the key type and the leaf version `0xc2`. Each cost is debited from the BIP342 signature operations budget before the signature is verified.

**`bip_panic`** defines a 48 byte public key in a `0xc2` leaf as SHRINCS. The signature data is a stateless or stateful SHRINCS signature of the signature message, with key version `0x03` and the context `bitcoin/tapscript` (17 ASCII bytes). The cost of a verification is 750 if the first byte of the signature data is 255 (stateless), and 160 otherwise (stateful). Without this rule a 48 byte key is an unknown type.

**`bip_p521`** defines a 66 byte public key in a `0xc2` leaf as P-521. The signature data is the 132 byte P-521 Schnorr signature of the signature message, with key version `0x04`. The cost of a verification is 201. Without this rule a 66 byte key is an unknown type. A 66 byte key in a `0xc0` leaf remains an unknown type under BIP342.

### Dependencies

| Rule | Requires | Reason |
| ---- | -------- | ------ |
| `bip360` | `bip141`, `bip342` | A witness program, and tapscript in its `0xc0` leaves. |
| `bip_csmux` | `bip342` | Tapscript, of which leaf version `0xc2` is a variant. |
| `bip_panic` | `bip_csmux` | Leaf version `0xc2`, of which it defines a key type. |
| `bip_p521` | `bip_csmux` | Leaf version `0xc2`, of which it defines a key type. |

No rule requires `bip360`. `bip_csmux` applies to a leaf of either output type: a `0xc2` leaf is valid in a BIP341 output, and once `bip_panic` or `bip_p521` is active a key of its type is valid there. Such an output remains spendable by its key path, so it gains no resistance to a quantum adversary. Only a P2MR output has no key path, so the rules are deployed together.

A rule whose requirement is not active has no effect.

The four rules together enforce Hashstone, which activates BIP360 and 0xc2 by one deployment. This document adds nothing to either and changes nothing in either.

### Draft values

The values are those that the referenced drafts specify, and change with them.

| Value | Draft | Rule | Assigned by |
| ----- | ----- | ---- | ----------- |
| P2MR witness version | 2 | `bip360` | BIP360 |
| Multiplexed leaf version | `0xc2` | `bip_csmux` | 0xc2 |
| Stack element size limit | 6000 bytes | `bip_csmux` | 0xc2 |
| BIP340 public key size | 32 bytes | `bip_csmux` | 0xc2 |
| BIP340 key version | `0x00` | `bip_csmux` | 0xc2 |
| BIP340 verification cost | 50 | `bip_csmux` | 0xc2 |
| SHRINCS public key size | 48 bytes | `bip_panic` | 0xc2 |
| SHRINCS key version | `0x03` | `bip_panic` | 0xc2 |
| SHRINCS context | `bitcoin/tapscript` | `bip_panic` | 0xc2 |
| SHRINCS verification cost | 160 stateful, 750 stateless | `bip_panic` | 0xc2 |
| P-521 public key size | 66 bytes | `bip_p521` | 0xc2 |
| P-521 key version | `0x04` | `bip_p521` | 0xc2 |
| P-521 verification cost | 201 | `bip_p521` | 0xc2 |

### Activation

The four rules are the rule group of one BIP9 deployment, and activate together.

| Parameter | testnet5 | mainnet |
| --------- | -------- | ------- |
| Name | `panic` | `panic` |
| Bit | 4 | 4 |
| Rules | All four | All four |
| Period | 2016 blocks | 2016 blocks |
| Threshold | 1512 blocks (75%) | 1815 blocks (90%) |
| Start time | 1803859200 (2027-03-01 00:00:00 UTC) | 1814400000 (2027-07-01 00:00:00 UTC) |
| Timeout | 1811808000 (2027-06-01 00:00:00 UTC) | 1822348800 (2027-10-01 00:00:00 UTC) |
| Minimum activation height | 0 | 1032192 |

All parameters are provisional. Each network is deployed by Speedy Trial: version bits as modified by the Deployment section of BIP341. The thresholds are those of BIP341, of testnet3 for testnet5 and of mainnet for mainnet. testnet5 has no minimum, as testnet3 has none in BIP341, so it activates at the period that follows lock in. The mainnet height is the first period boundary expected after 2027-12-01.

No parameters are proposed for testnet3 or testnet4, so the deployment is not signaled there and none of the rules is active. On regtest the deployment is always active.

## Rationale

**One rule for each change to script.** BIP360 and 0xc2 each change script validation, and each can be reviewed, revised and numbered apart from the other. Within 0xc2 the leaf version and each key type are separate rules, so a scheme can be withheld, leaving its key size an unknown type, without changing the leaf version or the other scheme. SHRINCS and P-521 Schnorr change no validation until they are bound to script, so they have no rules apart from their key types. BIP341 and BIP342 were deployed this way, as two rules of one deployment.

**One deployment.** No rule serves its purpose alone. P2MR without a post-quantum scheme adds no post-quantum spend path. Leaf version `0xc2` without a scheme rule verifies only BIP340. SHRINCS and P-521 keys cannot be reached from script without leaf version `0xc2`.

**Schemes in any `0xc2` leaf.** A SHRINCS or P-521 key is valid in a `0xc2` leaf of a BIP341 output as well as of a P2MR output, as BIP341 recommends that a leaf version be shared by witness versions. A scheme limited to P2MR would make verification depend on the output type, and would leave the key either an unknown type in a BIP341 leaf, where any signature satisfies it, or invalid there by a rule that no referenced document has. That a BIP341 output is spendable by its key path is the exposure of the output, not of the scheme.

**A leaf version.** Tapscript provides two upgrade mechanisms, an undefined leaf version and an `OP_SUCCESS` opcode. An unknown public key type of BIP342 can add P-521 in a `0xc0` leaf, but not SHRINCS: its signatures exceed the stack element limit of 520 bytes, which only an `OP_SUCCESS` opcode can lift, so SHRINCS in `0xc0` needs its own opcodes and a limit scoped by a scan of the script for them. A leaf version that tapscript leaves undefined is unencumbered, so defining `0xc2` only restricts. It raises the limit for the whole leaf, and verifies every scheme by the existing signature opcodes. The signature message commits to the leaf version and the leaf script.

**One leaf version for each key type.** P-521 is defined only in a `0xc2` leaf, so a wallet has one place for each key type, and `0xc0` is unchanged. In a `0xc2` leaf P-521, SHRINCS and BIP340 keys share a script under the same opcodes.

**The key size names the scheme.** In a `0xc2` leaf one set of opcodes verifies every scheme, and the size of each key selects its scheme, so one script form, `[key] OP_CHECKSIG`, serves any combination of schemes. Selection by size is the mechanism of the unknown public key type of BIP342, and adds no byte to a key. CHECKSIGMUX selects by a flag byte before every key, which costs a byte per key and gives a 32 byte key a second encoding. A size identifies only one scheme: another with keys of a size already taken is given a different size, as by a prefix byte, which the unknown key type permits.

**Extension by key size.** A further scheme in a `0xc2` leaf spends a key size, as an unknown type that a later rule defines. It spends no leaf version and no opcode, and the stack element limit of the leaf version applies to it.

**The mechanism of Waystone.** Waystone proposes a prefix byte on a public key that selects its scheme, verified by the BIP342 signature opcodes. In a `0xc2` leaf a prefixed key is an unknown type of its own size, so a prefixed scheme can be added by a later rule, without a new leaf version or opcode. A move to Waystone requires agreement on a table of prefixes and a hybrid construction, not a new mechanism.

**An optional `hash_type`.** As in BIP342, a signature without a `hash_type` byte means `SIGHASH_DEFAULT`, and an explicit zero is invalid. This is unambiguous for every scheme, because the key size, and for SHRINCS the first byte of the signature, fix the size of the signature data.

## Backward Compatibility

The rules together are a soft fork. Witness version 2 programs and leaf version `0xc2` are unencumbered before activation, so a node that does not enforce a rule accepts every block that one enforcing it accepts.

## Reference Implementation

Libbitcoin. The Bitcoin Core implementation of 0xc2 is [hashstone-c2-p521](https://github.com/bitcoin-hashstone/bitcoin/tree/hashstone-c2-p521).

| Repository | Contents | Pull requests |
| ---------- | -------- | ------------- |
| `libbitcoin-system` | The rules, the deployment, SHRINCS verification, stateless and stateful SHRINCS signing, and P-521 Schnorr verification and signing. | [#2237](https://github.com/libbitcoin/libbitcoin-system/pull/2237), [#2241](https://github.com/libbitcoin/libbitcoin-system/pull/2241), [#2278](https://github.com/libbitcoin/libbitcoin-system/pull/2278), [#2284](https://github.com/libbitcoin/libbitcoin-system/pull/2284) |
| `libbitcoin-database` | The rules and the deployment in the store, changeable without a resync. | [#1145](https://github.com/libbitcoin/libbitcoin-database/pull/1145), [#1173](https://github.com/libbitcoin/libbitcoin-database/pull/1173), [#1175](https://github.com/libbitcoin/libbitcoin-database/pull/1175) |
| `libbitcoin-node` | Validation of blocks under the rules. | [#1330](https://github.com/libbitcoin/libbitcoin-node/pull/1330), [#1379](https://github.com/libbitcoin/libbitcoin-node/pull/1379), [#1380](https://github.com/libbitcoin/libbitcoin-node/pull/1380) |
| `libbitcoin-server` | The `[forks]` and `[bitcoin]` settings, and the deployment in the mining and query interfaces. | [#1347](https://github.com/libbitcoin/libbitcoin-server/pull/1347), [#1497](https://github.com/libbitcoin/libbitcoin-server/pull/1497), [#1502](https://github.com/libbitcoin/libbitcoin-server/pull/1502) |
| `libbitcoin-explorer` | `bx` commands for P2MR addresses and control blocks, SHRINCS public keys, stateless and stateful SHRINCS signatures, and P-521 keys and Schnorr signatures, for a leaf of version `0xc2`. | [#854](https://github.com/libbitcoin/libbitcoin-explorer/pull/854), [#867](https://github.com/libbitcoin/libbitcoin-explorer/pull/867), [#869](https://github.com/libbitcoin/libbitcoin-explorer/pull/869) |

## References

- [BIP9](https://github.com/bitcoin/bips/blob/master/bip-0009.mediawiki): Version bits with timeout and delay.
- [BIP340](https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki): Schnorr Signatures for secp256k1.
- [BIP341](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki): Taproot: SegWit version 1 spending rules.
- [BIP342](https://github.com/bitcoin/bips/blob/master/bip-0342.mediawiki): Validation of Taproot Scripts.
- [BIP360](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki): Pay-to-Merkle-Root (P2MR).
- [BIP363](https://github.com/bitcoin/bips/pull/2407): SHRINCS: A Compact Hash-Based Signature Scheme.
- [0xc2](https://github.com/bitcoin-hashstone/bips/blob/hashstone/bip-tapscript-c2.md): Tapscript Leaf Version 0xc2: SHRINCS & P-521 Keys.
- [CHECKSIGMUX](https://github.com/pqc-workgroup/CHECKSIGMUX/blob/main/leaf-version-0xc2.mediawiki): CHECKSIG Multiplexer, multiple signature schemes via a public key flag byte.
- [Hashstone](https://hashstone.org/): BIP360 and 0xc2.
- [P521 Schnorr](https://github.com/bitcoin-hashstone/bips/blob/hashstone/bip-p521-schnorr.md): Schnorr Signatures over P-521.

## Copyright

This BIP is licensed under the BSD 2-clause license.
