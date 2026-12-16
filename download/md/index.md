# Download

Each `selector` names the build for its CPU (see
[Selecting a build](#2-selecting-a-build)). Builds of `bs` are published on the libbitcoin-server
[releases page](https://github.com/libbitcoin/libbitcoin-server/releases),
one for each platform and hardware level, each with a signature. There is
no installer and there are no dependencies, just a single executable file.
Builds of `bx` are published the same way, on the libbitcoin-explorer
[releases page](https://github.com/libbitcoin/libbitcoin-explorer/releases)
(see [Bitcoin Explorer](#21-bitcoin-explorer)), and builds of `selector`
on the libbitcoin-system
[releases page](https://github.com/libbitcoin/libbitcoin-system/releases).

```
$ chmod +x selector-linux-x64
$ ./selector-linux-x64
bs-linux-x64-avx2-shani
```

## 1. A release

Each release lists the version of each library it was built from, and the
key that signed its builds. Its assets are the builds, each with a
signature file of the same name, ending in `.asc`:

```
bs-linux-x64
bs-linux-x64.asc
bs-linux-x64-avx2-shani
bs-linux-x64-avx2-shani.asc
...
```

## 2. Selecting a build

A build is named `bs-<platform>-<architecture>`, followed by the tags of
the hardware extensions it requires, if any. Windows builds end in `.exe`.

| Platform | Runs on |
| -------- | ------- |
| `linux` | Linux (glibc) |
| `macos` | macOS |
| `windows` | Windows |

| Build | Also uses |
| ----- | --------- |
| `x64` | |
| `x64-sse41` | SSE4.1 |
| `x64-shani` | SHA-NI, AES-NI |
| `x64-avx2` | AVX2, AES-NI |
| `x64-avx2-shani` | AVX2, SHA-NI, AES-NI |
| `x64-avxifma` | AVX-IFMA, AVX2, SHA-NI, AES-NI |
| `x64-avx512` | AVX-512, AVX2, AES-NI |
| `x64-avx512-shani` | AVX-512, AVX2, SHA-NI, AES-NI |
| `x64-avx512-avxifma` | AVX-512, AVX-IFMA, AVX2, SHA-NI, AES-NI |
| `x64-avx512ifma` | AVX-512 IFMA, AVX-512, AVX2, SHA-NI, AES-NI |
| `arm64` | |
| `arm64-sha2` | ARMv8 SHA-2, AES |
| `arm64-sha3` | ARMv8.2 SHA-3 (used for SHA-512), ARMv8 SHA-2, AES |

Each platform has every build above. A build runs only on a CPU that has
every extension it uses, and is faster for using them. The `x64` and
`arm64` builds run on any CPU of their architecture. For peak
performance, build `bs` and `bx` on the target hardware rather than
downloading a prebuilt build (see
[Building bs and bx](../building/index#5-building-bs-and-bx)).

The `selector`, published on the libbitcoin-system
[releases page](https://github.com/libbitcoin/libbitcoin-system/releases)
as `selector-<platform>-<architecture>`, prints the name of the build for
the CPU it runs on:

```
$ selector-linux-x64
bs-linux-x64-avx2-shani
```

Given a release tag, it prints the download address of that build:

```
$ selector-linux-x64 <release>
https://github.com/libbitcoin/libbitcoin-server/releases/download/<release>/bs-linux-x64-avx2-shani
```

With `--tags`, it prints the tags of the extensions the CPU has, one per
line:

```
$ selector-linux-x64 --tags
sse41
avx2
shani
```

Any build also prints the name with `--hardware`, after the extensions of
the CPU (`platform`) and those of the build (`compiled`). The list ends
with CUDA, for batch signature verification on an NVIDIA GPU:

```
$ bs-linux-x64 --hardware
...
cuda........ platform:1 compiled:1.
cuda ecc.... platform:1 enabled:1.
build....... bs-linux-x64
platform.... bs-linux-x64-avx2-shani
```

`build` names the build being run, and `platform` names the build for the
CPU, shown only when it differs. For how the name is chosen, see
[Build selection](../architecture/build/selection), and for what each
extension does, see [Hardware options](../building/options#2-hardware-options).

`platform:1` on the CUDA line means the NVIDIA driver reports a supported
device, and `compiled:1` that the build includes CUDA, as the Linux and
Windows builds do and the macOS builds do not. The driver is loaded when `bs`
runs, so a build with CUDA also runs without a GPU. The `cuda ecc` line
appears only when a device is present, and shows whether it supports
error correcting memory and whether that is enabled (see
[GPU error correction](../configuration/performance#gpu-error-correction)).
`bx hardware` prints the same list.

### 2.1 Bitcoin Explorer

A build of `bx` is named `bx-<platform>-<architecture>`, and Windows
builds end in `.exe`. There is one build for each platform and
architecture, with no hardware levels, so there is nothing to select. Each
has a signature file of the same name, ending in `.asc`, and is verified
and run as below, with `bx` in place of `bs`:

```
$ gpg --verify bx-linux-x64.asc bx-linux-x64
$ chmod +x bx-linux-x64
$ mv bx-linux-x64 bx
```

## 3. Verifying a build

Verify a build before running it. A build is verified by its signature,
made with the libbitcoin release key. The signature proves the build is
the one released only if the key is obtained apart from the release:
whoever could replace a build could also replace a key published beside
it.

### 3.1 The release key

Import the key from this page, not from a release:

```
-----BEGIN PGP PUBLIC KEY BLOCK-----

mDMEaekBLRYJKwYBBAHaRw8BAQdAOTBxJVknNMnoYLrlsZ7Cs8R2Nk3ES6Z9uUUU
uhkKrUC0H0xpYmJpdGNvaW4gPG1pZW5rcGhpQGdtYWlsLmNvbT6ItQQTFgoAXRYh
BMQDUCNIi2ZttpwL2fN9153pcb2bBQJp6QEtGxSAAAAAAAQADm1hbnUyLDIuNSsx
LjEyLDIsMQIbAwUJA3TGEwULCQgHAgIiAgYVCgkICwIEFgIDAQIeBwIXgAAKCRDz
fded6XG9mzzsAP9ietyeTpq3wdKNaDM9+KeQ+LSv+bpItphJ+dWJ+F++0QD8DXrM
vmKCsMcp00fa8l79rNFCSlTT9tBwp5Wv29pJRw64OARp6QEtEgorBgEEAZdVAQUB
AQdAMIFjrHMSxEwCkiN7FeUPxC7xk0w1MKuQbTX4YGT6JE0DAQgHiJoEGBYKAEIW
IQTEA1AjSItmbbacC9nzfded6XG9mwUCaekBLRsUgAAAAAAEAA5tYW51MiwyLjUr
MS4xMiwyLDECGwwFCQN0xhMACgkQ833XnelxvZvI8QEAmpEPcK27HA/dQXz2TuVB
hILewCE+IkkegW6iXc1Fx1YA+wQb0HWHA05INf+QEm6rmG4ax7mDnZyCPjVVJENa
DpALuDMEaekDXxYJKwYBBAHaRw8BAQdAAWjEtg6BKKD0Rg/rGjodIDDyOEfzvt0p
NYgl4zvvrMGJAREEGBYKAEIWIQTEA1AjSItmbbacC9nzfded6XG9mwUCaekDXxsU
gAAAAAAEAA5tYW51MiwyLjUrMS4xMiwyLDECGwIFCQN0GyEAgQkQ833XnelxvZt2
IAQZFgoAHRYhBFzXF3JbmQAFLWrdYCdnX4/YtfQlBQJp6QNfAAoJECdnX4/YtfQl
iYMA/13vUPBRnaHzGlrSd/nkOt3NurAPqh927IZwkLWuvqMnAQDBGxWd0Ff/m6gs
EbZHHMChbsjugQ61MhmtEd6TytjRCOGSAP0ZYEOIvEUzvp3Ai7Za7lo818/1hr7W
Q/sD4DsGJunREAEAuf0efJqunyjhJ1tAzgDDtEgivEx1CR/DXkdH6WGdcws=
=nvcP
-----END PGP PUBLIC KEY BLOCK-----
```

Save it as `libbitcoin.asc`, or download [libbitcoin.asc](libbitcoin.asc),
import it, and check its fingerprint:

```
$ gpg --import libbitcoin.asc
$ gpg --fingerprint
```

| Key | Value |
| --- | ----- |
| Fingerprint | `C403 5023 488B 666D B69C 0BD9 F37D D79D E971 BD9B` |
| Signing subkey | `5CD7 1772 5B99 0005 2D6A DD60 2767 5F8F D8B5 F425` |
| Type | ed25519, created 2026-04-22, expires 2028-02-22 |

Import the key once, and keep it. Every later release is signed with the
same key, so a build that does not verify against the key already held
is not a libbitcoin release, whatever key its release shows. The
exception is a copy of the key imported before its signing subkey was
published here, with which `gpg` reports `No public key`: import the key
again, and check that its fingerprint is unchanged.

This site and the releases are both hosted by the libbitcoin GitHub
organization. For a check independent of it, compare the fingerprint
with one published elsewhere by the project's maintainers.

### 3.2 The signature

Verify the build against its signature:

```
$ gpg --verify bs-linux-x64.asc bs-linux-x64
```

A good build reports `Good signature from "Libbitcoin"`, with the
fingerprint above. Any other result means the file is not the one
released, and should not be run. On Windows, `gpg` is provided by
[Gpg4win](https://www.gpg4win.org).

### 3.3 The hash

The releases page also shows the SHA-256 of each file:

| Platform | Command |
| -------- | ------- |
| Linux | `sha256sum bs-linux-x64` |
| macOS | `shasum -a 256 bs-macos-arm64` |
| Windows | `certutil -hashfile bs-windows-x64.exe SHA256` |

### 3.4 Platform signatures

The macOS and Windows builds of `bs` and `selector` are also signed for
their platform, so that it runs them without a malware warning. The macOS
builds are signed with an Apple Developer ID and notarized by Apple:

```
$ codesign -dv --verbose=2 bs-macos-arm64
...
Authority=Developer ID Application: Phillip Mienk (4BXGU349P5)
```

The Windows builds carry an Authenticode signature from Phillip Mienk,
issued by a Microsoft ID Verified code signing CA, shown under the file's
Properties, Digital Signatures, or in PowerShell:

```
> Get-AuthenticodeSignature bs-windows-x64.exe

SignerCertificate                         Status   Path
-----------------                         ------   ----
6CD73EC81635E567CE8DD2237EEAF4CF2373613F  Valid    bs-windows-x64.exe
```

The signing certificate is valid for only a few days, so its thumbprint
(`SignerCertificate`) and issuing CA differ from release to release. The signature is
countersigned with a Microsoft timestamp, so it remains valid after the
certificate expires.

A platform signature shows who signed the file, not that it is the one
released. Verify the release signature as above.

## 4. Running a build

On Linux and macOS, make the build executable, and rename it if
convenient:

```
$ chmod +x bs-linux-x64
$ mv bs-linux-x64 bs
```

A browser does not keep a file's executable permission, so this is needed
once for each download.

On macOS, run the build from Terminal, as above. It is a command-line
program, so macOS does not open it from Finder, and double-clicking it
shows "Apple could not verify ... is free of malware" for any such
program. On Windows, run it from a command prompt or PowerShell.

Then continue from [Quick Start §2](../start/index#2-sync).
