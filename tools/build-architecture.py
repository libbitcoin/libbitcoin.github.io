"""Render each section's <section>/md/*.md into <section>/*.html using the site chrome.

Usage: python tools/build-architecture.py [--mermaid URL]

The anti-mirror script and the logo are lifted from computation.html so
the pages share one copy of each. Mermaid diagrams are emitted as
<div class="mermaid"> and rendered client-side by mermaid.min.js.
"""
import html
import json
import os
import posixpath
import re
import sys
from html.parser import HTMLParser

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.path.join(ROOT, "computation.html")
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"
MERMAID_SRI = "sha384-rbtjAdnIQE/aQJGEgXrVUlMibdfTSa4PQju4HDhN3sR2PmaKFzhEafuePsl9H/9I"

SITE_MENU = [
    ("index.html", "Home"),
    ("Getting Started", [
        ("download/index.html", "Download"),
        ("start/index.html", "Quick Start"),
        ("building/platforms.html", "Platform Coverage"),
        ("configuration/public.html", "Community Servers"),
        ("building/status.html", "Build Status"),
        ("building/index.html", "Building"),
        ("packages/index.html", "Packages"),
        ("versions/index.html", "Versions and Migration"),
    ]),
    ("Configuration", [
        ("configuration/index.html", "Overview"),
        ("configuration/command-line.html", "Command Line"),
        ("configuration/file.html", "Configuration File"),
        ("configuration/setups.html", "Common Setups"),
        ("configuration/ports.html", "Conventional Ports"),
        ("configuration/store.html", "Store Settings"),
        ("configuration/migration.html", "Store Migration"),
        ("configuration/forks.html", "Soft Forks"),
        ("configuration/services.html", "Service Settings"),
        ("configuration/performance.html", "Performance Settings"),
        ("configuration/reference.html", "Settings Reference"),
        ("configuration/bx.html", "BX Settings"),
    ]),
    ("Performance", [
        ("sync.html", "Synchronize"),
        ("footprint.html", "Footprint"),
        ("computation.html", "Computation"),
        ("interface-performance.html", "Interfaces"),
        ("mining.html", "Mining"),
    ]),
    ("Architecture", [
        ("architecture/index.html", "Overview"),
        ("architecture/system/index.html", "System"),
        ("architecture/database/index.html", "Database"),
        ("architecture/network/index.html", "Network"),
        ("architecture/node/index.html", "Node"),
        ("architecture/server/index.html", "Server"),
        ("architecture/explorer/index.html", "Explorer"),
        ("architecture/build/index.html", "Build"),
        ("architecture/test/index.html", "Test"),
    ]),
    ("Server", [
        ("interfaces.html", "BS Interfaces"),
        ("interfaces/admin.html", "Admin Console"),
        ("interfaces/native.html", "Native REST"),
        ("interfaces/electrum.html", "Electrum"),
        ("interfaces/sparrow.html", "Sparrow"),
        ("interfaces/p2p.html", "Bitcoin P2P"),
        ("interfaces/bitcoind-rpc.html", "Bitcoind JSON-RPC"),
        ("interfaces/bitcoind-rest.html", "Bitcoind REST"),
        ("interfaces/zeromq.html", "ZMQ"),
        ("interfaces/btcd.html", "BTCD"),
        ("interfaces/esplora.html", "Esplora"),
        ("interfaces/stratum-v1.html", "Stratum v1"),
        ("interfaces/stratum-v2.html", "Stratum v2"),
        ("interfaces/stratum-local.html", "Stratum Local"),
        ("interfaces/accounting.html", "Accounting"),
        ("interfaces/statsd.html", "StatsD"),
        ("interfaces/monitoring.html", "Monitoring"),
        ("interfaces/clients.html", "Client Compatibility"),
        ("interfaces/deviations.html", "Standards Deviations"),
    ]),
    ("Client", [
        ("client/commands.html", "BX Commands"),
    ]),
    ("Developers", [
        ("developers/index.html", "Overview"),
        ("lib/index.html", "Libraries"),
        ("developers/contributing.html", "Contributing"),
        ("developers/style.html", "Style Guide"),
        ("developers/testing.html", "Test Practices"),
        ("proposals/index.html", "Proposals"),
        ("developers/wallets.html", "Wallets"),
    ]),
    ("About", [
        ("about.html", "Overview"),
        ("news/index.html", "News"),
        ("firsts.html", "Firsts"),
    ]),
]

