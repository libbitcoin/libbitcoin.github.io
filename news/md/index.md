# News

## 2026-12-22: PANIC and Hashstone unified

PANIC and [Hashstone](https://hashstone.org/) now specify the same rules,
drafted as
[Tapscript Leaf Version 0xc2: SHRINCS & P-521 Keys](https://github.com/bitcoin-hashstone/bips/blob/hashstone/bip-tapscript-c2.md).
Hashstone adopts leaf version `0xc2`, and with it the CHECKSIG multiplexer
(CHECKSIGMUX) of PANIC, and drops SHRINCS in tapscript (leaf version
`0xc0`), with its three `OP_CHECKSHRINCS` opcodes and the Hashcover
configuration. PANIC drops the scheme flag byte that prefixed a public
key, and types a key by its size, as Hashstone did for P-521. Bitcoin
Server (`bs`) and Bitcoin Explorer (`bx`) implement the unified rules.
[Post-AI Newly Integrated Crypto [PANIC]](../proposals/panic), version
0.5.0, now deploys Hashstone, dividing it into one rule for the leaf
version and one for each key type.

- **Leaf version `0xc2`.** Stack elements of up to 6000 bytes.
  `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and `OP_CHECKSIGADD` verify a key by
  its size: 32 bytes is BIP340, 48 bytes is SHRINCS and 66 bytes is
  P-521. A key of any other size is an unknown type, as in tapscript.
- **No new opcodes.** A leaf script is `[key] OP_CHECKSIG` for every
  scheme, and combines schemes as under taproot.
- **Optional `hash_type`.** A signature of each scheme may omit the
  `hash_type` byte for the default; an explicit `0x00` fails. A P-521
  signature is 132 or 133 bytes.
- **SHRINCS.** The stateful leaf index is 32 bits, per
  [BIP363](https://github.com/bitcoin/bips/pull/2407), so a balanced
  tree is at most 32 deep and a stateful signature is 548 to 4,615
  bytes (stateless 5,777). A stateful signature costs 160 against the signature operation budget (was 75),
  stateless 750 and P-521 201.

P-521 is no longer defined in leaf version `0xc0`, where a 66 byte key
is again an unknown type.

### Configuration

Each rule is a `[forks]` setting, off by default on every network:

| Setting | Rule |
| ------- | ---- |
| `bip360` | Pay to merkle root (P2MR, BIP360). |
| `bip_csmux` | Leaf version `0xc2`, public keys typed by size. |
| `bip_panic` | SHRINCS public keys in leaf version `0xc2`. |
| `bip_p521` | P-521 public keys in leaf version `0xc2`. |

`bip_panic` and `bip_p521` each require `bip_csmux`; all four configure
PANIC and Hashstone. `bip_hashcover` is removed. The rules are deployed
by version bits on bit 4, set by the `[bitcoin] bip9_bit4_*` settings.
`bx shrincs-sign` and `bx p521-sign` sign for leaf version `0xc2` only.

## 2026-12-20: P-521 by PANIC or Hashstone

Bitcoin Server (`bs`) and Bitcoin Explorer (`bx`) support two ways to put
P-521 Schnorr signatures in script alongside SHRINCS: PANIC (`bip_panic`)
and [Hashstone](https://hashstone.org/). They share one implementation of
pay to merkle root (P2MR, BIP360), of SHRINCS, and of P-521 public keys in
tapscript (`bip_p521`, the rule of the
[P521](https://github.com/rbitcoin-org/bips/blob/p521-tapscript/bip-p521-tapscript.md)
draft). Hashstone adds P-521 to the SHRINCS-only Hashcover configuration.
PANIC adds the CHECKSIG multiplexer (CHECKSIGMUX) fork, and in return
needs no new opcodes and integrates more simply with taproot. An operator
chooses either by configuration.

- **PANIC.** [Post-AI Newly Integrated Crypto [PANIC]](../proposals/panic),
  version 0.4.0, makes P-521 a scheme of the CHECKSIG multiplexer
  (CHECKSIGMUX), under leaf version `0xc2`, alongside SHRINCS:
  `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and `OP_CHECKSIGADD` verify a P-521
  signature for a key with flag `0x04`, and a SHRINCS signature for a
  key with flag `0x03`.
- **Hashstone.** P521 with
  [OP_CHECKSHRINCS](https://github.com/bitcoin-hashcover/bips/blob/p2mr-checkshrincs/bip-checkshrincs.md),
  in tapscript (leaf version `0xc0`): `OP_CHECKSIG`, `OP_CHECKSIGVERIFY`
  and `OP_CHECKSIGADD` verify a P-521 signature for a key of 66 bytes,
  and `OP_CHECKSHRINCS`, `OP_CHECKSHRINCSVERIFY` and
  `OP_CHECKSHRINCSADD` verify a SHRINCS signature.
- **Hashcover.** OP_CHECKSHRINCS without P521 is configured alone or in
  combination with PANIC
  ([SHRINCS by PANIC or Hashcover](#2026-12-11-shrincs-by-panic-or-hashcover)).

PANIC and Hashstone verify P-521 with the same key version (`0x04`),
signature data (132 bytes) and cost (201), over the BIP342 signature
message of their own leaf. In a `0xc0` leaf a signature is 132 bytes
(implicit `SIGHASH_DEFAULT`) or 133 with an explicit `hash_type`; in a
`0xc2` leaf CHECKSIGMUX requires the byte, so it is always 133.

### Trade-off

PANIC adds a rule, CHECKSIGMUX, and with it a leaf version, `0xc2`, and
a stack element size limit of 6000 bytes in that leaf. In return it adds
no opcodes: the taproot signature opcodes verify a P-521 or SHRINCS key
by its flag, so a script is written as under taproot, combines the
schemes under the same opcodes, and a later scheme is another flag of
the same leaf version. Hashstone adds no leaf version. It instead raises
the stack element limit to 6000 bytes in a `0xc0` script that contains
one of the `OP_CHECKSHRINCS` opcodes. It recognizes P-521 by the length
of its key, which identifies only one scheme, and verifies SHRINCS by
those three new opcodes, so the script fixes the scheme at each
position. Each later scheme would add its own opcodes or key length. The
[rationale](../proposals/panic#rationale) of PANIC gives the detail.

### Configuration

Each rule is a `[forks]` setting, off by default on every network. The
sets share pay to merkle root (BIP360):

| Setting | PANIC | Hashstone | Hashcover |
| ------- | ----- | --------- | --------- |
| `bip360` | yes | yes | yes |
| `bip_csmux` | yes | | |
| `bip_panic` | yes | | |
| `bip_hashcover` | | yes | yes |
| `bip_p521` | yes | yes | |

The rules are deployed by version bits on bit 4, set by the
`[bitcoin] bip9_bit4_*` settings. The forks of a store are recorded in
it ([Soft Forks](../configuration/forks)). `bx p521-sign` signs for
PANIC by default and for Hashstone with `--tapscript`.

## 2026-12-11: SHRINCS by PANIC or Hashcover

Bitcoin Server (`bs`) and Bitcoin Explorer (`bx`) support both
`bip_panic` and `bip_hashcover`, two ways to put the SHRINCS hash-based
signature scheme in script. They share one implementation of pay to
merkle root (P2MR, BIP360) and of SHRINCS. PANIC adds the CHECKSIG
multiplexer (CHECKSIGMUX) fork, and in return needs no new opcodes and
integrates more simply with taproot. An operator chooses either by
configuration.

- **PANIC.** [Post-AI Newly Integrated Crypto [PANIC]](../proposals/panic)
  makes SHRINCS a scheme of the CHECKSIG multiplexer (CHECKSIGMUX), under
  leaf version `0xc2`: `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and
  `OP_CHECKSIGADD` verify a SHRINCS signature for a key with flag `0x03`.
- **Hashcover.** [OP_CHECKSHRINCS](https://github.com/bitcoin-hashcover/bips/blob/p2mr-checkshrincs/bip-checkshrincs.md)
  adds `OP_CHECKSHRINCS`, `OP_CHECKSHRINCSVERIFY` and `OP_CHECKSHRINCSADD`
  to tapscript (leaf version `0xc0`), in P2MR leaves and P2TR script paths.

Both verify SHRINCS with the same key version (`0x03`), context
(`bitcoin/tapscript`) and costs (75 stateful, 750 stateless), over the
BIP342 signature message of their own leaf.

### Trade-off

PANIC adds a rule, CHECKSIGMUX, and with it a leaf version, `0xc2`, and
a stack element size limit of 6000 bytes in that leaf. In return it adds
no opcodes: the taproot signature opcodes verify a SHRINCS key by its
flag, so a script is written as under taproot, and a later scheme is
another flag of the same leaf version. Hashcover adds no leaf version,
but overloads `0xc0` with three new opcodes, and raises the stack element
size limit to 6000 bytes in a script that contains them. Each later
scheme would add its own opcodes. The
[rationale](../proposals/panic#rationale) of PANIC gives the detail.

### Configuration

Each rule is a `[forks]` setting, off by default on every network. The
two sets share pay to merkle root (BIP360):

| Setting | PANIC | Hashcover |
| ------- | ----- | --------- |
| `bip360` | yes | yes |
| `bip_csmux` | yes | |
| `bip_panic` | yes | |
| `bip_hashcover` | | yes |

The rules are deployed by version bits on bit 4, set by the
`[bitcoin] bip9_bit4_*` settings. The forks of a store are recorded in
it ([Soft Forks](../configuration/forks)). `bx shrincs-sign` signs for
PANIC by default and for Hashcover with `--tapscript`, stateless, or
stateful with `--depth` and `--count`.

SHRINCS verification performance is on the
[Computation](../computation.html#post-quantum) page.

## 2026-12-11: Post-quantum signature deployment proposal

[Post-AI Newly Integrated Crypto [PANIC]](../proposals/panic) is a draft
BIP that specifies the deployment of three consensus proposals as one
soft fork: pay to merkle root (BIP360), the CHECKSIG multiplexer
(CHECKSIGMUX) and the SHRINCS signature scheme. SHRINCS verification
performance is on the [Computation](../computation.html#post-quantum) page.

## 2026-12-05: Post-quantum key exchange

Bitcoin Server (`bs`) and Bitcoin Explorer (`bx`) now support
X25519MLKEM768, the hybrid TLS 1.3 key exchange (group `0x11ec`) used by
Chrome, Firefox and OpenSSL 3.5. The work is merged in
libbitcoin-system, libbitcoin-network and libbitcoin-explorer. Each
session secret combines ML-KEM-768 (FIPS 203) with X25519, so a recorded
session stays private unless both are broken. This protects today's
traffic against decryption by a future quantum computer.

### What changes

- **Server.** The `bs` TLS endpoints prefer the hybrid group. A client
  that does not offer it keeps using X25519, P-256 or P-384, with no
  extra round trip ([TLS](../architecture/network/index#63-tls-tcps)).
- **Client.** `bx` offers the hybrid group first, with X25519 as the
  fallback.
- **Certificates.** `bx tls-new` makes P-384 keys and certificates by
  default, and P-256 with `--curve p256`. `bx tls-cert` detects the
  curve of the key
  ([Self-signed certificates](../configuration/services#self-signed-certificates)).
- **Configuration.** None. Existing certificates, keys and
  configuration keep working.

### Implementation

ML-KEM-768 is implemented natively in libbitcoin-system, as is the rest
of the TLS stack, with no external cryptography library
([Key encapsulation](../architecture/system/crypto#6-key-encapsulation)).
It runs in constant time on secret data
([Constant time](../computation.html#constant-time-performance-considerations)). It passes all 75 NIST ACVP ML-KEM-768
test vectors, and rejects malformed keys and ciphertexts as the standard
requires. It has been tested against OpenSSL 3.5 in both directions, and
against Chromium, including mutual (client certificate) authentication.

### Scope

This covers key exchange. Authentication still uses ECDSA certificates,
on P-256 or P-384. A signature has to resist forgery only during the
handshake, so it is not exposed by recorded traffic decrypted later.

Tracking issue:
[libbitcoin-server#1288](https://github.com/libbitcoin/libbitcoin-server/issues/1288).
