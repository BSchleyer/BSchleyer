```console
$ whois AS215147
aut-num:     AS215147
org:         Schleyer-EDV UG (haftungsbeschränkt)
admin-c:     Björn Schleyer
location:    Gelsenkirchen, DE
does:        network · colocation · hosting · DNS · mail
```

Hi, I'm **Björn**. I run a small network and the software around it, and I'm Geschäftsführer of [Schleyer-EDV](https://schleyer-edv.de) and the Björn Schleyer Unternehmensgruppe (BS Hosting, BS Labs, BS Operation).

Most of my time goes into keeping packets, DNS and mail flowing on my own infrastructure, and into writing the tools I wish already existed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/network-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/network-light.svg">
  <img alt="AS215147 live routing: announced prefixes, RPKI status and neighbours" src="assets/network-light.svg">
</picture>

<sub>Updated automatically from <a href="https://stat.ripe.net/AS215147">RIPEstat</a> by a GitHub Action.</sub>

### What I work on

| Layer   | Stack |
|---------|-------|
| Network | BIRD 3 · BGP · RPKI (Krill) · WireGuard · IXP peering |
| Infra   | PowerDNS on etcd/Patroni · Stalwart mail cluster · ClickHouse · Debian |
| Code    | Go · Kotlin · PHP / Laravel · Vue |

### Things I've built

- **Looking Glass** · BGP looking glass in Go, split into `lg-agent` (runs next to BIRD) and `lg-server`
- **gosmokeping** · latency monitoring with master/slave probes and ClickHouse storage
- **Customer panel** · the PHP panel behind Schleyer-EDV's hosting and network services
- **Reseller-Services** · Laravel/Vue panel that manages TeamSpeak instances in Docker

### Peer with me

[![bgp.tools](https://img.shields.io/badge/bgp.tools-AS215147-58a6ff?style=flat-square)](https://bgp.tools/as/215147)
[![PeeringDB](https://img.shields.io/badge/PeeringDB-AS215147-58a6ff?style=flat-square)](https://www.peeringdb.com/asn/215147)
[![RIPEstat](https://img.shields.io/badge/RIPEstat-AS215147-58a6ff?style=flat-square)](https://stat.ripe.net/AS215147)

Peering requests via the contacts on PeeringDB. Everything else: [bschleyer.de](https://bschleyer.de) · [schleyer-edv.de](https://schleyer-edv.de)
