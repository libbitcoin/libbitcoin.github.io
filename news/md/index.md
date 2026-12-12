# News

## 2026-12-11: SHRINCS by PANIC or Hashcover

Bitcoin Server (`bs`) and Bitcoin Explorer (`bx`) implement two ways to
put the SHRINCS hash-based signature scheme in script. An operator
chooses either by configuration.

- **PANIC.** [Post-AI Newly Integrated Crypto [PANIC]](../proposals/panic)
  makes SHRINCS a scheme of the CHECKSIG multiplexer (CHECKSIGMUX), under
  leaf version `0xc2`: `OP_CHECKSIG`, `OP_CHECKSIGVERIFY` and
  `OP_CHECKSIGADD` verify a SHRINCS signature for a key with flag `0x03`.
- **Hashcover.** [OP_CHECKSHRINCS](https://github.com/bitcoin-hashcover/bips/blob/p2mr-checkshrincs/bip-checkshrincs.md)
  adds `OP_CHECKSHRINCS`, `OP_CHECKSHRINCSVERIFY` and `OP_CHECKSHRINCSADD`
  to tapscript (leaf version `0xc0`), in P2MR leaves and P2TR script paths.

Both verify the same SHRINCS signature over the same message, apart from
the key version, with the same context (`bitcoin/tapscript`) and costs
(75 stateful, 750 stateless).

### Configuration

Each rule is a `[forks]` setting, off by default on every network. The
two sets share two rules, pay to merkle root (BIP360) and the SHRINCS
scheme:

| Setting | PANIC | Hashcover |
| ------- | ----- | --------- |
| `bip360` | yes | yes |
| `bip_shrincs` | yes | yes |
| `bip_csmux` | yes | |
| `bip_panic` | yes | |
| `bip_hashcover` | | yes |

The rules are deployed by version bits on bit 4, set by the
`[bitcoin] bip9_bit4_*` settings. The forks of a store are recorded in
it ([Soft Forks](../configuration/forks)). `bx shrincs-sign` signs for
PANIC by default and for Hashcover with `--tapscript`.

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
