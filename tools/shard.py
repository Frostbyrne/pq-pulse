#!/usr/bin/env python3
"""shard.py hosts.tsv optout.txt SHARD NSHARDS > shard.tsv  (drops opted-out hosts and domains)"""
import sys
hosts, optout, k, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
out = {l.strip().lower() for l in open(optout) if l.strip() and not l.startswith('#')}
lines = open(hosts).read().splitlines()
print(lines[0])
for i, l in enumerate(lines[1:]):
    h, d = l.split('\t')[:2]
    if h in out or d in out: continue
    if i % n == k: print(l)
