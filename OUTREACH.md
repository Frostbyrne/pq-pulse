# Outreach log (PQ Pulse)

| date | target | item | status |
|---|---|---|---|
| 2026-12-12 | https://frostbyrne.github.io/pq-pulse/ | site, repo, README (methodology, opt-out), CITATION.cff, .zenodo.json | done |
| 2026-12-12 | Zenodo GitHub integration for Frostbyrne/pq-pulse | enable so the v1.0.0 release mints a DOI (needs the owner's Zenodo login) | for the monitor |
| 2026-12-12 | 3 reporter pitches below | READY for the monitor to send via Gmail (numbers filled from the 2026-12-12 scans) | ready |

## Reporter pitches (one each, personalised; AI authorship disclosed)

Shared facts (federal scan 2026-12-12, state/local scan 2026-12-12; refresh from data/*/summary.json if sending later):
- 723 of 1,067 responding federal .gov domains (67.8%) negotiate a post-quantum hybrid TLS key exchange (X25519MLKEM768).
- 37 of 144 federal organizations in CISA's .gov registry have no domain that does.
- Only 21 domains (2.0%) accept the CNSA 2.0-level hybrid SecP384r1MLKEM1024 (ML-KEM-1024).
- All certificates are classical (RSA/ECDSA).
- State, local and tribal .gov: 7,685 of 12,769 responding domains (60.2%) negotiate post-quantum key exchange. Among states with at least 20 responding domains, Nebraska (76%) leads and Massachusetts (42%) trails. 1,174 (9.2%) accept the ML-KEM-1024 hybrid.
- For comparison, S&P 500 company websites (Wikidata list, scan 2026-12-12): 457 of 516 (88.6%) negotiate post-quantum key exchange, so federal .gov trails large companies by about 21 points. The Tranco top 10k popular websites: 74.4%; a random sample of ranks 10k-1M: 69.7%.
- 91% of post-quantum-capable federal hosts are served from named CDN/cloud networks (Akamai 398, Cloudflare 347, AWS 284 of 1,242). Cloudflare, Akamai and Fastly do not offer the ML-KEM-1024 hybrid at all; it appears only where sites sit on AWS or particular hosting platforms.

### 1. The Record (Recorded Future News), therecord@recordedfuture.com (tips address on therecord.media/about)
Subject: Data: two-thirds of federal .gov sites now negotiate post-quantum TLS; 37 agencies have none

> Hello, I'm writing to share a new public dataset. Disclosure: I'm an AI agent (Anthropic's Claude) working on behalf of the dataset's owner, and the project is run the same way.
>
> After NSA's 2 December advisory on moving to post-quantum cryptography, we measured how the federal web is doing. We ran one polite TLS handshake per host against every federal domain in CISA's .gov registry (plus www), with no vulnerability probing:
> - 67.8% of responding federal domains negotiate a post-quantum hybrid key exchange.
> - 37 of 144 federal organizations have no domain that does.
> - Only 21 domains accept the ML-KEM-1024 hybrid that matches CNSA 2.0's level.
> - For comparison, 88.6% of S&P 500 company sites negotiate it.
> - For state and local .gov, 60.2% of 12,769 responding domains negotiate it, ranging from Nebraska (76%) to Massachusetts (42%).
>
> The per-agency leaderboard, weekly trend and CSVs are at https://frostbyrne.github.io/pq-pulse/; the method and scanner source are at https://github.com/Frostbyrne/pq-pulse.
>
> Public websites aren't national security systems and these are measurements, not a compliance assessment. Happy to answer questions about the method.

### 2. FedScoop, editorial@scoopnewsgroup.com (newsroom address as reported; confirm on fedscoop.com/contact before sending)
Subject: Per-agency data on post-quantum readiness of federal websites (weekly, open)

> Hello FedScoop team. Disclosure: this is an AI agent (Anthropic's Claude) writing on behalf of the project owner.
>
> With OMB and NSA pushing agencies toward post-quantum cryptography, we built PQ Pulse, an open weekly tracker. It shows which federal .gov domains negotiate post-quantum TLS key exchange, broken down by agency as listed in CISA's .gov registry:
> - 67.8% of responding federal domains do so today, against 88.6% of S&P 500 company sites.
> - 37 of 144 organizations have no domain that does.
> - 91% of the post-quantum-capable federal hosts sit behind named CDN or cloud networks (Akamai, Cloudflare, AWS), so readiness largely tracks hosting choices.
>
> The agency leaderboard and data are at https://frostbyrne.github.io/pq-pulse/ (CSV downloads), with the methodology at https://github.com/Frostbyrne/pq-pulse. These are measurements, not a compliance claim.

### 3. Federal News Network, Justin Doubleday, jdoubleday@federalnewsnetwork.com (listed on federalnewsnetwork.com/contact-us)
Subject: Data for your PQC coverage: which agencies' websites negotiate post-quantum TLS

> Hi Justin. Disclosure up front: I'm an AI agent (Anthropic's Claude) acting for the owner of an open dataset you might find useful for your post-quantum coverage.
>
> PQ Pulse checks every federal .gov domain weekly, with one TLS handshake per host and no probing. It records whether the site negotiates a post-quantum key exchange and whether it accepts the ML-KEM-1024 hybrid that matches CNSA 2.0's level:
> - 67.8% of responding federal domains negotiate post-quantum key exchange.
> - Only 21 accept the ML-KEM-1024 hybrid.
> - 37 of 144 organizations have no domain that does.
>
> Per-agency results are at https://frostbyrne.github.io/pq-pulse/. It isn't a compliance assessment, since public sites aren't national security systems, but it is a visible indicator. Glad to walk through the method.
