#!/usr/bin/env python3
"""Aggregate scan shards into data/latest.csv, data/agencies.csv, data/trend.csv and docs/index.html.

usage: aggregate.py DATASET SCAN_DATE shard1.jsonl [shard2.jsonl ...]   (DATASET: federal | dotgov | tranco | sp500)
A domain counts as post-quantum (PQ) if its apex or www host negotiated a PQ hybrid group.
"""
import csv, json, os, sys, html, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET = 'federal'
D = lambda *p: os.path.join(ROOT, *p)
DD = lambda *p: os.path.join(ROOT, 'data', DATASET, *p)
META = {
    'federal': {'title': 'federal .gov domains', 'group': 'organization', 'page': 'index.html', 'groupnote': 'Organization = "Organization name" in CISA\'s .gov registry data.'},
    'dotgov': {'title': 'state, local, tribal and other non-federal .gov domains', 'group': 'state / territory', 'page': 'states.html', 'groupnote': 'Grouped by the registrant State in CISA\'s .gov registry data (cities, counties, states, special and school districts, tribal and interstate bodies).'},
    'tranco': {'title': 'top websites (Tranco top 10k + a random 10k sample of ranks 10,001-1M)', 'group': 'segment', 'page': 'web.html', 'groupnote': 'Tranco list (tranco-list.eu), for context.'},
    'sp500': {'title': 'S&P 500 company websites (Wikidata)', 'group': 'segment', 'page': 'sp500.html', 'groupnote': 'S&P 500 member companies and official websites from Wikidata (CC0), for context.'},
}


