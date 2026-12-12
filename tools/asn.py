"""IP -> ASN lookup using the free iptoasn.com ip2asn-combined.tsv(.gz) dataset (range start, end, ASN, country, name)."""
import bisect, gzip, ipaddress, os

PROVIDERS = {  # well-known CDN / cloud networks (ASN -> label)
    13335: 'Cloudflare', 209242: 'Cloudflare', 20940: 'Akamai', 16625: 'Akamai', 12222: 'Akamai', 21342: 'Akamai', 33905: 'Akamai',
    16509: 'Amazon (AWS/CloudFront)', 14618: 'Amazon (AWS/CloudFront)', 54113: 'Fastly', 15169: 'Google', 396982: 'Google',
    8075: 'Microsoft (Azure)', 8068: 'Microsoft (Azure)', 13414: 'Twitter', 32934: 'Meta', 19551: 'Imperva (Incapsula)',
    209: 'Lumen', 3356: 'Lumen', 14061: 'DigitalOcean', 63949: 'Akamai (Linode)', 22612: 'Namecheap', 46606: 'Unified Layer',
    26496: 'GoDaddy', 398324: 'Censys', 30081: 'CacheNetworks', 60068: 'CDN77', 54825: 'Packet', 36183: 'Akamai',
    53831: 'Squarespace', 30148: 'Sucuri (GoDaddy)', 209626: 'Enflow B.V.', 16276: 'OVH', 24940: 'Hetzner', 8560: 'IONOS', 397273: 'Render', 16397: 'Equinix',
}


class ASN:
    def __init__(self, path):
        op = gzip.open if path.endswith('.gz') else open
        self.starts, self.rows = [], []
        with op(path, 'rt', encoding='utf-8', errors='replace') as f:
            for line in f:
                p = line.rstrip('\n').split('\t')
                if len(p) < 5 or p[2] == '0':
                    continue
                try:
                    a, b = int(ipaddress.ip_address(p[0])), int(ipaddress.ip_address(p[1]))
                except ValueError:
                    continue
                self.starts.append(a); self.rows.append((a, b, int(p[2]), p[4]))
        order = sorted(range(len(self.starts)), key=lambda i: self.starts[i])
        self.starts = [self.starts[i] for i in order]; self.rows = [self.rows[i] for i in order]

    def lookup(self, ip):
        try:
            x = int(ipaddress.ip_address(ip))
        except ValueError:
            return None
        i = bisect.bisect_right(self.starts, x) - 1
        if i >= 0:
            a, b, asn, name = self.rows[i]
            if a <= x <= b:
                return asn, name
        return None


def load(path):
    return ASN(path) if path and os.path.exists(path) else None
