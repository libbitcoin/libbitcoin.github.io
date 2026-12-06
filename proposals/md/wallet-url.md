# Wallet URL Encoding

```
  BIP: ?
  Layer: Applications
  Title: Wallet URL Encoding
  Author: Eric Voskuil <eric@voskuil.org>
  Status: Draft
  Type: Informational
  Created: 2026-12-06
  License: BSD-2-Clause
  Requires: 32, 341, 380, 381, 382, 383, 386, 387
```

## Abstract

This document specifies an encoding of watch-only wallets as URL path segments, using output descriptor notation. The descriptor's expression tree is written in prefix order: each pattern name is a segment, its arguments follow, and BIP32 derivation steps are path steps. Derivation selectors are written once, after the whole expression, and apply to every extended key. A canonical form gives each expression one path, decidable from the text alone, and no character needs percent-encoding.

The encoding names a watch-only wallet as a resource of an HTTP or websocket service. Where that resource lives, and what a service offers beneath it, are left to the service.

## Copyright

This BIP is licensed under the BSD 2-clause license.

## Motivation

Services that index the chain for watch-only wallets need a way to name a wallet in a request. The approaches in use carry a description in an opaque string rather than naming an object:

- **Descriptor strings (BIP380).** Many spellings describe the same scripts: key origins, checksum, `h` or `'`, key order in `sortedmulti`. A descriptor string is therefore not an identifier, and in a path it needs percent-encoding of `/`, `[`, `]` and `#`.
- **Extended key endpoints.** Services that accept an xpub, with or without a percent-encoded descriptor, typically cover single-key types at account level only, and still carry an opaque string.
- **Wallet policies (BIP388).** These separate the script pattern from the key material, but keep the descriptor template as a string and define no path form.

A wallet is the set of addresses determined by its script patterns, its keys and its derivation layout. This encoding gives that set a relative URL path. Descriptor notation already defines the patterns, so the path borrows its names and nesting, and writes the keys and derivation steps as segments. The result is an identifier: canonical form reduces every spelling of an expression to one path, so independent clients name the same wallet the same way.

## Specification

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.

### Terminology

- **Path:** the segments that encode one wallet: an expression, then its selectors if it has any.
- **Expression:** the segments that encode one descriptor tree, from the first pattern segment to the last argument.
- **Pattern:** an output script pattern, named by a segment: `pk`, `pkh`, `wpkh`, `tr`, `sh`, `wsh`, `ms` and `sms` (descriptor `multi` and `sortedmulti`), and the tapscript forms `tree` (a BIP386 `{…}` branch), `msa` and `smsa` (BIP387 `multi_a` and `sortedmulti_a`).
- **Group:** a segment that stands for a fixed set of patterns over one key: `v-`, `v0` and `*`.
- **Key:** an extended public key in plain BIP32 serialization (`xpub…` or `tpub…`), taken as written, or a hex-encoded public key.
- **Step:** a non-hardened BIP32 child index, a range or a wildcard.
- **Wildcard:** the step `*`, standing for every child index at its position.
- **Range:** the step `a-b`, with a < b, standing for each index from a to b.
- **Selector:** a wildcard or range. The **selectors** are the steps from the first selector to the end of the path, shared by every extended key.
- **Fixed expression:** an expression whose keys are all hex. It has no selectors.
- **Wallet:** the addresses obtained by substituting indexes for the selectors, as far as the scan reaches, or the addresses of a fixed expression.
- **Address:** the hash of an output script.

### Grammar

The grammar is ABNF (RFC 5234), with case-sensitive literals (RFC 7405). Comments state constraints the grammar cannot express; they are normative and are restated in the rules below.

