```
  BIP: ?
  Layer: Consensus (soft fork)
  Title: Post-AI Newly Integrated Crypto [PANIC]
  Authors: Eric Voskuil <eric@voskuil.org>
  Status: Draft
  Type: Specification
  Assigned: ?
  License: BSD-2-Clause
  Version: 0.3.1
  Requires: 9, 340, 341, 342, 360
```

## Abstract

This document specifies the deployment of three consensus proposals as one soft fork: pay to merkle root (P2MR, BIP360), the CHECKSIG multiplexer (CHECKSIGMUX) and the SHRINCS signature scheme (SHRINCS). Each is specified by its own document. None of them specifies activation, or how it combines with the others. This document names the rule that BIP360 and CHECKSIGMUX each contribute, adds the rule that makes SHRINCS a CHECKSIGMUX scheme, states the dependencies between the rules, and gives the activation parameters.

The working name of this proposal, and of its rule, is `bip_panic`. The working name `bip_csmux` stands for CHECKSIGMUX, which has no number. It is replaced by its number when one is assigned.

## Motivation

A signature scheme that resists a quantum adversary is usable in Bitcoin only when three things are in consensus:

- an output type that cannot be spent by an elliptic curve key alone,
- a way for script to verify a signature of a scheme other than BIP340, and
- the scheme itself.

These are specified in three documents by different authors, and each is written to stand alone. BIP360 defines the output type and leaves signature schemes to other proposals. CHECKSIGMUX defines the script interface and assigns no post-quantum scheme. SHRINCS defines a scheme and is agnostic to how it is deployed. A node needs a single statement of what is enforced, in which combination, and from when. That statement is this document.

## Specification

### Referenced proposals