SELECTOR_RELEASE = "v4.0.10784"
SELECTORS = {
    "selector-linux-x64": "2b8106693151c29565eab736cd71c1a3b41080f6254e4b94d82746c93942435f",
    "selector-linux-arm64": "4f60b4a9e9d0deb229199be65aeeba6f5a454c96c26d3fa120713b7b33fbcda3",
    "selector-macos-x64": "235f8bbb16ce8fea75685335ae786900c59f8d3a9096cfb0a00a096b20f25784",
    "selector-macos-arm64": "cc72e31adb783d534e8af8b0c3a2bdb29d88c9f996c43509f3b5799c8cf808de",
    "selector-windows-x64.exe": "651120e2ccaf497a9abafac1e42134e430618ce7add4145bd61a076a784cfc27",
    "selector-windows-arm64.exe": "4d2d2b259b6b575f58b0abc2aa50c281ed4ef32d5833de3a82b122c1be390f90",
}
BX_RELEASE = "v4.0.2995"
BX_BUILDS = {
    "bx-linux-x64": "07d3735370c61e1cd7f393fd46d99b71286b28bf698907890700302926dc442e",
    "bx-linux-arm64": "27e195f02cdd1da2f452214d04f81c931104b7baec63f6fcfd6cb31575f9f6db",
    "bx-macos-x64": "0bb08a0a23bbbe7866007e007a1b02bca68b6b23f03215a78f6fd61034fe47cd",
    "bx-macos-arm64": "792ddd42dccce75d39c0e9eacb0c968627d929b49ab940badf405b404b41b377",
    "bx-windows-x64.exe": "6ab3574bcc8beaafcf0073cb37c9795ca19d92dd7a91789f24e84e99ddfd54ff",
    "bx-windows-arm64.exe": "f6bc30caa075599fa5d48e3d2b1501803a41384c961c3fc8fb3d6fffdc20cc9b",
}
HASH_ICON = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M6 2 4.5 14M11.5 2 10 14M2.5 5.5h12M1.5 10.5h12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
SIGNATURE_ICON = '<svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><circle cx="5" cy="8" r="3" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 8h7M12.5 8v3M15 8v2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>'
OS_ICONS_LICENSE = '<!-- OS icons: Font Awesome Free 6.7.2, CC BY 4.0, https://fontawesome.com/license/free -->'
OS_ICONS = {
    'Linux': '<svg viewBox="0 0 448 512" width="36" height="36" fill="currentColor" role="img" aria-label="Linux"><path d="M220.8 123.3c1 .5 1.8 1.7 3 1.7 1.1 0 2.8-.4 2.9-1.5.2-1.4-1.9-2.3-3.2-2.9-1.7-.7-3.9-1-5.5-.1-.4.2-.8.7-.6 1.1.3 1.3 2.3 1.1 3.4 1.7zm-21.9 1.7c1.2 0 2-1.2 3-1.7 1.1-.6 3.1-.4 3.5-1.6.2-.4-.2-.9-.6-1.1-1.6-.9-3.8-.6-5.5.1-1.3.6-3.4 1.5-3.2 2.9.1 1 1.8 1.5 2.8 1.4zM420 403.8c-3.6-4-5.3-11.6-7.2-19.7-1.8-8.1-3.9-16.8-10.5-22.4-1.3-1.1-2.6-2.1-4-2.9-1.3-.8-2.7-1.5-4.1-2 9.2-27.3 5.6-54.5-3.7-79.1-11.4-30.1-31.3-56.4-46.5-74.4-17.1-21.5-33.7-41.9-33.4-72C311.1 85.4 315.7.1 234.8 0 132.4-.2 158 103.4 156.9 135.2c-1.7 23.4-6.4 41.8-22.5 64.7-18.9 22.5-45.5 58.8-58.1 96.7-6 17.9-8.8 36.1-6.2 53.3-6.5 5.8-11.4 14.7-16.6 20.2-4.2 4.3-10.3 5.9-17 8.3s-14 6-18.5 14.5c-2.1 3.9-2.8 8.1-2.8 12.4 0 3.9.6 7.9 1.2 11.8 1.2 8.1 2.5 15.7.8 20.8-5.2 14.4-5.9 24.4-2.2 31.7 3.8 7.3 11.4 10.5 20.1 12.3 17.3 3.6 40.8 2.7 59.3 12.5 19.8 10.4 39.9 14.1 55.9 10.4 11.6-2.6 21.1-9.6 25.9-20.2 12.5-.1 26.3-5.4 48.3-6.6 14.9-1.2 33.6 5.3 55.1 4.1.6 2.3 1.4 4.6 2.5 6.7v.1c8.3 16.7 23.8 24.3 40.3 23 16.6-1.3 34.1-11 48.3-27.9 13.6-16.4 36-23.2 50.9-32.2 7.4-4.5 13.4-10.1 13.9-18.3.4-8.2-4.4-17.3-15.5-29.7zM223.7 87.3c9.8-22.2 34.2-21.8 44-.4 6.5 14.2 3.6 30.9-4.3 40.4-1.6-.8-5.9-2.6-12.6-4.9 1.1-1.2 3.1-2.7 3.9-4.6 4.8-11.8-.2-27-9.1-27.3-7.3-.5-13.9 10.8-11.8 23-4.1-2-9.4-3.5-13-4.4-1-6.9-.3-14.6 2.9-21.8zM183 75.8c10.1 0 20.8 14.2 19.1 33.5-3.5 1-7.1 2.5-10.2 4.6 1.2-8.9-3.3-20.1-9.6-19.6-8.4.7-9.8 21.2-1.8 28.1 1 .8 1.9-.2-5.9 5.5-15.6-14.6-10.5-52.1 8.4-52.1zm-13.6 60.7c6.2-4.6 13.6-10 14.1-10.5 4.7-4.4 13.5-14.2 27.9-14.2 7.1 0 15.6 2.3 25.9 8.9 6.3 4.1 11.3 4.4 22.6 9.3 8.4 3.5 13.7 9.7 10.5 18.2-2.6 7.1-11 14.4-22.7 18.1-11.1 3.6-19.8 16-38.2 14.9-3.9-.2-7-1-9.6-2.1-8-3.5-12.2-10.4-20-15-8.6-4.8-13.2-10.4-14.7-15.3-1.4-4.9 0-9 4.2-12.3zm3.3 334c-2.7 35.1-43.9 34.4-75.3 18-29.9-15.8-68.6-6.5-76.5-21.9-2.4-4.7-2.4-12.7 2.6-26.4v-.2c2.4-7.6.6-16-.6-23.9-1.2-7.8-1.8-15 .9-20 3.5-6.7 8.5-9.1 14.8-11.3 10.3-3.7 11.8-3.4 19.6-9.9 5.5-5.7 9.5-12.9 14.3-18 5.1-5.5 10-8.1 17.7-6.9 8.1 1.2 15.1 6.8 21.9 16l19.6 35.6c9.5 19.9 43.1 48.4 41 68.9zm-1.4-25.9c-4.1-6.6-9.6-13.6-14.4-19.6 7.1 0 14.2-2.2 16.7-8.9 2.3-6.2 0-14.9-7.4-24.9-13.5-18.2-38.3-32.5-38.3-32.5-13.5-8.4-21.1-18.7-24.6-29.9s-3-23.3-.3-35.2c5.2-22.9 18.6-45.2 27.2-59.2 2.3-1.7.8 3.2-8.7 20.8-8.5 16.1-24.4 53.3-2.6 82.4.6-20.7 5.5-41.8 13.8-61.5 12-27.4 37.3-74.9 39.3-112.7 1.1.8 4.6 3.2 6.2 4.1 4.6 2.7 8.1 6.7 12.6 10.3 12.4 10 28.5 9.2 42.4 1.2 6.2-3.5 11.2-7.5 15.9-9 9.9-3.1 17.8-8.6 22.3-15 7.7 30.4 25.7 74.3 37.2 95.7 6.1 11.4 18.3 35.5 23.6 64.6 3.3-.1 7 .4 10.9 1.4 13.8-35.7-11.7-74.2-23.3-84.9-4.7-4.6-4.9-6.6-2.6-6.5 12.6 11.2 29.2 33.7 35.2 59 2.8 11.6 3.3 23.7.4 35.7 16.4 6.8 35.9 17.9 30.7 34.8-2.2-.1-3.2 0-4.2 0 3.2-10.1-3.9-17.6-22.8-26.1-19.6-8.6-36-8.6-38.3 12.5-12.1 4.2-18.3 14.7-21.4 27.3-2.8 11.2-3.6 24.7-4.4 39.9-.5 7.7-3.6 18-6.8 29-32.1 22.9-76.7 32.9-114.3 7.2zm257.4-11.5c-.9 16.8-41.2 19.9-63.2 46.5-13.2 15.7-29.4 24.4-43.6 25.5s-26.5-4.8-33.7-19.3c-4.7-11.1-2.4-23.1 1.1-36.3 3.7-14.2 9.2-28.8 9.9-40.6.8-15.2 1.7-28.5 4.2-38.7 2.6-10.3 6.6-17.2 13.7-21.1.3-.2.7-.3 1-.5.8 13.2 7.3 26.6 18.8 29.5 12.6 3.3 30.7-7.5 38.4-16.3 9-.3 15.7-.9 22.6 5.1 9.9 8.5 7.1 30.3 17.1 41.6 10.6 11.6 14 19.5 13.7 24.6zM173.3 148.7c2 1.9 4.7 4.5 8 7.1 6.6 5.2 15.8 10.6 27.3 10.6 11.6 0 22.5-5.9 31.8-10.8 4.9-2.6 10.9-7 14.8-10.4s5.9-6.3 3.1-6.6-2.6 2.6-6 5.1c-4.4 3.2-9.7 7.4-13.9 9.8-7.4 4.2-19.5 10.2-29.9 10.2s-18.7-4.8-24.9-9.7c-3.1-2.5-5.7-5-7.7-6.9-1.5-1.4-1.9-4.6-4.3-4.9-1.4-.1-1.8 3.7 1.7 6.5z"/></svg>',
    'macOS': '<svg viewBox="0 0 384 512" width="36" height="36" fill="currentColor" role="img" aria-label="macOS"><path d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47.2-41.7-84.7-44.6-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76.4-19.7C63.3 141.2 4 184.8 4 273.5q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9zm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z"/></svg>',
    'Windows': '<svg viewBox="0 0 448 512" width="36" height="36" fill="currentColor" role="img" aria-label="Windows"><path d="M0 93.7l183.6-25.3v177.4H0V93.7zm0 324.6l183.6 25.3V268.4H0v149.9zm203.8 28L448 480V268.4H203.8v177.9zm0-380.6v180.1H448V32L203.8 65.7z"/></svg>',
}


def platforms_table(repo, tag, prefix, hashes, caption):
    base = "https://github.com/libbitcoin/%s/releases" % repo
    rows = []
    for icon, name, ext in (("linux", "Linux", ""), ("macos", "macOS", ""), ("windows", "Windows", ".exe")):
        cells = ['<td>%s</td><td>%s</td>' % (OS_ICONS[name], name)]
        for arch in ("x64", "arm64"):
            file = "%s-%s-%s%s" % (prefix, icon, arch, ext)
            cells.append(
                '<td><a href="%(base)s/download/%(tag)s/%(file)s"><code>%(file)s</code></a></td>'
                '<td class="verify"><a href="%(base)s/tag/%(tag)s" title="SHA-256 %(hash)s" aria-label="SHA-256 of %(file)s">%(hash_icon)s</a>'
                '<a href="%(base)s/download/%(tag)s/%(file)s.asc" title="Signature" aria-label="Signature of %(file)s">%(sig_icon)s</a></td>'
                % dict(base=base, tag=tag, file=file, hash=hashes[file], hash_icon=HASH_ICON, sig_icon=SIGNATURE_ICON))
        rows.append("<tr>%s</tr>" % "".join(cells))
    return '<table class="platforms">\n<caption>%s</caption>\n%s\n</table>' % (caption, "\n".join(rows))