```
path         = expr [ "/" selectors ]       ; selectors iff an ext-key

expr         = top-single / top-sh / wsh / multisig / taproot / group

top-single   = ( %s"pk" / %s"pkh" / %s"wpkh" ) "/" key-expr
top-sh       = %s"sh" "/" ( %s"wpkh" "/" key-expr / wsh / script )
wsh          = %s"wsh" "/" script
script       = ( %s"pk" / %s"pkh" ) "/" key-expr / multisig
multisig     = ( %s"ms" / %s"sms" ) "/" k "/" n keys

taproot      = %s"tr" "/" key-expr [ "/" tap-tree ]
tap-tree     = leaf / %s"tree" "/" tap-tree "/" tap-tree
leaf         = ( %s"pk" / %s"pkh" ) "/" key-expr
             / ( %s"msa" / %s"smsa" ) "/" k "/" n keys

group        = ( %s"v-" / %s"v0" / "*" ) "/" key-expr

keys         = 1*( "/" key-expr )           ; exactly n
key-expr     = ext-key *( "/" index ) / hex-key
selectors    = selector *( "/" ( index / selector ) )
selector     = range / "*"
range        = index "-" index              ; first below second

ext-key      = 111base58                    ; xpub or tpub version
hex-key      = 64HEXLOW / 66HEXLOW / 130HEXLOW
                                            ; x-only, compressed,
                                            ; uncompressed or hybrid

k            = index                        ; 1 <= k <= n
n            = index
index        = "0" / %x31-39 0*9DIGIT       ; below 2^31

base58       = %x31-39 / %x41-48 / %x4A-4E / %x50-5A
             / %x61-6B / %x6D-7A            ; Bitcoin base58 alphabet
HEXLOW       = DIGIT / %x61-66              ; 0-9 a-f
```

Placement follows BIP380 and BIP386:

- `tr`, `sh` and groups MUST appear only at the top level.
- `wpkh` and `wsh` MUST appear only at the top level or directly inside `sh`.
- `tree`, `msa` and `smsa` MUST appear only inside `tr`.
- `ms`, `sms`, `msa` and `smsa` take a threshold k and a count n with 1 ≤ k ≤ n, then exactly n key expressions. `ms` and `sms` take at most 20 keys, `msa` and `smsa` at most 999. `sms` and `smsa` take at least 2 keys, at least one of them extended.
- An extended key's own steps MUST be indexes. An expression with an extended key MUST be followed by selectors, and a fixed expression MUST NOT be.
- An x-only key MUST appear only inside `tr`, and inside `tr` every hex key MUST be x-only.
- A hex key MUST be a valid point in the encoding its length and prefix state.

### Key encodings

A key's encoding is part of every script that contains it, so the path carries it. A hex key is taken as written. Outside `tr` it may be compressed (`02`/`03`), uncompressed (`04`) or hybrid (`06`/`07`), each of which consensus verifies in legacy and witness v0 scripts; policy is not considered. Inside `tr` it is x-only, the only form BIP341 and BIP342 verify. An extended key derives compressed keys, as BIP32 serializes them.

Encodings of one point produce different scripts, so paths that differ only in a key's encoding identify different wallets.

### Selectors

The selectors are written once, after the whole expression, and apply to every extended key after its own fixed steps. The first selector begins them, and they may continue with further indexes and selectors. Selector levels are unbounded. `wsh/ms/2/2/xpubA…/xpubB…/*/0` is index 0 of every branch of both keys, and `wpkh/xpubA…/0/0-99` is a closed batch of 100 indexes.

Because the selectors are shared, every key takes the same values together, as BIP389 multipath and the BIP380 wildcard require. `wsh/sms/2/2/xpubA…/xpubB…/0-1/*` is the receive addresses of both keys and the change addresses of both keys, never the receive of one with the change of the other.

A range selects the children it spans, each in full. It is the closed form of a wildcard and the path form of BIP389 multipath: `…/0-1/*` is `…/<0;1>/*`.

An index is **used** when any script it produces has history. Each wildcard is scanned from index 0 until that many consecutive indexes are unused: the last wildcard of the selectors stops at the **gap**, every other wildcard at the **branch gap**, counting children with nothing used beneath them. The gap defaults to 20 and the branch gap to 2, the smallest gap that always scans both the receive (0) and change (1) branches. A service MAY accept other values and MAY cap them.

### Groups

A group expands to the single-key patterns of one script version, each under every wrapper it admits, over the key expression that follows:

- `v-` (legacy): `pk`, `pkh`, `sh/pk`, `sh/pkh`.
- `v0` (witness v0): `wpkh`, `sh/wpkh`, `wsh/pk`, `wsh/pkh`, `sh/wsh/pk`, `sh/wsh/pkh`.
- `*` (all): the members of `v-` and `v0`, and `tr` without a script tree, which takes the key's x coordinate.

Each expansion is a separate wallet, identified by its own path. A group identifies the set of them. Treeless `tr` is the only single-key witness v1 form, so there is no `v1` group; one would be added if another such form arises. A script that fits no expansion is named by its own pattern path.

