#!/usr/bin/env python3
"""Build hosts.tsv (apex + www.) from CISA's cisagov/dotgov-data current-federal.csv."""
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], newline='', encoding='utf-8')))
key = lambda r, *names: next((r[n] for n in names if n in r and r[n]), '')
out = open(sys.argv[2], 'w')
out.write('host\tdomain\tagency\torganization\n')
seen = set()
for r in rows:
    d = key(r, 'Domain name', 'Domain Name', 'domain_name').strip().lower()
    if not d: continue
    ag = key(r, 'Agency', 'Organization name').strip(); org = key(r, 'Suborganization name').strip()
    for h in (d, 'www.' + d):
        if h in seen: continue
        seen.add(h); out.write(f'{h}\t{d}\t{ag}\t{org}\n')
print(len(rows), 'domains ->', len(seen), 'hosts')