def platforms():
    return "%s\n%s\n%s" % (OS_ICONS_LICENSE,
        platforms_table("libbitcoin-system", SELECTOR_RELEASE, "selector", SELECTORS,
            '<strong>Bitcoin Server</strong> (bs): the <code>selector</code> names the build for your CPU'),
        platforms_table("libbitcoin-explorer", BX_RELEASE, "bx", BX_BUILDS,
            '<strong>Bitcoin Explorer</strong> (bx): one build for each platform'))


SECTIONS = {
    "architecture": {
        "title": "Architecture Overview",
        "h1": "Architecture Overview",
        "description": "How the libbitcoin libraries of Bitcoin Server (bs) fit together: the stack, the node, the store and the server.",
        "lede": "How the libraries of <strong>Bitcoin Server</strong> (bs) fit together:\n      the stack, the node, the store and the server.",
        "foot": "",
        "pages": [
            ("index", "Architecture Overview"),
        ],
    },
    "architecture/system": {
        "title": "System Architecture",
        "h1": "System Architecture",
        "description": "Architecture of libbitcoin-system: chain, config, crypto, hash, machine, math, radix, stream, streamers, unicode and wallet.",
        "lede": "Architecture of <strong>libbitcoin-system</strong>:\n      chain, config, crypto, hash, machine, math, radix, stream,\n      streamers, unicode and wallet.",
        "foot": "",
        "pages": [
            ("index", "System"),
            ("chain", "Chain"),
            ("config", "Config"),
            ("crypto", "Crypto"),
            ("hash", "Hash"),
            ("machine", "Machine"),
            ("math", "Math"),
            ("radix", "Radix"),
            ("stream", "Stream"),
            ("streamers", "Streamers"),
            ("unicode", "Unicode"),
            ("wallet", "Wallet"),
        ],
    },
    "architecture/network": {
        "title": "Network Architecture",
        "h1": "Network Architecture",
        "description": "Architecture of libbitcoin-network: net, sessions, channels and protocols, threading, transports and configuration.",
        "lede": "Architecture of <strong>libbitcoin-network</strong>:\n      net, sessions, channels and protocols, threading, transports and configuration.",
        "foot": "",
        "pages": [
            ("index", "Network Architecture"),
        ],
    },
    "architecture/server": {
        "title": "Server Architecture",
        "h1": "Server Architecture",
        "description": "Architecture of libbitcoin-server: the server node, interface sessions, channels and protocols, requests, responses and notifications.",
        "lede": "Architecture of <strong>libbitcoin-server</strong>:\n      the server node, interface sessions, channels and protocols, requests,\n      responses and notifications.",
        "foot": "",
        "pages": [
            ("index", "Server Architecture"),
        ],
    },
    "architecture/explorer": {
        "title": "Explorer Architecture",
        "h1": "Explorer Architecture",
        "description": "Architecture of libbitcoin-explorer: the command model, generation, parsing and output.",
        "lede": "Architecture of <strong>libbitcoin-explorer</strong>:\n      the command model, generation, parsing and output.",
        "foot": "",
        "pages": [
            ("index", "Explorer Architecture"),
        ],
    },
    "architecture/test": {
        "title": "Test Architecture",
        "h1": "Test Architecture",
        "description": "How libbitcoin is tested: testability without test hooks, kinds of test, reference vectors, continuous integration and coverage.",
        "lede": "How <strong>libbitcoin</strong> is tested: testability, kinds of test,\n      reference vectors, continuous integration and coverage.",
        "foot": "",
        "pages": [
            ("index", "Test Architecture"),
        ],
    },
    "architecture/build": {
        "title": "Build Architecture",
        "h1": "Build Architecture",
        "description": "Architecture of the libbitcoin build: the model, the generator, the generated build files, options, install scripts and CI.",
        "lede": "Architecture of the <strong>libbitcoin</strong> build:\n      the model, the generator, the generated build files, options, install scripts and CI.",
        "foot": "",
        "pages": [
            ("index", "Build Architecture"),
            ("deterministic", "Deterministic builds"),
            ("release", "Release builds"),
            ("selection", "Build selection"),
            ("packaging", "Packaging"),
        ],
    },
    "architecture/node": {
        "title": "Node Architecture",
        "h1": "Node Architecture",
        "description": "Source-anchored architecture documentation for libbitcoin-node: chasers, the event bus, sessions and peer protocols.",
        "lede": "Source-anchored architecture documentation for <strong>libbitcoin-node</strong>:\n      the chasers, the event bus, sessions and peer protocols.",
        "foot": 'Adapted from the libbitcoin-node wiki architecture pages by <a href="https://github.com/rsantacroce">rsantacroce</a>.',
        "pages": [
            ("index", "Node"),
            ("overview", "Overview"),
            ("event-bus", "Event bus"),
            ("header-chaser", "Header chaser"),
            ("download-chaser", "Download chaser"),
            ("validation-chaser", "Validation chaser"),
            ("confirmation-chaser", "Confirmation chaser"),
            ("sessions-and-protocols", "Sessions and protocols"),
            ("header-protocols", "Header protocols"),
            ("block-out-protocols", "Block out protocols"),
            ("filter-out-protocol", "Filter out protocol"),
            ("transaction-protocols", "Transaction protocols"),
            ("transaction-chaser", "Transaction chaser"),
            ("periphery-chasers", "Periphery chasers"),
        ],
    },
    "architecture/node/pool": {
        "title": "Transaction Pool",
        "h1": "Transaction Pool",
        "description": "Design of the libbitcoin-node transaction pool: the pool model, transaction states, conflicts and wallet queries.",
        "lede": "Design of the <strong>libbitcoin-node</strong> transaction pool:\n      the pool model, transaction states, conflicts and wallet queries.",
        "foot": "",
        "pages": [
            ("index", "Transaction Pool"),
        ],
    },
    "architecture/node/relay": {
        "title": "Transaction Relay",
        "h1": "Transaction Relay",
        "description": "Design of libbitcoin-node transaction relay: announcing, requesting and serving pooled transactions.",
        "lede": "Design of <strong>libbitcoin-node</strong> transaction relay:\n      announcing, requesting and serving pooled transactions.",
        "foot": "",
        "pages": [
            ("index", "Transaction Relay"),
        ],
    },
    "architecture/node/fees": {
        "title": "Fee Estimation",
        "h1": "Fee Estimation",
        "description": "Design of libbitcoin-node fee estimation: sources, modes, targets and the pool projection.",
        "lede": "Design of <strong>libbitcoin-node</strong> fee estimation:\n      sources, modes, targets and the pool projection.",
        "foot": "",
        "pages": [
            ("index", "Fee Estimation"),
        ],
    },
    "architecture/node/template": {
        "title": "Template Generation",
        "h1": "Template Generation",
        "description": "Design of libbitcoin-node block template generation: projection, selection, updates and interfaces.",
        "lede": "Design of <strong>libbitcoin-node</strong> block template generation:\n      projection, selection, updates and interfaces.",
        "foot": "",
        "pages": [
            ("index", "Template Generation"),
        ],
    },
    "architecture/database": {
        "title": "Database Architecture",
        "h1": "Database Architecture",
        "description": "Source-anchored architecture documentation for libbitcoin-database: heads, bodies, maps, tables, the memory-mapped store and queries.",
        "lede": "Source-anchored architecture documentation for <strong>libbitcoin-database</strong>:\n      heads, bodies, maps, tables, the memory-mapped store and queries.",
        "foot": "",
        "pages": [
            ("index", "Database"),
            ("overview", "Overview"),
            ("reliability", "Reliability"),
            ("primitives", "Primitives"),
            ("tables", "Tables"),
            ("storage", "Storage"),
            ("memory", "Memory"),
            ("queries", "Queries"),
        ],
    },
    "client": {
        "title": "BX Commands",
        "h1": "Client",
        "description": "Bitcoin Explorer (bx): the libbitcoin command line client and its commands.",
        "lede": "<strong>Bitcoin Explorer</strong> (bx): the libbitcoin command line\n      client and its commands.",
        "foot": "",
        "pages": [
            ("commands", "BX Commands"),
        ],
    },
    "developers": {
        "title": "Developers",
        "h1": "Developers",
        "description": "The libbitcoin C++ libraries, from Bitcoin primitives to a complete server.",
        "lede": "The libbitcoin C++ libraries, from Bitcoin primitives\n      to a complete server.",
        "foot": "",
        "pages": [
            ("index", "Developers"),
            ("contributing", "Contributing"),
            ("style", "Style guide"),
            ("testing", "Test practices"),
            ("wallets", "Wallets"),
        ],
    },
    "lib": {
        "title": "Libraries",
        "h1": "Libraries",
        "description": "The libbitcoin libraries: system, database, network, node, server and explorer, and the build.",
        "lede": "The <strong>libbitcoin</strong> libraries: system, database,\n      network, node, server and explorer, and the build.",
        "foot": "",
        "pages": [
            ("index", "Libraries"),
            ("system", "System"),
            ("database", "Database"),
            ("network", "Network"),
            ("node", "Node"),
            ("server", "Server"),
            ("explorer", "Explorer"),
            ("build", "Build"),
        ],
    },
    "download": {
        "title": "Download",
        "h1": "Download",
        "description": "Download Bitcoin Server (bs) and Bitcoin Explorer (bx): selecting a build for your hardware and verifying its signature.",
        "lede": "Download <strong>Bitcoin Server</strong> (bs) and <strong>Bitcoin\n      Explorer</strong> (bx): selecting a build for your hardware and\n      verifying its signature.",
        "top": platforms(),
        "foot": "",
        "pages": [
            ("index", "Download"),
        ],
    },
    "packages": {
        "title": "Packages",
        "h1": "Packages",
        "description": "Getting Bitcoin Server (bs): from a package manager, as a signed download, or built from source.",
        "lede": "Getting <strong>Bitcoin Server</strong> (bs): from a package manager,\n      as a signed download, or built from source.",
        "foot": "",
        "pages": [
            ("index", "Packages"),
        ],
    },
    "versions": {
        "title": "Versions and Migration",
        "h1": "Versions and Migration",
        "description": "Bitcoin Server (bs) releases, what a version number implies, and store migration between versions.",
        "lede": "<strong>Bitcoin Server</strong> (bs) releases, what a version\n      number implies, and store migration between versions.",
        "foot": "",
        "pages": [
            ("index", "Versions and Migration"),
        ],
    },
    "news": {
        "title": "News",
        "h1": "News",
        "description": "Announcements of Bitcoin Server (bs), Bitcoin Explorer (bx) and the libbitcoin libraries.",
        "lede": "",
        "menu": False,
        "foot": "",
        "pages": [
            ("index", "News"),
        ],
    },
    "proposals": {
        "title": "Proposals",
        "h1": "Proposals",
        "description": "Proposals of the libbitcoin project.",
        "lede": "Proposals of the libbitcoin project.",
        "foot": "",
        "draft": True,
        "pages": [
            ("index", "Proposals"),
            ("panic", "Post-AI Newly Integrated Crypto [PANIC]"),
            ("narrowcast", "Narrowcast Transaction Relay"),
            ("template", "Template"),
        ],
    },
    "security": {
        "title": "Vulnerability Reporting",
        "h1": "Vulnerability Reporting",
        "description": "How to report a vulnerability in Bitcoin Server (bs), Bitcoin Explorer (bx) or the libbitcoin libraries.",
        "lede": "How to report a vulnerability in <strong>Bitcoin Server</strong> (bs),\n      <strong>Bitcoin Explorer</strong> (bx) or the libbitcoin libraries.",
        "foot": "",
        "pages": [
            ("index", "Vulnerability Reporting"),
        ],
    },
    "start": {
        "title": "Quick Start",
        "h1": "Quick Start",
        "description": "Build Bitcoin Server (bs), sync the chain, and serve wallets and a block explorer.",
        "lede": "Build <strong>Bitcoin Server</strong> (bs), sync the chain,\n      and serve wallets and a block explorer.",
        "foot": "",
        "pages": [
            ("index", "Quick Start"),
        ],
    },
    "configuration": {
        "title": "Configuration",
        "h1": "Configuration",
        "description": "Configuring Bitcoin Server (bs): the command line, the configuration file, common setups, ports, services, performance, the store and the test chains.",
        "lede": "Configuring <strong>Bitcoin Server</strong> (bs):\n      the command line, the configuration file, common setups, ports,\n      services, performance, the store and the test chains.",
        "foot": "",
        "pages": [
            ("index", "Overview"),
            ("command-line", "Command Line"),
            ("file", "Configuration File"),
            ("setups", "Common Setups"),
            ("ports", "Conventional Ports"),
            ("public", "Community Servers"),
            ("store", "Store Settings"),
            ("migration", "Store Migration"),
            ("forks", "Soft Forks"),
            ("services", "Service Settings"),
            ("performance", "Performance Settings"),
            ("reference", "Settings Reference"),
            ("bx", "BX Settings"),
            ("testnet3", "Testnet3"),
            ("testnet4", "Testnet4"),
            ("testnet5", "Testnet5"),
            ("signet", "Signet"),
            ("regtest", "Regtest"),
        ],
    },
    "building": {
        "title": "Building",
        "h1": "Building",
        "description": "Building Bitcoin Server (bs) and Bitcoin Explorer (bx) on Linux, macOS and Windows: build options, toolchains, libbitcoin-build, platform coverage and build status.",
        "lede": "Building <strong>Bitcoin Server</strong> (bs) and <strong>Bitcoin Explorer</strong> (bx)\n      on Linux, macOS and Windows:\n      build options, toolchains, libbitcoin-build, platform\n      coverage and build status.",
        "foot": "",
        "pages": [
            ("index", "Building"),
            ("linux", "Linux"),
            ("macos", "macOS"),
            ("windows", "Windows"),
            ("options", "Build options"),
            ("toolchains", "Toolchains"),
            ("libbitcoin-build", "libbitcoin-build"),
            ("platforms", "Platform Coverage"),
            ("status", "Build Status"),
        ],
    },
    "interfaces": {
        "title": "Interfaces",
        "h1": "Interfaces",
        "description": "Reference documentation for each interface served by Bitcoin Server (bs): calling patterns, examples and responses.",
        "lede": "Reference documentation for each interface served by <strong>Bitcoin Server</strong> (bs):\n      calling patterns, examples and responses.",
        "foot": "",
        "pages": [
            ("index", "Interfaces"),
            ("admin", "Admin Console"),
            ("native", "Native REST"),
            ("electrum", "Electrum"),
            ("sparrow", "Sparrow"),
            ("p2p", "Bitcoin P2P"),
            ("bitcoind-rpc", "Bitcoind JSON-RPC"),
            ("bitcoind-rest", "Bitcoind REST"),
            ("zeromq", "ZMQ"),
            ("btcd", "BTCD"),
            ("esplora", "Esplora"),
            ("stratum-v1", "Stratum v1"),
            ("stratum-v2", "Stratum v2"),
            ("stratum-local", "Stratum Local"),
            ("accounting", "Accounting"),
            ("statsd", "StatsD"),
            ("monitoring", "Monitoring"),
            ("clients", "Client Compatibility"),
            ("deviations", "Standards Deviations"),
        ],
    },
}

