#!/usr/bin/env python3
"""Build hosts.tsv (host, domain, group, subgroup) for a dataset.

  build_hosts.py federal  current-federal.csv  OUT     # CISA federal .gov; group = Organization name
  build_hosts.py dotgov   current-full.csv     OUT     # non-federal .gov; group = State, subgroup = Domain type
  build_hosts.py tranco   top-1m.csv           OUT [SEED]  # top 10k + seeded 10k sample of ranks 10,001-1M
  build_hosts.py sp500    sp500-list.csv             OUT     # columns: rank,company,domain
Apex and www. host are both scanned.
"""
import csv, random, sys

STATES = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California', 'CO': 'Colorado', 'CT': 'Connecticut',
          'DE': 'Delaware', 'DC': 'District of Columbia', 'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois',
          'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana', 'ME': 'Maine', 'MD': 'Maryland',
          'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota', 'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana',
          'NE': 'Nebraska', 'NV': 'Nevada', 'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
          'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon', 'PA': 'Pennsylvania',
          'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota', 'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah',
          'VT': 'Vermont', 'VA': 'Virginia', 'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming',
          'PR': 'Puerto Rico', 'GU': 'Guam', 'VI': 'U.S. Virgin Islands', 'AS': 'American Samoa', 'MP': 'Northern Mariana Islands'}


def main():
    ds, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    entries = []  # (domain, group, subgroup)
    if ds in ('federal', 'dotgov'):
        for r in csv.DictReader(open(src, newline='', encoding='utf-8')):
            d = (r.get('Domain name') or r.get('Domain Name') or '').strip().lower()
            t = (r.get('Domain type') or '').strip()
            if not d:
                continue
            fed = t.startswith('Federal')
            if ds == 'federal' and (fed or not t):
                entries.append((d, (r.get('Organization name') or '').strip(), (r.get('Suborganization name') or '').strip()))
            elif ds == 'dotgov' and t and not fed:
                st = (r.get('State') or '').strip().upper()
                entries.append((d, STATES.get(st, st or 'unknown'), t))
    elif ds == 'tranco':
        seed = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        doms = [line.strip().split(',')[1].lower() for line in open(src) if ',' in line]
        top, rest = doms[:10000], doms[10000:]
        sample = random.Random(seed).sample(rest, min(10000, len(rest)))
        entries = [(d, 'Tranco top 10k', '') for d in top] + [(d, 'Tranco 10k-1M (random sample)', '') for d in sample]
    elif ds == 'sp500':
        for r in csv.DictReader(open(src, newline='', encoding='utf-8')):
            d = r['domain'].strip().lower().removeprefix('https://').removeprefix('http://').removeprefix('www.').strip('/')
            if d:
                entries.append((d, 'S&P 500', r.get('company', '')))
    else:
        sys.exit(f'unknown dataset {ds}')
    seen = set()
    with open(out, 'w') as fh:
        fh.write('host\tdomain\tagency\torganization\n')
        for d, g, sg in entries:
            for h in (d, 'www.' + d):
                if h in seen:
                    continue
                seen.add(h); fh.write(f'{h}\t{d}\t{g}\t{sg}\n')
    print(len(entries), 'domains ->', len(seen), 'hosts')


if __name__ == '__main__':
    main()