### Fixed expressions

A fixed expression describes fixed scripts: one, or one per expansion of a group. Its wallet is those addresses, and the gaps do not apply. A fixed expression that is not a group names a single address.

### Canonical form

Each expression has exactly one path. A service MUST refuse a path that is not in canonical form, rather than rewrite it.

1. **No metadata.** Key origins and checksums are not part of the path.
2. **Plain key encoding.** Extended keys use the network's plain BIP32 version, never a SLIP-132 version: the pattern states the script type.
3. **Public steps only.** Hardened steps are not permitted.
4. **Integers without leading zeros.** `5`, never `05`.
5. **Lowercase hex.**
6. **Fixed keys in hex.** A key that takes no selectors is written as hex, so `wpkh/xpubA…/0/5` is written with the derived key.
7. **Ordered keys.** `sms` and `smsa` keys are sorted lexicographically by segment text, because their order does not change any script. `ms` and `msa` keys keep their order, because it does. A multisig of fixed keys has one key order at every index, so a sorted one is written as `ms` or `msa` with its keys in sorted order.
8. **Ordered subtrees.** The two subtrees of `tree` are ordered by segment text, because BIP341 sorts sibling hashes. Tree shape changes the scripts and is kept.
9. **Ranges, not lists.** A single branch is written as its index, and a range as `a-b` with a < b.

### Aliases and overlap

An extended key is taken as written and its steps are relative to it, as in BIP380 and BIP388. The same wallet can therefore be written from a key exported at another depth: `xpubA/0/*` and `xpubA0/*`, where `xpubA0` is child 0 of `xpubA`. So can two serializations of a key that differ only in depth, parent fingerprint or child number. Neither is detectable from the path, so aliases are not refused. Wallets exporting the same account key serialize it identically, so in practice one wallet has one path.

Distinct wallets can share addresses: `…/0/*` lies within `…/0-1/*`, which lies within `…/*/*`. Each is a wallet of its own, so balances of overlapping wallets are not additive.

### Parsing

A path parses in exactly one way, left to right, with no lookahead beyond the current segment. Every token's kind follows from its form, and every pattern's argument count is known.

| Token | Form | Distinguished by |
| --- | --- | --- |
| Pattern or group | `pk` `pkh` `wpkh` `tr` `sh` `wsh` `ms` `sms` `tree` `msa` `smsa` `v-` `v0` | Fixed lowercase words, each containing a letter outside hex. |
| Extended key | 111 base58 characters, `xpub` or `tpub` prefix | Length and prefix. |
| Hex key | 64, 66 or 130 lowercase hex characters | Length. An all-digit hex key exceeds the 10-digit maximum of an index. |
| Index | `0`, or 1 to 10 digits without a leading zero, below 2^31 | Length and value. |
| Range | two indexes joined by a hyphen | A leading digit and a hyphen. |
| `*` | the single character | Position: a selector after a key, a group where an expression is expected. |

- `pk`, `pkh`, `wpkh`, `sh`, `wsh` and groups take one argument.
- `ms`, `sms`, `msa` and `smsa` take k, n, then exactly n key expressions.
- `tree` takes exactly two subtrees.
- `tr` takes a key expression and an optional tree. A following pattern segment starts the tree; anything else ends `tr`.

An extended key's own steps continue while the next segment is an index. A selector where a step or the next argument may begin starts the selectors, and the expression MUST then be complete.

### Embedding

A service places a path after a base of its choosing. It MAY append segments after the path to name sub-resources of the wallet, such as its balance, provided each is a lowercase word containing a letter outside hex and is not a pattern or group name, so that it ends the path unambiguously. It MAY accept query parameters, such as gap overrides. A service that also names addresses by script hash has two names for a fixed expression that is not a group; the two are aliases.

Nothing in a path needs percent-encoding: every character is unreserved except `*`, which is legal unencoded in a path segment. The largest `wsh` multisig, 20 keys each with `/0/*`, is about 2.4 KB. An `msa` leaf near its 999-key maximum can exceed common limits on an HTTP request line; a service may carry such a path in a websocket message instead.

## Rationale

**Structure, not strings.** Writing the expression tree as segments removes every character that needs percent-encoding and every spelling choice that has no effect on the scripts. What remains can be made canonical by rules decidable from the text, so the path is an identifier rather than a description.