STYLE = """
  :root {
    color-scheme: dark;
    --paper: #272822; --surface: #1f211c;
    --ink: #ededed; --ink-2: #cfcfcf; --ink-3: #6a7282;
    --rule: #3a3c33; --rule-soft: #2e302a;
    --accent: #c85637; --heading: #ffa022; --proposed: #66d9ef;
    --yes: #00bb7f; --partial: #ffa022; --pending: #4f8dff;
    --rejected: #ff2357; --scope: #6a7282;
    --mono: ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace;
    --sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
    --shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 24px -16px rgba(0,0,0,.8);
  }
  html { scrollbar-gutter: stable; }
  body { background: var(--paper); color: var(--ink); font-family: var(--sans); font-size: 15px; line-height: 1.55; -webkit-font-smoothing: antialiased; }
  .wrap { max-width: 1120px; margin: 0 auto; padding: 0 24px 96px; }
  .logo { width: 132px; height: auto; display: block; }
  .mast { padding: 56px 0 28px; border-bottom: 2px solid var(--ink); display: flex; flex-direction: column; gap: 14px; }
  .mast > a { align-self: flex-start; text-decoration: none; }
  .eyebrow { font-family: var(--mono); font-size: 11px; letter-spacing: .18em; text-transform: uppercase; color: var(--accent); font-weight: 600; }
  h1 { color: var(--heading); font-family: var(--mono); font-size: clamp(28px, 4.4vw, 44px); font-weight: 600; letter-spacing: -.02em; line-height: 1.1; text-wrap: balance; margin: 0; }
  .lede { max-width: 66ch; color: var(--ink-2); font-size: 16px; }
  .lede strong { color: var(--ink); font-weight: 600; }
  a { color: var(--accent); }
  :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .menu { display: flex; flex-wrap: wrap; gap: 6px 18px; margin: 0 0 28px; padding: 10px 0; border-top: 1px solid var(--rule-soft); border-bottom: 1px solid var(--rule-soft); font-family: var(--mono); font-size: 12px; letter-spacing: .08em; text-transform: uppercase; }
  .menu a { color: var(--ink-2); text-decoration: none; }
  .menu a:hover, .menu a:focus { color: var(--heading); }
  .menu a.here { color: var(--heading); }
  .mast .menu.site { margin: 0; }
  .mast + .menu { border-top: 0; }
  .menu.site { align-items: center; }
  .drop { position: relative; }
  .drop > summary { list-style: none; cursor: pointer; color: var(--ink-2); }
  .drop > summary::-webkit-details-marker { display: none; }
  .drop > summary::after { content: " ▾"; }
  .drop > summary:hover, .drop[open] > summary, .drop.here > summary { color: var(--heading); }
  .drop > div { position: absolute; top: calc(100% + 10px); left: -14px; z-index: 20; display: flex; flex-direction: column; gap: 10px; width: max-content; padding: 12px 14px; background: var(--surface); border: 1px solid var(--rule); border-radius: 3px; box-shadow: var(--shadow); }
  .drop > div a.sub { padding-left: 14px; }
  .foot { border-top: 2px solid var(--ink); padding-top: 20px; margin-top: 48px; color: var(--ink-2); font-size: 13.5px; max-width: 72ch; display: flex; flex-direction: column; gap: 10px; }
  .pager { display: flex; justify-content: space-between; gap: 18px; margin: 40px 0 0; font-family: var(--mono); font-size: 12.5px; }

  .doc p, .doc ul, .doc ol, .doc blockquote, .doc h2, .doc h3, .doc h4 { max-width: 86ch; }
  .doc h2 { color: var(--heading); font-family: var(--mono); font-size: 20px; font-weight: 600; letter-spacing: -.015em; margin: 44px 0 12px; scroll-margin-top: 16px; }
  .doc h3 { color: var(--heading); font-family: var(--mono); font-size: 15.5px; font-weight: 600; margin: 30px 0 10px; scroll-margin-top: 16px; }
  .doc h4 { color: var(--ink); font-family: var(--mono); font-size: 14px; font-weight: 600; margin: 22px 0 8px; scroll-margin-top: 16px; }
  .doc .anchor { margin-left: .45em; color: var(--ink-3); text-decoration: none; opacity: 0; transition: opacity .15s; }
  .doc h2:hover .anchor, .doc h3:hover .anchor, .doc h4:hover .anchor, .doc h5:hover .anchor, .doc h6:hover .anchor, .doc .anchor:focus { opacity: 1; }
  .doc .anchor:hover { color: var(--accent); }
  @media (hover: none) { .doc .anchor { opacity: .6; } }
  .doc p { margin: 0 0 14px; }
  .doc ul, .doc ol { margin: 0 0 14px; padding-left: 26px; }
  .doc li { margin: 3px 0; }
  .doc li::marker { color: var(--ink-3); }
  .doc hr { border: 0; border-top: 1px solid var(--rule-soft); margin: 36px 0; }
  .doc code { font-family: var(--mono); font-size: 12.5px; color: #d9ad6a; background: var(--surface); border: 1px solid var(--rule); border-radius: 2px; padding: 0 4px; overflow-wrap: anywhere; }
  .doc pre { background: var(--surface); border: 1px solid #c856374d; border-radius: 3px; padding: 12px 14px; margin: 0 0 18px; overflow-x: auto; font-family: var(--mono); font-size: 12.5px; line-height: 1.5; color: var(--ink); }
  .doc pre code { background: none; border: 0; padding: 0; font-size: inherit; color: inherit; }
  .doc pre.console { font-family: "Cascadia Mono", Consolas, "Lucida Console", monospace; font-size: 13px; line-height: 1.35; }
  .doc pre code .comment { color: var(--ink-3); }
  .doc pre code .section { color: var(--heading); }
  .codebox { position: relative; }
  .copy { position: absolute; top: 8px; right: 8px; padding: 5px; line-height: 0; color: var(--ink-3); background: var(--surface); border: 1px solid var(--rule); border-radius: 3px; cursor: pointer; }
  .copy:hover, .copy:focus-visible { color: var(--heading); }
  .copy.done { color: var(--heading); border-color: var(--heading); }
  .hljs-keyword, .hljs-built_in, .hljs-meta, .hljs-type { color: #d0704f; }
  .hljs-literal, .hljs-number { color: #e39a4c; }
  .hljs-string { color: #d9ad6a; }
  .hljs-attr { color: var(--ink); }
  .hljs-tag { color: var(--ink-2); }
  .hljs-name { color: #d0704f; }
  .hljs-tag .hljs-attr { color: #f0bd6e; }
  .hljs-title, .hljs-title.function_, .hljs-params { color: #f0bd6e; }
  .hljs-comment { color: var(--ink-3); }
  .hljs-punctuation, .hljs-operator { color: var(--ink-2); }
  .doc pre.console code { font-family: inherit; }
  .doc .download, .doc .button { margin: 8px 0 32px; }
  .doc .download a, .doc .button a { display: inline-block; padding: 18px 40px; background: var(--heading); color: #1a1a19; font-family: var(--mono); font-size: 20px; font-weight: 700; letter-spacing: .04em; text-decoration: none; border-radius: 4px; box-shadow: 0 2px 0 var(--accent); }
  .doc .download a:hover, .doc .download a:focus, .doc .button a:hover, .doc .button a:focus { background: #ffb44d; text-decoration: none; }
  .doc .download a::before { content: "↓  "; }
  .doc .banner { margin: 0 0 24px; padding: 14px 18px; border: 1px solid var(--accent); border-radius: 3px; background: var(--surface); color: var(--ink); }
  .doc .banner strong { color: var(--heading); }
  .doc blockquote { margin: 0 0 18px; padding: 10px 16px; border-left: 3px solid var(--accent); background: var(--surface); color: var(--ink-2); border-radius: 0 3px 3px 0; }
  .doc blockquote p:last-child { margin-bottom: 0; }
  .doc blockquote strong { color: var(--ink); }
  .doc blockquote blockquote { margin-top: 10px; border-left-color: var(--ink-3); }
  .doc em { color: var(--ink); }

  .scroller { overflow-x: auto; border: 1px solid #c856374d; border-radius: 3px; background: var(--surface); margin: 0 0 18px; }
  .doc table { border-collapse: collapse; width: 100%; font-size: 13px; }
  .doc th { font-family: var(--mono); font-size: 10px; letter-spacing: .1em; text-transform: uppercase; color: var(--ink-3); font-weight: 600; text-align: left; padding: 9px 14px; border-bottom: 1px solid var(--rule); white-space: nowrap; }
  .doc td { padding: 7px 14px; border-bottom: 1px solid var(--rule-soft); vertical-align: baseline; }
  .doc tr:last-child td { border-bottom: none; }
  .doc .dim { color: var(--ink-3); }
  .doc .proposed, .doc .proposed code, .doc .proposed-line, .doc .proposed-line span { color: var(--proposed); }
  .doc td code { white-space: nowrap; }
  .doc .nw { white-space: nowrap; }
  .doc .works { color: var(--yes); }
  .doc .partial, .doc .configurable { color: var(--partial); }
  .doc .blocked { color: var(--rejected); }
  .doc .retest { color: var(--pending); }
  .doc .expected { color: var(--proposed); }
  .doc .no { color: var(--scope); }
  .doc span[title] { cursor: help; }
  .doc table.keys th:first-child, .doc table.keys td:first-child { width: 6em; }
  .doc table.paired { table-layout: fixed; }
  .doc table.paired td, .doc table.paired td code { white-space: normal; overflow-wrap: anywhere; }
  .doc table.paired th:first-child, .doc table.paired td:first-child { width: 40%; }

  .mermaid { background: var(--surface); border: 1px solid #c856374d; border-radius: 3px; padding: 14px; margin: 0 0 18px; overflow-x: auto; text-align: center; }
  .mermaid svg { max-width: 100%; height: auto; }
  .doc img { display: block; width: 100%; height: auto; margin: 0 0 18px; border: 1px solid #c856374d; border-radius: 3px; cursor: zoom-in; }
  .doc a.figure { cursor: zoom-in; }
  .doc table.platforms { width: auto; margin: 0 0 24px; }
  .doc table.platforms caption { caption-side: top; text-align: left; padding: 0 0 8px; color: var(--ink-2); font-size: 14px; }
  .doc table.platforms td { vertical-align: middle; }
  .doc table.platforms td.verify { padding-left: 0; white-space: nowrap; }
  .doc table.platforms td.verify a { display: inline-block; margin-right: 8px; color: var(--ink-3); vertical-align: middle; }
  .doc table.platforms td.verify a:hover, .doc table.platforms td.verify a:focus { color: var(--accent); }
  .doc table.platforms td.verify svg { display: block; }
  .doc a:not(.figure) img { display: inline-block; width: auto; height: 20px; margin: 0; border: 0; border-radius: 0; cursor: pointer; vertical-align: middle; }
  .mermaid:not([data-processed]) { font-family: var(--mono); font-size: 12px; text-align: left; white-space: pre; color: var(--ink-3); }
  .mermaid p, .mermaid span, .mermaid div { margin: 0; max-width: none; }

  @media (max-width: 760px) {
    .wrap { padding: 0 14px 72px; }
    .doc th, .doc td { padding: 6px 8px; }
    .doc table { font-size: 12px; }
  }
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def chrome():
    page = read(CHROME)
    guard = re.search(r"<script>\n\(function \(\) \{\n  'use strict';\n  var CANONICAL.*?</script>", page, re.S).group(0)
    logo = re.search(r"<svg\s.*?</svg>", page, re.S).group(0)
    return guard, logo


def github_slug(text):
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def extract_mermaid(md):
    blocks = []

    def stash(m):
        blocks.append(m.group(1).replace("\\n", "<br/>"))
        return "\n\nMERMAIDBLOCK%d\n\n" % (len(blocks) - 1)

    md = re.sub(r"```mermaid\n(.*?)```", stash, md, flags=re.S)
    return md, blocks


def restore_mermaid(body, blocks):
    def put(m):
        return '<div class="mermaid">\n%s</div>' % html.escape(blocks[int(m.group(1))], quote=False)

    return re.sub(r"<p>MERMAIDBLOCK(\d+)</p>", put, body)


def fix_links(body, key):
    def fix(m):
        path, anchor = m.group(1), m.group(2) or ""
        directory, _, name = posixpath.join(key, path).rpartition("/")
        directory = posixpath.normpath(directory)
        if name == "Architecture":
            name = "index"
        if directory not in SECTIONS or name not in {n for n, _ in SECTIONS[directory]["pages"]}:
            return m.group(0)
        return 'href="%s.html%s"' % (path[:-len(m.group(1).rpartition("/")[2])] + name, anchor)

    return re.sub(r'href="([\w./-]*[\w-])(#[^"]*)?"', fix, body)


def root(key):
    return "../" * (key.count("/") + 1)


def add_heading_ids(body):
    seen = {}

    def ident(m):
        level, attrs, text = m.group(1), m.group(2), m.group(3)
        slug = github_slug(text)
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        if n:
            slug = "%s-%d" % (slug, n)
        return '<h%s id="%s"%s>%s<a class="anchor" href="#%s" aria-label="Link to this section">#</a></h%s>' % (
            level, slug, attrs, text, slug, level)

    return re.sub(r"<h([2-6])([^>]*)>(.*?)</h\1>", ident, body, flags=re.S)


def fade_comments(body):
    def fade(m):
        lines = m.group(2).split("\n")
        lines = ['<span class="comment">%s</span>' % line if line.lstrip().startswith("#") else
                 '<span class="section">%s</span>' % line if re.match(r"\s*\[[^\]]+\]\s*$", line) else line
                 for line in lines]
        return m.group(1) + "\n".join(lines) + m.group(3)

    return re.sub(r'(<code class="language-ini">)(.*?)(</code>)', fade, body, flags=re.S)


def link_images(body):
    def link(m):
        if m.group(1):
            return m.group(0)
        return '<a class="figure" href="%s">%s</a>' % (m.group(3), m.group(2))

    return re.sub(r'(<a [^>]*>\s*)?(<img [^>]*src="([^"]+)"[^>]*>)', link, body)


def wrap_tables(body):
    def wrap(m):
        table = m.group(0)
        if re.match(r"<table>\s*<thead>\s*<tr>\s*<th>Key</th>", table):
            table = table.replace("<table>", '<table class="keys">', 1)
        return '<div class="scroller">%s</div>' % table

    def pair(m):
        heads = re.findall(r"<thead>.*?</thead>", m.group(0), flags=re.S)
        if len(set(head.count("<th") for head in heads)) != 1:
            return m.group(0)
        return m.group(0).replace("<table>", '<table class="paired">')

    body = re.sub(r"<table>.*?</table>", wrap, body, flags=re.S)
    return re.sub(r'<div class="scroller"><table>(?:(?!</table>).)*</table></div>'
                  r'(?:\s*<div class="scroller"><table>(?:(?!</table>).)*</table></div>)+',
                  pair, body, flags=re.S)


def loosen_lists(md):
    out, fenced, listed, prev = [], False, False, ""
    for line in md.split("\n"):
        item = re.match(r"\s*([-*+]|\d+\.)\s", line)
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and item and prev.strip() and not listed and not re.match(r">\s", prev):
            out.append("")
        if not fenced:
            if item:
                listed = True
            elif not line.strip() or not line.startswith(" "):
                listed = False
        out.append(line)
        prev = line
    return "\n".join(out)


def mark_proposed(md):
    out, fenced = [], None
    for line in md.split("\n"):
        if line.startswith("```"):
            fenced = None if fenced is not None else line[3:].strip()
        elif fenced == "cpp" and line.startswith("+"):
            line = "\u2063" + line[1:] + "\u2064"
        out.append(line)
    return "\n".join(out)


def split_title(md, label):
    m = re.match(r"# (.*)\n", md)
    if m is None:
        return label, md
    title = m.group(1).strip()
    body = md[m.end():]
    return title, body


def lede(title):
    # "NN — `thing` (detail)" -> plain title text without code ticks.
    return title.replace("`", "")


def site_menu(key, name):
    section = key + "/index.html"
    current = "%s/%s.html" % (key, name)
    items = []
    for label, target in SITE_MENU:
        if isinstance(target, list):
            links = [l for e in target for l in [(e[0], e[1], "")] + [(c[0], c[1], "sub") for c in (e[2] if len(e) > 2 else [])]]
            cls = "drop here" if any(href in (current, section) for href, _, _ in links) else "drop"
            items.append('      <details class="%s" name="site"><summary>%s</summary><div>' % (cls, html.escape(label)))
            for href, name, sub in links:
                classes = " ".join(c for c in (sub, "here" if href == current else "") if c)
                here_cls = ' class="%s"' % classes if classes else ""
                items.append('        <a href="%s%s"%s>%s</a>' % (root(key), href, here_cls, html.escape(name)))
            items.append('      </div></details>')
        else:
            here_cls = ' class="here"' if label == current else ""
            items.append('      <a href="%s%s"%s>%s</a>' % (root(key), label, here_cls, html.escape(target)))
    items.append('      <span class="search"><input type="search" placeholder="Search" aria-label="Search the site"></span>')
    return "\n".join(items)


def section_menu(body):
    items = []
    for ident, text in re.findall(r'<h2 id="([^"]+)"[^>]*>(.*?)<a class="anchor"', body):
        label = re.sub(r"^\d+\.\s*", "", re.sub(r"<[^>]+>", "", text))
        items.append('    <a href="#%s">%s</a>' % (ident, label))
    return "\n".join(items)


def menu(pages, current):
    items = []
    for name, label in pages:
        cls = ' class="here"' if name == current else ""
        items.append('    <a href="%s.html"%s>%s</a>' % (name, cls, html.escape(label)))
    return "\n".join(items)


def pager(pages, current):
    names = [n for n, _ in pages]
    i = names.index(current)
    prev = '<a href="%s.html">&larr; %s</a>' % pages[i - 1] if i > 0 else "<span></span>"
    nxt = '<a href="%s.html">%s &rarr;</a>' % pages[i + 1] if i + 1 < len(pages) else "<span></span>"
    return '<nav class="pager">%s%s</nav>' % (prev, nxt)


def render(key, name, md, guard, logo, mermaid_src):
    section = SECTIONS[key]
    pages = section["pages"]
    title, body_md = split_title(md, dict(pages).get(name, name))
    body_md, blocks = extract_mermaid(loosen_lists(mark_proposed(body_md)))
    converter = markdown.Markdown(extensions=["tables", "fenced_code"])
    body = converter.convert(body_md)
    body = restore_mermaid(body, blocks)
    body = fix_links(body, key)
    body = add_heading_ids(body)
    body = wrap_tables(body)
    body = link_images(body)
    body = body.replace("<pre><code>$ ", '<pre class="console"><code>$ ')
    body = fade_comments(body)
    page_title = section["title"] if name == "index" or len(pages) == 1 else section["title"] + ": " + lede(title)
    description = section["description"]
    h1 = html.escape(lede(title)) if name != "index" else section["h1"]
    foot = '<span>%s</span>\n    ' % section["foot"] if section["foot"] else ""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(page_title)s</title>
<meta name="description" content="%(description)s">
%(robots)s<link rel="icon" type="image/svg+xml" href="%(root)sfavicon.svg">
<link rel="canonical" href="https://libbitcoin.org/%(key)s/%(name)s.html">
%(guard)s
<meta property="og:type" content="website">
<meta property="og:site_name" content="libbitcoin">
<meta property="og:url" content="https://libbitcoin.org/%(key)s/%(name)s.html">
<meta property="og:title" content="%(page_title)s">
<meta property="og:description" content="%(description)s">
<meta property="og:image" content="https://libbitcoin.org/card7.png">
<meta property="og:image:secure_url" content="https://libbitcoin.org/card7.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="2400">
<meta property="og:image:height" content="1260">
<meta property="og:image:alt" content="Libbitcoin &mdash; full stack Bitcoin software, a full node and query server speaking Electrum, bitcoind, btcd, ZeroMQ, Stratum v1, v2 and Local, Esplora, Sparrow, StatsD and P2P.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%(page_title)s">
<meta name="twitter:description" content="%(description)s">
<meta name="twitter:image" content="https://libbitcoin.org/card7.png">
<meta name="twitter:image:alt" content="Libbitcoin &mdash; a Bitcoin full node and query server.">
<style>%(style)s</style>
<script src="%(root)sskins/skins.js"></script>
<script src="%(root)ssearch.js"></script>
</head>
<body>

<div class="wrap">
  <header class="mast">
    <a href="%(root)s" aria-label="libbitcoin.org">
    %(logo)s
    </a>
    <div class="eyebrow">Full stack Bitcoin software</div>
    <h1>%(h1)s</h1>
    <nav class="menu site">
%(site)s
    </nav>
%(lede)s%(top)s
  </header>

%(menu)s  <article class="doc">
%(body)s
  </article>

  %(pager)s

  <p class="foot">
    %(foot)s<span>Copyright &copy; 2011-2026 libbitcoin developers</span>
  </p>
</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js" integrity="sha384-F/bZzf7p3Joyp5psL90p/p89AZJsndkSoGwRpXcZhleCWhd8SnRuoYo4d0yirjJp" crossorigin="anonymous"></script>
<script>
document.querySelectorAll('.doc pre > code.language-python, .doc pre > code.language-json, .doc pre > code.language-cpp, .doc pre > code.language-xml, .doc pre > code.language-sh').forEach(function (code) {
  hljs.highlightElement(code);
});
document.querySelectorAll('.doc pre > code').forEach(function (code) {
  if (code.innerHTML.indexOf('\\u2063') < 0) return;
  code.innerHTML = code.innerHTML.replace(/\\u2063/g, '<span class="proposed-line">').replace(/\\u2064/g, '</span>');
});
</script>
<script src="%(root)sview.js"></script>
<script src="%(mermaid)s"%(mermaid_sri)s></script>
<script>
mermaid.initialize({
  startOnLoad: false,
  theme: 'dark',
  securityLevel: 'loose',
  htmlLabels: false,
  flowchart: { htmlLabels: false },
  fontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace',
  sequence: { useMaxWidth: true, actorFontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace', noteFontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace', messageFontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace', actorFontSize: 13, noteFontSize: 13, messageFontSize: 13 },
  themeVariables: {
    fontFamily: 'ui-monospace, "SF Mono", "Cascadia Mono", "Segoe UI Mono", Menlo, Consolas, monospace',
    fontSize: '13px',
    background: '#1f211c',
    primaryColor: '#3a3c33',
    primaryTextColor: '#ededed',
    primaryBorderColor: '#c85637',
    lineColor: '#cfcfcf',
    secondaryColor: '#2e302a',
    tertiaryColor: '#272822',
    noteBkgColor: '#2e302a',
    noteTextColor: '#ededed',
    noteBorderColor: '#6a7282',
    actorBkg: '#3a3c33',
    actorBorder: '#c85637',
    actorTextColor: '#ededed',
    signalColor: '#cfcfcf',
    signalTextColor: '#ededed',
    labelBoxBkgColor: '#2e302a',
    labelBoxBorderColor: '#6a7282',
    labelTextColor: '#ededed',
    loopTextColor: '#ededed',
    activationBkgColor: '#c85637',
    activationBorderColor: '#ffa022',
    sequenceNumberColor: '#272822',
    edgeLabelBackground: '#272822',
    clusterBkg: '#272822',
    clusterBorder: '#6a7282',
    titleColor: '#ffa022'
  }
});
if (location.hash) history.scrollRestoration = 'manual';
window.addEventListener('load', function () {
  function settle() {
    var id = decodeURIComponent(location.hash.slice(1));
    var target = id && document.getElementById(id);
    if (target) requestAnimationFrame(function () { target.scrollIntoView(); });
  }
  function decode() {
    var named = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0' };
    function entity(match, dec, hex, name) {
      if (dec) return String.fromCodePoint(parseInt(dec, 10));
      if (hex) return String.fromCodePoint(parseInt(hex, 16));
      return Object.prototype.hasOwnProperty.call(named, name) ? named[name] : match;
    }
    document.querySelectorAll('.mermaid svg text, .mermaid svg tspan').forEach(function (text) {
      if (text.children.length || text.textContent.indexOf('&') < 0) return;
      text.textContent = text.textContent.replace(/&(?:#(\d+)|#x([0-9a-fA-F]+)|([a-z]+));/g, entity);
    });
  }
  mermaid.run().then(function () { decode(); settle(); }, settle);
});
</script>
<script>
document.addEventListener('click', function (e) {
  document.querySelectorAll('nav.site details[open]').forEach(function (d) {
    if (!d.contains(e.target)) d.removeAttribute('open');
  });
});
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') document.querySelectorAll('nav.site details[open]').forEach(function (d) { d.removeAttribute('open'); });
});
function copyText(code) {
  if (!code.parentNode.classList.contains('console')) return code.innerText;
  var out = [], more = false;
  code.innerText.split('\\n').forEach(function (line) {
    if (more || line.indexOf('$ ') === 0) {
      out.push(more ? line : line.slice(2));
      more = /\\\\$/.test(line);
    }
  });
  return out.join('\\n');
}
var article = location.pathname.indexOf('/architecture/') < 0;
document.querySelectorAll('.doc pre > code').forEach(function (code) {
  var copyable = code.classList.contains('language-ini') || (article &&
    (code.classList.contains('language-python') || code.classList.contains('language-sh') ||
    code.classList.contains('language-xml') || code.parentNode.classList.contains('console') ||
    code.textContent.indexOf('-----BEGIN PGP PUBLIC KEY BLOCK-----') === 0));
  if (!copyable) return;
  var pre = code.parentNode;
  var box = document.createElement('div');
  box.className = 'codebox';
  pre.parentNode.insertBefore(box, pre);
  box.appendChild(pre);
  var button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  button.title = 'Copy';
  button.setAttribute('aria-label', 'Copy');
  button.innerHTML = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><rect x="5.5" y="5.5" width="8.5" height="8.5" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 5.5V3.5a1.5 1.5 0 0 0-1.5-1.5H3.5A1.5 1.5 0 0 0 2 3.5V9a1.5 1.5 0 0 0 1.5 1.5h2" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>';
  button.addEventListener('click', function () {
    navigator.clipboard.writeText(copyText(code)).then(function () {
      button.classList.add('done');
      button.title = 'Copied';
      setTimeout(function () { button.classList.remove('done'); button.title = 'Copy'; }, 1500);
    });
  });
  box.appendChild(button);
});
</script>
</body>
</html>
""" % dict(page_title=page_title, description=description, name=name, guard=guard, logo=logo,
           style=STYLE, h1=h1, menu='  <nav class="menu">\n%s\n  </nav>\n\n' % (menu(pages, name) if len(pages) > 1 else section_menu(body)) if section.get("menu", True) else "", body=body, pager=pager(pages, name),
           mermaid=mermaid_src, mermaid_sri=' integrity="%s" crossorigin="anonymous"' % MERMAID_SRI if mermaid_src == MERMAID else "", key=key, root=root(key), site=site_menu(key, name), lede='    <p class="lede">\n      %s\n    </p>' % section["lede"] if section["lede"] else "", robots='<meta name="robots" content="noindex">\n' if section.get("draft") else "", top='\n    <div class="doc top">\n%s\n    </div>' % section["top"] if "top" in section else "", foot=foot)


