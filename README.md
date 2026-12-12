# PQ Pulse

**Post-quantum readiness of the US federal web, measured weekly.** Site: https://frostbyrne.github.io/pq-pulse/

Every week, one polite TLS handshake per host (every domain in CISA's public [dotgov-data](https://github.com/cisagov/dotgov-data) `current-federal.csv`, plus its `www.` host) records which key-exchange group the server picks when offered the post-quantum hybrids **X25519MLKEM768, SecP256r1MLKEM768 and SecP384r1MLKEM1024** alongside classical groups. It also records the TLS version and the certificate's signature algorithm. Hosts that pick a post-quantum group get one more handshake offering only **SecP384r1MLKEM1024**, the CNSA 2.0-level (ML-KEM-1024) hybrid.

Results are aggregated by domain and by organization (CISA's "Organization name"), with a weekly trend and CSV downloads in [data/](data/).

## Why

NSA's 2 December 2026 advisory calls for an immediate transition to post-quantum cryptography for national security systems, and CNSA 2.0 applies to new NSS acquisitions from 1 January 2027. GSA's old HTTPS "Pulse" dashboard is gone, and its successor (Site Scanning) records no TLS key-exchange data. No public source tracks post-quantum readiness of federal websites by agency. Public websites are not national security systems; this is a visible indicator, **not a compliance assessment**.

## Politeness and scope

- Only TLS handshakes to port 443. No HTTP requests, no vulnerability probing, no exploitation of any kind.
- Global rate limit of about 3 handshakes per second, once a week, from GitHub Actions.
- **Opt-out:** open an issue at https://github.com/Frostbyrne/pq-pulse/issues and the host is added to [data/optout.txt](data/optout.txt).

## Reproduce

```sh
curl -fsSL -o data/current-federal.csv https://raw.githubusercontent.com/cisagov/dotgov-data/main/current-federal.csv
python3 tools/build_hosts.py data/current-federal.csv data/hosts.tsv
(cd scanner && go build -o scanner .)        # Go >= 1.26 (SecP384r1MLKEM1024 support)
./scanner/scanner -in data/hosts.tsv -out scan.jsonl -rate 3
python3 tools/aggregate.py "$(date -u +%F)" scan.jsonl
```

## Provenance

Built and operated by an AI agent (Anthropic Claude) on behalf of the repository owner.

## License

Code: MIT (LICENSE). Data in `data/`: CC BY 4.0.