**Shared selectors.** Writing the selectors once makes every path valid by construction: keys cannot fall out of step, and no rule is needed to keep them in step. The cost is a little parsing complexity and some expressiveness. Keys whose selectors sit at different positions (`xpubA/*/0` beside `xpubB/*`) or whose ranges differ (`0-1` beside `2-3`) cannot be written. BIP380 and BIP389 permit both; BIP388 forbids both, and no wallet layout in use needs either.

**Ranges for multipath.** A contiguous range covers every multipath layout in use (receive and change) in one segment, and is ordered, so it has one canonical form. A non-contiguous set such as `<0;5>` is one path per index.

**Nested wildcards.** BIP380 allows one wildcard, in the last position. A wildcard at an earlier level, scanned to the branch gap, names every branch of an account (`…/*/*`) without enumerating them. These forms have no single-descriptor equivalent; their identity is the path.

**Relative keys.** An extended key is taken as written, as BIP380 and BIP388 do. Rooting keys at a seed would need origins, which are metadata, and would not make the scripts any different.

**Plain BIP32 versions.** A SLIP-132 version restates the script type that the pattern segment already states, and would give one wallet several paths.

**Encodings carried, not expanded.** A service could instead take each hex key in every encoding consensus verifies. A pattern with k keys in a legacy or witness v0 position would then yield 3^k scripts per index, about 3.5 billion for a 20-key multisig. Carrying the encoding keeps every expression to one script per index. Extended keys need no encoding choice, because BIP32 defines derived public keys as compressed.

**Consensus, not policy.** Key counts and encodings are bounded by what consensus can verify, not by what relay policy accepts. A watch-only service names addresses; it does not judge whether they are standard or spendable.

**Groups by script version.** A group is useful when a key is held but the types it was used with are not known. BIP384 `combo` answers this with a set inherited from one implementation's notion of single-key ownership: p2pk but not p2tr, and witness forms only for compressed keys. The groups follow consensus script versions instead, and include every single-key pattern under every wrapper it admits, so membership follows from the pattern list. They exclude multisig and tap trees, which are other patterns with their own paths.

**Fixed expressions.** A fixed key spelled as a pattern lets a client name an address set, such as every single-key address of a key, or a fixed multisig, without building and hashing scripts itself.

## Backwards compatibility

This encoding defines new paths and changes no existing format.

- **BIP380.** A descriptor maps to a path when every extended key ends in the same selector steps: drop key origins and checksum, write the expression in prefix order with each key's fixed steps, and write the shared steps once at the end. A descriptor with private keys maps through its public equivalent. `addr` and `raw` have no path; their scripts are named by script hash.
- **BIP384.** `combo` has no path. Its scripts are covered by the `*` group, which adds witness forms of uncompressed keys, wrapped forms and `tr`.
- **BIP389.** A multipath step of adjacent indexes, `<a;a+1;…;b>`, is the range `a-b`.
- **BIP388.** A wallet policy maps directly, since its keys share one shape: `/**` is written once as `/0-1/*`, and `/<M;N>/*` as `/M-N/*` when N is M+1. BIP388 restricts descriptors for hardware signers; a watch-only service signs nothing, so this encoding also admits fixed keys, single-branch wallets, further fixed steps and further selector levels.

## Security considerations

- **No secrets.** The encoding admits public keys only. Private keys would add nothing, since every private expression has a public equivalent with the same scripts, and a URL leaks into logs, proxies, history and Referer headers.
- **Privacy.** A path discloses every key of the wallet to the service and to anything that logs the request. It is meant for a service the wallet's owner operates or trusts. Carried as a websocket message over TLS, the path appears in no request line, proxy log or Referer header.
- **Cost.** A scan derives and looks up, at each selector level, the used children plus that level's gap, multiplied across levels and by the expansions of a group. A service should cap the gaps and the history it returns.

## Test vectors

`xpubA…` stands for a full 111-character extended key, `02aa…` for a 66-character compressed hex key, `04aa…` for a 130-character uncompressed hex key, and `aa…` for a 64-character x-only key. Each valid path is followed by the descriptor it encodes. Vectors with concrete keys and their derived addresses will be generated from the reference implementation.

Single key and nested:

```
pk/xpubA…/0/*                    pk(xpubA/0/*)
pkh/xpubA…/0/*                   pkh(xpubA/0/*)                   BIP44
sh/wpkh/xpubA…/0/*               sh(wpkh(xpubA/0/*))              BIP49
wpkh/xpubA…/0/*                  wpkh(xpubA/0/*)                  BIP84
tr/xpubA…/0/*                    tr(xpubA/0/*)                    BIP86
sh/wsh/pkh/xpubA…/0/*            sh(wsh(pkh(xpubA/0/*)))
wpkh/xpubA…/2/5/0/*              wpkh(xpubA/2/5/0/*)
```

Multisig:

```
ms/1/2/xpubA…/0/xpubB…/0/*
    multi(1,xpubA/0/*,xpubB/0/*)
sh/sms/2/3/xpubA…/0/xpubB…/0/xpubC…/0/*
    sh(sortedmulti(2,xpubA/0/*,xpubB/0/*,xpubC/0/*))                 BIP45
wsh/sms/2/3/xpubA…/0/xpubB…/0/xpubC…/0/*
    wsh(sortedmulti(2,…))                                            BIP48 type 2
sh/wsh/sms/2/3/xpubA…/0/xpubB…/0/xpubC…/0/*
    sh(wsh(sortedmulti(2,…)))                                        BIP48 type 1
wsh/ms/2/2/xpubA…/0/xpubB…/7/*
    wsh(multi(2,xpubA/0/*,xpubB/7/*))                                per-key steps
wsh/ms/2/3/xpubA…/0/xpubB…/0/02aa…/*
    wsh(multi(2,xpubA/0/*,xpubB/0/*,02aa…))                          fixed key
wsh/sms/2/3/xpubA…/xpubB…/xpubC…/0-1/*
    wsh(sortedmulti(2,xpubA/<0;1>/*,xpubB/<0;1>/*,xpubC/<0;1>/*))    receive and change
```

Taproot:

```
tr/xpubK…/0/pk/xpubA…/0/*
    tr(xpubK/0/*,pk(xpubA/0/*))
tr/xpubK…/0/tree/pk/xpubA…/0/pk/xpubB…/0/*
    tr(xpubK/0/*,{pk(xpubA/0/*),pk(xpubB/0/*)})
tr/aa…/msa/2/3/xpubA…/0/xpubB…/0/xpubC…/0/*
    tr(aa…,multi_a(2,xpubA/0/*,xpubB/0/*,xpubC/0/*))                 fixed internal key
```

Selectors, groups and fixed expressions (no single-descriptor equivalent where noted):

```
wpkh/xpubA…/0-1/*                receive and change of a BIP84 account
wpkh/xpubA…/*/*                  every branch of a BIP84 account      no equivalent
wpkh/xpubA…/*/0                  index 0 of every branch              no equivalent
wpkh/xpubA…/0/0-99               a closed batch of 100 receive addresses
v0/xpubA…/0/*                    receive wallets of the witness v0 expansions
*/xpubA…/0/*                     receive wallets of every single-key expansion
*/02aa…                          every single-key address of a fixed key
pkh/04aa…                        pkh(04aa…)
wsh/ms/2/2/02aa…/03bb…           wsh(multi(2,02aa…,03bb…))
```

Invalid:

```
wpkh/xpubA…/0/5                  no selectors: write the key in hex
pkh/02aa…/*                      selectors on a fixed expression
wpkh/zpub…/0/*                   SLIP-132 version: use the plain xpub
wpkh/xpubA…/84h/0/*              hardened step
wpkh/xpubA…/05/*                 leading zero
sms/2/2/xpubB…/0/xpubA…/0/*      keys not sorted
sms/1/1/xpubA…/0/*               one key: use ms
wsh/sms/2/2/02aa…/03bb…          fixed keys: use ms with sorted keys
wpkh/xpubA…/1-0/*                range not ascending
wpkh/xpubA…/0-0/*                single index: write 0
wsh/ms/2/2/xpubA…/0/*/xpubB…/0/* selectors per key: write them once, at the end
tr/02aa…/pk/xpubA…/0/*           compressed key in tr: use x-only
tr/aa…/tree/pk/xpubB…/0/pk/xpubA…/0/*
                                 subtrees not ordered
wpkh/aa…                         x-only key outside tr
sh/tr/xpubA…/0/*                 tr not at the top level
```

## Reference implementation

Pending, in libbitcoin-server, on the libbitcoin-system descriptor library. BIP386 script trees and BIP387 `multi_a` and `sortedmulti_a` are implemented in the library but not yet merged.