def check_links(key, pages):
    ids = {name: set(re.findall(r' id="([^"]+)"', body)) for name, body in pages.items()}
    bad = []
    for name, body in pages.items():
        article = re.search(r'<article class="doc">(.*?)</article>', body, re.S).group(1)
        for href in re.findall(r'href="([^"]+)"', article):
            if href.startswith(("http", "../", "#", "mailto")) or "/" in href.partition("#")[0]:
                if href.startswith("#") and href[1:] not in ids[name]:
                    bad.append((name, href))
                continue
            target, _, anchor = href.partition("#")
            if not target.endswith(".html") and os.path.isfile(os.path.join(ROOT, key, target)):
                continue
            target = target[:-5] if target.endswith(".html") else target
            if target not in ids:
                bad.append((name, href))
            elif anchor and anchor not in ids[target]:
                bad.append((name, href))
    return bad


class Indexer(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    INLINE = {"a", "abbr", "b", "code", "em", "i", "kbd", "mark", "small", "span", "strong", "sub", "sup"}
    SKIP_TAGS = {"script", "style", "nav", "svg", "template", "title"}
    SKIP_CLASSES = {"eyebrow", "pager", "foot", "anchor", "mermaid"}

    def __init__(self, lede):
        super().__init__(convert_charrefs=True)
        self.skip_classes = self.SKIP_CLASSES if lede else self.SKIP_CLASSES | {"lede"}
        self.stack = []
        self.title = []
        self.sections = [["", [], []]]
        self.heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2", "h3") and (tag == "h1" or attrs.get("id")) and not self.skipping():
            if tag != "h1":
                self.sections.append([attrs["id"], [], []])
            self.heading = tag
        if tag in self.VOID:
            return
        classes = set((attrs.get("class") or "").split())
        self.stack.append((tag, tag in self.SKIP_TAGS or bool(classes & self.skip_classes)))
        if tag not in self.INLINE:
            self.text(" ")

    def handle_endtag(self, tag):
        tags = [t for t, _ in self.stack]
        if tag in tags:
            del self.stack[len(tags) - 1 - tags[::-1].index(tag):]
        if tag == self.heading:
            self.heading = None
        if tag not in self.INLINE:
            self.text(" ")

    def skipping(self):
        return any(skip for _, skip in self.stack)

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "title":
            self.title.append(data)
        elif not self.skipping():
            self.text(data)

    def text(self, data):
        section = self.sections[-1]
        (section[1] if self.heading else section[2]).append(data)


def squash(parts):
    return " ".join("".join(parts).split())


def index_site():
    entries = []
    for directory, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "tools")
        for file in sorted(files):
            if not file.endswith(".html"):
                continue
            page = read(os.path.join(directory, file))
            if 'http-equiv="refresh"' in page or 'content="noindex"' in page or file == "404.html":
                continue
            url = posixpath.relpath(os.path.join(directory, file).replace(os.sep, "/"), ROOT.replace(os.sep, "/"))
            indexer = Indexer(file == "index.html" or "/" not in url)
            indexer.feed(page)
            sections = [[ident, squash(head), squash(body)] for ident, head, body in indexer.sections]
            entries.append({"u": url, "t": squash(indexer.title), "s": [s for s in sections if s[1] or s[2]]})
    write(os.path.join(ROOT, "search.json"), json.dumps(entries, ensure_ascii=False, separators=(",", ":")))


def main():
    mermaid_src = MERMAID
    if "--mermaid" in sys.argv:
        mermaid_src = sys.argv[sys.argv.index("--mermaid") + 1]
    guard, logo = chrome()
    for key, section in SECTIONS.items():
        src = os.path.join(ROOT, key, "md")
        if not os.path.isdir(src):
            continue
        pages = {}
        for name, _ in section["pages"]:
            md = read(os.path.join(src, name + ".md"))
            pages[name] = render(key, name, md, guard, logo, mermaid_src)
            write(os.path.join(ROOT, key, name + ".html"), pages[name])
            print("wrote", key + "/" + name + ".html")
        for name, href in check_links(key, pages):
            print("BROKEN LINK in %s/%s: %s" % (key, name, href))
    index_site()


if __name__ == "__main__":
    main()