| Proposal | Document | Status |
| -------- | -------- | ------ |
| Pay-to-Merkle-Root (P2MR) | [bip-0360.mediawiki](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki) | Draft, BIP 360 |
| CHECKSIG Multiplexer | [leaf-version-0xc2.mediawiki](https://github.com/pqc-workgroup/CHECKSIGMUX/blob/main/leaf-version-0xc2.mediawiki) | Draft 0.0.1, not submitted |
| Multi-Scheme Flag 0x02, BIP 340 Schnorr | [schnorr-bip340.mediawiki](https://github.com/pqc-workgroup/CHECKSIGMUX/blob/main/schnorr-bip340.mediawiki) | Draft, not submitted |
| SHRINCS: A Compact Hash-Based Signature Scheme | [bitcoin/bips pull request 2407](https://github.com/bitcoin/bips/pull/2407) | Draft 0.2.0, no number |

BIP360 is enforced by `bip360`, and the two CHECKSIGMUX documents by `bip_csmux`. SHRINCS has no rule of its own: `bip_panic`, specified here, binds it to CHECKSIGMUX and enforces it there. Where this document and a referenced document differ, the referenced document governs.

### Rules

**`bip360`** enforces witness version 2 outputs with a 32 byte program as pay to merkle root (P2MR). The program is the merkle root of a script tree. There is no key path: the witness is the script arguments, the leaf script and a control block of 1 + 32m bytes. Leaf version `0xc0` is tapscript, as under BIP342. Any other leaf version is unencumbered by this rule.

**`bip_csmux`** enforces leaf version `0xc2` in every output type that carries a script tree. `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and `OP_CHECKSIGADD` take a public key of the form `flag || pubkey_data`, and the flag selects the signature scheme. A signature is `signature_data || hash_type`, and `hash_type` zero is invalid. The signature message is that of BIP342 with the key version set to the flag. The stack element size limit is 6000 bytes. Each scheme states the cost of a verification, debited from the BIP342 signature operations budget. A key with a reserved flag is satisfied by any non-empty signature. Flag `0x02` is BIP340, with a 32 byte public key, 64 bytes of signature data (a 65 byte signature with its `hash_type`) and a cost of 50, as its own document specifies. Where the flag `0x02` document differs, CHECKSIGMUX governs.

**`bip_panic`** defines CHECKSIGMUX flag `0x03` as SHRINCS. The public key data is the 48 byte SHRINCS public key, and the signature data is a stateless or stateful SHRINCS signature of the signature message with the context `bitcoin/tapscript` (17 ASCII bytes). A signature with any other context is invalid. The cost of a verification is 750 if the first byte of the signature data is 255 (stateless), and 75 otherwise (stateful). Without this rule the flag is reserved.

### Dependencies

| Rule | Requires | Reason |
| ---- | -------- | ------ |
| `bip360` | `bip141`, `bip342` | A witness program, and tapscript in its `0xc0` leaves. |
| `bip_csmux` | `bip342` | Tapscript, of which leaf version `0xc2` is a variant. |
| `bip_panic` | `bip_csmux` | A CHECKSIGMUX flag. |

No rule requires `bip360`. `bip_csmux` applies to a leaf of either output type: a `0xc2` leaf is valid in a BIP341 output, and once `bip_panic` is active a SHRINCS key is valid there. Such an output remains spendable by its key path, so it gains no resistance to a quantum adversary. Only a P2MR output has no key path, so the rules are deployed together.

A rule whose requirement is not active has no effect.

This deployment is a strict superset of the deployment of BIP360 proposed with CHECKSHRINCS, excluding CHECKSIGMUX. The P2MR output type is the same, and this document adds nothing to BIP360 and changes nothing in it. The SHRINCS constants of `bip_panic` are aligned with CHECKSHRINCS. The two differ only in `hash_type`, which CHECKSIGMUX requires and CHECKSHRINCS allows to be omitted. Both limit a stack element to 6000 bytes, CHECKSIGMUX in every `0xc2` leaf and CHECKSHRINCS in a `0xc0` script that contains its opcodes.

### Draft values

The first five values are those that the referenced drafts specify, and change with them. The last three are assigned by this document, as by CHECKSHRINCS.

| Value | Draft | Rule | Assigned by |
| ----- | ----- | ---- | ----------- |
| P2MR witness version | 2 | `bip360` | BIP360 |
| Multiplexed leaf version | `0xc2` | `bip_csmux` | CHECKSIGMUX |
| Stack element size limit | 6000 bytes | `bip_csmux` | CHECKSIGMUX |
| BIP340 flag | `0x02` | `bip_csmux` | CHECKSIGMUX, flag 0x02 |
| BIP340 verification cost | 50 | `bip_csmux` | CHECKSIGMUX, flag 0x02 |
| SHRINCS flag | `0x03` | `bip_panic` | This document, CHECKSHRINCS |
| SHRINCS context | `bitcoin/tapscript` | `bip_panic` | This document, CHECKSHRINCS |
| SHRINCS verification cost | 75 stateful, 750 stateless | `bip_panic` | This document, CHECKSHRINCS |

Neither CHECKSIGMUX nor SHRINCS assigns the SHRINCS flag, context or cost, so the rule of this document does. The flag is the first that follows BIP340. The costs are 1.5 and 15 times that of BIP340, the baseline that CHECKSIGMUX gives for scaling the cost of a scheme, from measured verification time. The flag, context and costs are those of CHECKSHRINCS, where the flag is the key version.

### Activation

The three rules are the rule group of one BIP9 deployment, and activate together.

| Parameter | testnet5 | mainnet |
| --------- | -------- | ------- |
| Name | `panic` | `panic` |
| Bit | 4 | 4 |
| Rules | All three | All three |
| Period | 2016 blocks | 2016 blocks |
| Threshold | 1512 blocks (75%) | 1815 blocks (90%) |
| Start time | 1803859200 (2027-03-01 00:00:00 UTC) | 1814400000 (2027-07-01 00:00:00 UTC) |
| Timeout | 1811808000 (2027-06-01 00:00:00 UTC) | 1822348800 (2027-10-01 00:00:00 UTC) |
| Minimum activation height | 0 | 1032192 |

All parameters are provisional. Each network is deployed by Speedy Trial: version bits as modified by the Deployment section of BIP341. The thresholds are those of BIP341, of testnet3 for testnet5 and of mainnet for mainnet. testnet5 has no minimum, as testnet3 has none in BIP341, so it activates at the period that follows lock in. The mainnet height is the first period boundary expected after 2027-12-01.

No parameters are proposed for testnet3 or testnet4, so the deployment is not signaled there and none of the rules is active. On regtest the deployment is always active.

## Rationale

**One rule for each change to script.** BIP360 and CHECKSIGMUX each change script validation, and each can be reviewed, revised and numbered apart from the other. SHRINCS changes no validation until it is bound to script, so it has no rule apart from its binding. BIP341 and BIP342 were deployed this way, as two rules of one deployment.

**One deployment.** No rule serves its purpose alone. P2MR without a post-quantum scheme adds no post-quantum spend path. CHECKSIGMUX without a post-quantum scheme verifies only BIP340. SHRINCS without a CHECKSIGMUX flag cannot be reached from script.

**A rule for the binding.** CHECKSIGMUX leaves each scheme to assign its own flag and cost, and SHRINCS is agnostic to its deployment, so neither document can state them. They are consensus values, so the document that states them is a rule, and that rule enforces the scheme where it binds it.

**SHRINCS in any `0xc2` leaf.** A SHRINCS key is valid in a `0xc2` leaf of a BIP341 output as well as of a P2MR output, as CHECKSIGMUX selects a scheme by the flag of the key alone. A scheme limited to P2MR would make verification depend on the output type, and would leave the flag either reserved in a BIP341 leaf, where any signature satisfies it, or invalid there by a rule that no referenced document has. That a BIP341 output is spendable by its key path is the exposure of the output, not of the scheme.

**The constants of CHECKSHRINCS.** CHECKSHRINCS binds SHRINCS to tapscript by new opcodes rather than by a CHECKSIGMUX flag. Its key version, context and costs are not determined by that choice, so this document adopts them. The two bindings then verify the same signature scheme, with the same key version, context and costs, over the BIP342 signature message of their own leaf.

**Two leaf versions.** Tapscript provides two upgrade mechanisms, an undefined leaf version and an `OP_SUCCESS` opcode, and each binding uses one. CHECKSIGMUX changes how the existing signature opcodes read their operands: a flag on the key, a nonzero `hash_type` and a stack element limit of 6000 bytes. In a `0xc0` leaf that would change the meaning of valid scripts, and the larger limit would make valid some spends that are invalid, which is a hard fork. A leaf version that tapscript leaves undefined is unencumbered, so defining `0xc2` only restricts. Further schemes are then flags of the same leaf version, verified by the same opcodes. CHECKSHRINCS remains in `0xc0` by defining `OP_SUCCESS210` to `OP_SUCCESS212`. A tapscript that contains an `OP_SUCCESS` opcode is valid unconditionally, so giving those opcodes meaning only restricts, and raising the stack element limit to 6000 bytes in such a script relaxes nothing that was enforced. CHECKSIGMUX spends one leaf version for all schemes. CHECKSHRINCS spends no leaf version, but spends `OP_SUCCESS` opcodes for each scheme, and scopes its limit by a scan of the script for them. The signature message commits to the leaf version and the leaf script, so the two bindings sign different messages.

**An explicit `hash_type` for BIP340.** The documents of `bip_csmux` differ. CHECKSIGMUX requires every signature to be `signature_data || hash_type` and excludes `hash_type` zero. Its companion for flag `0x02` also accepts a signature of 64 bytes, with `hash_type` taken as zero. An element of 64 bytes cannot be both: under CHECKSIGMUX it is 63 bytes of signature data and a `hash_type`. This deployment follows CHECKSIGMUX. A BIP340 signature is 65 bytes, and one of 64 bytes is invalid. The opcode parses the signature for every scheme, so a scheme cannot restore a form that the opcode excludes, and CHECKSIGMUX makes the byte mandatory so that one parse serves all schemes. A signer uses `SIGHASH_ALL` in place of the default, at a cost of one byte.

## Backward Compatibility

The rules together are a soft fork. Witness version 2 programs and leaf version `0xc2` are unencumbered before activation, so a node that does not enforce a rule accepts every block that one enforcing it accepts.

## Reference Implementation

Libbitcoin. The deployment of CHECKSHRINCS, as `bip_hashcover`, is implemented alongside it.

| Repository | Contents | PANIC | Hashcover |
| ---------- | -------- | ----- | --------- |
| `libbitcoin-system` | The three rules, the deployment, SHRINCS verification, and stateless and stateful SHRINCS signing. | [#2237](https://github.com/libbitcoin/libbitcoin-system/pull/2237), [#2241](https://github.com/libbitcoin/libbitcoin-system/pull/2241) | [#2242](https://github.com/libbitcoin/libbitcoin-system/pull/2242) |
| `libbitcoin-database` | The rules and the deployment in the store, changeable without a resync. | [#1145](https://github.com/libbitcoin/libbitcoin-database/pull/1145) | [#1146](https://github.com/libbitcoin/libbitcoin-database/pull/1146) |
| `libbitcoin-node` | Validation of blocks under the rules. | [#1330](https://github.com/libbitcoin/libbitcoin-node/pull/1330) | [#1331](https://github.com/libbitcoin/libbitcoin-node/pull/1331) |
| `libbitcoin-server` | The `[forks]` and `[bitcoin]` settings, and the deployment in the mining and query interfaces. | [#1347](https://github.com/libbitcoin/libbitcoin-server/pull/1347) | [#1348](https://github.com/libbitcoin/libbitcoin-server/pull/1348) |
| `libbitcoin-explorer` | `bx` commands for P2MR addresses and control blocks, SHRINCS public keys, and stateless and stateful SHRINCS signatures for a leaf of version `0xc2`. | [#854](https://github.com/libbitcoin/libbitcoin-explorer/pull/854) | [#855](https://github.com/libbitcoin/libbitcoin-explorer/pull/855) |

## References

- [BIP9](https://github.com/bitcoin/bips/blob/master/bip-0009.mediawiki): Version bits with timeout and delay.
- [BIP340](https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki): Schnorr Signatures for secp256k1.
- [BIP341](https://github.com/bitcoin/bips/blob/master/bip-0341.mediawiki): Taproot: SegWit version 1 spending rules.
- [BIP342](https://github.com/bitcoin/bips/blob/master/bip-0342.mediawiki): Validation of Taproot Scripts.
- [BIP360](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki): Pay-to-Merkle-Root (P2MR).
- [CHECKSHRINCS](https://github.com/bitcoin-hashcover/bips/blob/p2mr-checkshrincs/bip-checkshrincs.md): OP_CHECKSHRINCS: SHRINCS Signatures in Tapscript.
- [CHECKSIGMUX](https://github.com/pqc-workgroup/CHECKSIGMUX/blob/main/leaf-version-0xc2.mediawiki): CHECKSIG Multiplexer, multiple signature schemes via a public key flag byte.
- [CHECKSIGMUX flag 0x02](https://github.com/pqc-workgroup/CHECKSIGMUX/blob/main/schnorr-bip340.mediawiki): Multi-Scheme Flag 0x02, BIP 340 Schnorr.
- [SHRINCS](https://github.com/bitcoin/bips/pull/2407): A Compact Hash-Based Signature Scheme.

## Copyright

This BIP is licensed under the BSD 2-clause license.