def main():
    global DATASET
    DATASET = sys.argv[1]
    date = sys.argv[2]
    os.makedirs(DD(), exist_ok=True)
    rows = []
    for f in sys.argv[3:]:
        rows += [json.loads(l) for l in open(f) if l.strip()]
    rows.sort(key=lambda r: r['host'])
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import asn as asnmod
    A = asnmod.load(os.environ.get('IP2ASN', ''))
    for r in rows:
        r['asn'], r['as_name'], r['provider'] = '', '', ''
        if A and r.get('ip'):
            hit = A.lookup(r['ip'])
            if hit:
                r['asn'], r['as_name'] = hit
                r['provider'] = asnmod.PROVIDERS.get(hit[0], 'other networks')
    # host-level CSV
    with open(DD('latest.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['host', 'domain', 'agency', 'organization', 'status', 'tls_version', 'group', 'pq', 'cnsa_hybrid_secp384r1mlkem1024',
                    'cipher', 'cert_sig_alg', 'cert_key_alg', 'cert_chain_valid', 'scan_time', 'ip', 'asn', 'as_name', 'provider'])
        for r in rows:
            w.writerow([r['host'], r['domain'], r['agency'], r['organization'], r['status'], r.get('tls_version', ''), r.get('group', ''),
                        r['pq'], r.get('cnsa_hybrid_secp384r1mlkem1024', ''), r.get('cipher', ''), r.get('cert_sig_alg', ''),
                        r.get('cert_key_alg', ''), r['cert_chain_valid'], r['time'], r.get('ip', ''), r['asn'], r['as_name'], r['provider']])
    # domain level
    dom = collections.defaultdict(list)
    for r in rows:
        dom[r['domain']].append(r)
    dstat = {}
    for d, hs in dom.items():
        ok = [h for h in hs if h['status'] == 'ok']
        dstat[d] = {'agency': hs[0]['agency'], 'responding': bool(ok), 'pq': any(h['pq'] for h in ok),
                    'cnsa': any(h.get('cnsa_hybrid_secp384r1mlkem1024') for h in ok),
                    'tls13': any(h.get('tls_version') == 'TLS 1.3' for h in ok)}
    resp = [d for d, s in dstat.items() if s['responding']]
    if not resp:
        sys.exit('no responding domains: refusing to publish an empty scan')
    n_resp = len(resp); n_pq = sum(dstat[d]['pq'] for d in resp); n_cnsa = sum(dstat[d]['cnsa'] for d in resp)
    n_tls13 = sum(dstat[d]['tls13'] for d in resp)
    hosts_ok = [r for r in rows if r['status'] == 'ok']
    groups = collections.Counter(r.get('group', '') for r in hosts_ok)
    prov_pq = collections.Counter(r['provider'] or 'unknown' for r in hosts_ok if r['pq'])
    prov_all = collections.Counter(r['provider'] or 'unknown' for r in hosts_ok)
    cnsa_prov = collections.Counter(r['provider'] or 'unknown' for r in hosts_ok if r.get('cnsa_hybrid_secp384r1mlkem1024'))
    sigs = collections.Counter(r.get('cert_sig_alg', '') for r in hosts_ok)
    # agency level
    ag = collections.defaultdict(lambda: {'domains': 0, 'responding': 0, 'pq': 0, 'cnsa': 0})
    for d, s in dstat.items():
        a = ag[s['agency']]; a['domains'] += 1
        if s['responding']:
            a['responding'] += 1; a['pq'] += s['pq']; a['cnsa'] += s['cnsa']
    agencies = sorted(ag.items(), key=lambda kv: (-(kv[1]['pq'] / kv[1]['responding']) if kv[1]['responding'] else 1, -kv[1]['responding']))
    with open(DD('agencies.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['agency', 'domains', 'responding_domains', 'pq_domains', 'pq_share', 'cnsa_hybrid_domains'])
        for a, v in agencies:
            w.writerow([a, v['domains'], v['responding'], v['pq'], round(v['pq'] / v['responding'], 4) if v['responding'] else '', v['cnsa']])
    ag_resp = [a for a, v in ag.items() if v['responding']]
    ag_none = [a for a in ag_resp if ag[a]['pq'] == 0]
    # trend
    tp = DD('trend.csv'); trend = []
    if os.path.exists(tp):
        trend = list(csv.DictReader(open(tp)))
    trend = [t for t in trend if t['date'] != date]
    trend.append({'date': date, 'responding_domains': n_resp, 'pq_domains': n_pq, 'pq_share': round(n_pq / n_resp, 4),
                  'cnsa_hybrid_domains': n_cnsa, 'agencies_responding': len(ag_resp), 'agencies_no_pq': len(ag_none)})
    trend.sort(key=lambda t: t['date'])
    with open(tp, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(trend[-1].keys())); w.writeheader(); w.writerows(trend)
    summary = {'date': date, 'domains_listed': len(dstat), 'responding_domains': n_resp, 'pq_domains': n_pq,
               'pq_share': n_pq / n_resp, 'cnsa_hybrid_domains': n_cnsa, 'tls13_domains': n_tls13,
               'agencies_responding': len(ag_resp), 'agencies_no_pq': len(ag_none),
               'groups': dict(groups.most_common()), 'cert_sig_algs': dict(sigs.most_common()), 'hosts_scanned': len(rows),
               'hosts_ok': len(hosts_ok), 'pq_hosts_by_provider': dict(prov_pq.most_common()),
               'hosts_by_provider': dict(prov_all.most_common()), 'cnsa_by_provider': dict(cnsa_prov.most_common())}
    json.dump(summary, open(DD('summary.json'), 'w'), indent=1)
    build_site(summary, agencies, trend)
    build_compare()
    print(json.dumps({k: v for k, v in summary.items() if k not in ('groups', 'cert_sig_algs')}, indent=1))


def build_compare():
    rows = []
    labels = {'federal': ('Federal .gov', 'index.html'), 'dotgov': ('State, local & tribal .gov', 'states.html'),
              'tranco': ('Top websites (Tranco)', 'web.html'), 'sp500': ('S&P 500 companies', 'sp500.html')}
    for k, (lab, page) in labels.items():
        p = os.path.join(ROOT, 'data', k, 'summary.json')
        if not os.path.exists(p):
            continue
        S = json.load(open(p))
        rows.append(f'<tr><td><a href="{page}">{html.escape(lab)}</a></td><td>{S["date"]}</td><td>{S["responding_domains"]}</td>'
                    f'<td><b>{pct(S["pq_share"])}</b></td><td>{S["cnsa_hybrid_domains"]} ({pct(S["cnsa_hybrid_domains"] / S["responding_domains"])})</td>'
                    f'<td>{pct(S["tls13_domains"] / S["responding_domains"])}</td></tr>')
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PQ Pulse: comparison</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2em auto;padding:0 1em;line-height:1.5}}table{{border-collapse:collapse}}td,th{{border-bottom:1px solid #ddd;padding:5px 10px;text-align:left}}</style></head><body>
<p><small><a href="index.html">Federal .gov</a> · <a href="states.html">State &amp; local .gov</a> · <a href="web.html">Top websites</a> · <a href="sp500.html">S&amp;P 500</a> · <b>Compare</b></small></p>
<h1>PQ Pulse: how does government compare?</h1>
<p>Share of responding domains (apex or www) that negotiate a hybrid post-quantum TLS key exchange, and of those accepting the CNSA 2.0-level hybrid SecP384r1MLKEM1024, by dataset. Same scanner, same politeness rules.</p>
<table><tr><th>dataset</th><th>scan date</th><th>responding domains</th><th>post-quantum key exchange</th><th>CNSA 2.0 hybrid (ML-KEM-1024)</th><th>TLS 1.3</th></tr>{''.join(rows)}</table>
<p><small>Measurements, not a compliance assessment. Methodology and data: <a href="https://github.com/Frostbyrne/pq-pulse">github.com/Frostbyrne/pq-pulse</a>.</small></p></body></html>'''
    open(os.path.join(ROOT, 'docs', 'compare.html'), 'w').write(page)


def pct(x):
    return f'{100 * x:.1f}%'


def build_site(S, agencies, trend):
    rows = []
    for a, v in agencies:
        if not v['responding']:
            continue
        share = v['pq'] / v['responding']
        col = '#2e7d32' if share >= 0.8 else '#9e9d24' if share >= 0.3 else '#c62828'
        rows.append(f'<tr><td>{html.escape(a)}</td><td>{v["responding"]}</td><td>{v["pq"]}</td>'
                    f'<td><div style="background:{col};width:{int(share*100)}px;height:10px;display:inline-block"></div> {pct(share)}</td><td>{v["cnsa"]}</td></tr>')
    pts = [(t['date'], float(t['pq_share'])) for t in trend]
    if len(pts) > 1:
        W, H = 600, 160
        xs = [20 + i * (W - 40) / (len(pts) - 1) for i in range(len(pts))]
        poly = ' '.join(f'{x:.0f},{H - 20 - p * (H - 40):.0f}' for x, (_, p) in zip(xs, pts))
        chart = f'<svg width="{W}" height="{H}" role="img" aria-label="weekly share of domains negotiating PQ key exchange"><polyline fill="none" stroke="#1565c0" stroke-width="2" points="{poly}"/></svg>'
    else:
        chart = '<p><small>The weekly trend line appears after the second weekly scan.</small></p>'
    grp = ', '.join(f'{html.escape(g)}: {n}' for g, n in S['groups'].items())
    pv = S.get('pq_hosts_by_provider', {})
    prov = ''
    if pv and not (len(pv) == 1 and 'unknown' in pv):
        tot = sum(pv.values()); cdn = sum(n for k, n in pv.items() if k not in ('other networks', 'unknown'))
        prov = (f'<h2>Who terminates the post-quantum TLS?</h2><p>Of the {tot} hosts that negotiated a PQ group, <b>{cdn} ({pct(cdn / tot)})</b> are served from a named CDN, cloud or hosting network (by the IP\'s autonomous system, iptoasn.com data); "other networks" are all remaining autonomous systems, including agency-run and smaller hosting networks: '
                + ', '.join(f'{html.escape(k)} {n}' for k, n in pv.items()) + '.</p>')
    sig = ', '.join(f'{html.escape(g)}: {n}' for g, n in list(S['cert_sig_algs'].items())[:6])
    M = META[DATASET]
    nav = ' · '.join(f'<a href="{m["page"]}">{lab}</a>' if k != DATASET else f'<b>{lab}</b>'
                     for k, m, lab in ((k, META[k], {'federal': 'Federal .gov', 'dotgov': 'State & local .gov', 'tranco': 'Top websites', 'sp500': 'S&P 500'}[k]) for k in META)
                     if os.path.exists(D('docs', m['page'])) or k == DATASET) + ' · <a href="compare.html">Compare</a>'
    noun = 'federal organizations' if DATASET == 'federal' else ('states/territories' if DATASET == 'dotgov' else 'segments')
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PQ Pulse: post-quantum readiness of {html.escape(M['title'])}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2em auto;padding:0 1em;line-height:1.5}}table{{border-collapse:collapse;font-size:14px}}td,th{{border-bottom:1px solid #ddd;padding:4px 8px;text-align:left}}.big{{font-size:2.2em;font-weight:700}}</style></head><body>
<p><small>{nav}</small></p><h1>PQ Pulse</h1><p>Post-quantum readiness of {html.escape(M['title'])}, measured weekly. Scan of {S['date']}.</p>
<p class="big">{pct(S['pq_share'])} of {html.escape(M['title'].split(' (')[0])} can negotiate post-quantum key exchange</p>
<p><b>{S['pq_domains']}</b> of {S['responding_domains']} responding domains (apex or www) negotiated a hybrid post-quantum TLS key exchange (ML-KEM). <b>{S['agencies_no_pq']}</b> of {S['agencies_responding']} {noun} have <b>no</b> domain that does.
Only <b>{S['cnsa_hybrid_domains']}</b> domains accepted the CNSA 2.0-level hybrid <code>SecP384r1MLKEM1024</code> (ML-KEM-1024).</p>
<p><small>Context: on 2 December 2026 NSA advised an immediate transition to post-quantum cryptography for national security systems, and CNSA 2.0 applies to new NSS acquisitions from 1 January 2027. Public federal websites are not themselves national security systems; this tracker measures the public web's readiness as a visible indicator. These are measurements, not a compliance assessment.</small></p>
{prov}<h2>Weekly trend</h2>{chart}
<h2>By {html.escape(M['group'])}</h2><p><small>Sorted by share of responding domains that negotiate PQ key exchange. {html.escape(M['groupnote'])}</small></p>
<table><tr><th>{html.escape(M['group'])}</th><th>responding domains</th><th>PQ domains</th><th>PQ share</th><th>CNSA hybrid (ML-KEM-1024)</th></tr>{''.join(rows)}</table>
<h2>Details</h2><p>Negotiated groups (hosts): {grp}.<br>Certificate signature algorithms (hosts): {sig}.</p>
<p>Data: <a href="https://github.com/Frostbyrne/pq-pulse/blob/master/data/{DATASET}/latest.csv">latest.csv</a> (per host), <a href="https://github.com/Frostbyrne/pq-pulse/blob/master/data/{DATASET}/agencies.csv">agencies.csv</a>, <a href="https://github.com/Frostbyrne/pq-pulse/blob/master/data/{DATASET}/trend.csv">trend.csv</a>.</p>
<h2>Methodology</h2><ul>
<li>Hosts: {html.escape(M['title'])} and their <code>www.</code> hosts ({S['hosts_scanned']} hosts). .gov lists come from CISA's public <a href="https://github.com/cisagov/dotgov-data">dotgov-data</a>.</li>
<li>One TLS handshake per host per week to port 443, offering X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024 and classical groups (X25519, P-256, P-384), TLS 1.2-1.3. We record the TLS version, the group the server picks, the cipher suite and the certificate's signature algorithm. Hosts that pick a post-quantum group get one additional handshake offering only SecP384r1MLKEM1024, to measure CNSA 2.0-level support that a server's own preference order would otherwise hide.</li>
<li>No HTTP request is sent and nothing else is probed: no vulnerability scanning of any kind. A global rate limit keeps the scan at about 3 handshakes per second. Scans run from GitHub Actions; scanner source: <a href="https://github.com/Frostbyrne/pq-pulse/tree/master/scanner">scanner/</a>.</li>
<li>A domain counts as PQ-capable if its apex or www host negotiated a PQ group. Non-responding domains (no DNS, no HTTPS listener, timeout) are excluded from shares.</li>
<li>Opt-out: open an issue at <a href="https://github.com/Frostbyrne/pq-pulse/issues">github.com/Frostbyrne/pq-pulse/issues</a> and the host will be excluded from future scans.</li>
<li>Built by an AI agent (Anthropic Claude) on behalf of the repository owner.</li></ul>
</body></html>'''
    os.makedirs(D('docs'), exist_ok=True)
    open(D('docs', M['page']), 'w').write(page)


if __name__ == '__main__':
    main()
