// pq-pulse scanner: one polite TLS handshake per host recording which key-exchange group the server
// selects when offered post-quantum hybrids (X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024) and
// classical groups. Hosts that negotiate a PQ group get ONE extra handshake offering only
// SecP384r1MLKEM1024 (the CNSA 2.0-level hybrid), because servers that apply their own preference order
// would otherwise hide it. No HTTP request is sent and no vulnerability probing of any kind is done.
//
// usage: scanner -in hosts.tsv -out results.jsonl [-rate 3] [-workers 8]
// hosts.tsv columns: host <TAB> domain <TAB> agency <TAB> organization
package main

import (
	"bufio"
	"context"
	"crypto/tls"
	"crypto/x509"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"net"
	"os"
	"runtime"
	"strings"
	"sync"
	"time"
)

type Result struct {
	Host        string `json:"host"`
	Domain      string `json:"domain"`
	Agency      string `json:"agency"`
	Org         string `json:"organization"`
	Time        string `json:"time"`
	Status      string `json:"status"` // ok | dns | refused | timeout | tls_error | other
	Detail      string `json:"detail,omitempty"`
	TLSVersion  string `json:"tls_version,omitempty"`
	Group       string `json:"group,omitempty"`
	PQ          bool   `json:"pq"`
	Cipher      string `json:"cipher,omitempty"`
	CertSigAlg  string `json:"cert_sig_alg,omitempty"`
	CertKeyAlg  string `json:"cert_key_alg,omitempty"`
	CertValid   bool   `json:"cert_chain_valid"`
	CNSAHybrid  *bool  `json:"cnsa_hybrid_secp384r1mlkem1024,omitempty"`
	IP          string `json:"ip,omitempty"`
	Scanner     string `json:"scanner"`
}

var pqGroups = map[tls.CurveID]bool{tls.X25519MLKEM768: true, tls.SecP256r1MLKEM768: true, tls.SecP384r1MLKEM1024: true}

func classify(err error) string {
	var dnsErr *net.DNSError
	var opErr *net.OpError
	switch {
	case errors.As(err, &dnsErr):
		return "dns"
	case errors.Is(err, context.DeadlineExceeded) || strings.Contains(err.Error(), "timeout"):
		return "timeout"
	case errors.As(err, &opErr) && strings.Contains(err.Error(), "refused"):
		return "refused"
	case strings.Contains(err.Error(), "tls:") || strings.Contains(err.Error(), "remote error"):
		return "tls_error"
	}
	return "other"
}

func handshake(host string, groups []tls.CurveID, timeout time.Duration) (*tls.ConnectionState, error) {
	st, _, err := handshakeIP(host, groups, timeout)
	return st, err
}

func handshakeIP(host string, groups []tls.CurveID, timeout time.Duration) (*tls.ConnectionState, string, error) {
	d := &net.Dialer{Timeout: timeout}
	cfg := &tls.Config{ServerName: host, InsecureSkipVerify: true, MinVersion: tls.VersionTLS12, CurvePreferences: groups}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	c, err := (&tls.Dialer{NetDialer: d, Config: cfg}).DialContext(ctx, "tcp", net.JoinHostPort(host, "443"))
	if err != nil {
		return nil, "", err
	}
	st := c.(*tls.Conn).ConnectionState()
	ip := ""
	if a, ok := c.RemoteAddr().(*net.TCPAddr); ok {
		ip = a.IP.String()
	}
	c.Close()
	return &st, ip, nil
}

func main() {
	in := flag.String("in", "", "hosts.tsv")
	out := flag.String("out", "results.jsonl", "output")
	rate := flag.Float64("rate", 3, "max handshakes per second (global)")
	workers := flag.Int("workers", 8, "concurrent workers")
	timeout := flag.Duration("timeout", 8*time.Second, "per-handshake timeout")
	flag.Parse()
	f, err := os.Open(*in)
	if err != nil {
		panic(err)
	}
	var rows [][]string
	sc := bufio.NewScanner(f)
	for sc.Scan() {
		p := strings.Split(sc.Text(), "\t")
		if len(p) >= 4 && p[0] != "host" {
			rows = append(rows, p)
		}
	}
	tick := time.NewTicker(time.Duration(float64(time.Second) / *rate))
	defer tick.Stop()
	jobs := make(chan []string)
	results := make(chan Result)
	var wg sync.WaitGroup
	roots, _ := x509.SystemCertPool()
	for w := 0; w < *workers; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for r := range jobs {
				res := Result{Host: r[0], Domain: r[1], Agency: r[2], Org: r[3], Time: time.Now().UTC().Format(time.RFC3339), Scanner: "pq-pulse/1 " + runtime.Version()}
				<-tick.C
				st, ip, err := handshakeIP(r[0], []tls.CurveID{tls.X25519MLKEM768, tls.SecP256r1MLKEM768, tls.SecP384r1MLKEM1024, tls.X25519, tls.CurveP256, tls.CurveP384}, *timeout)
				if err != nil {
					res.Status, res.Detail = classify(err), truncate(err.Error(), 160)
				} else {
					res.Status = "ok"
					res.IP = ip
					res.TLSVersion = tls.VersionName(st.Version)
					res.Group = st.CurveID.String()
					res.PQ = pqGroups[st.CurveID]
					res.Cipher = tls.CipherSuiteName(st.CipherSuite)
					if len(st.PeerCertificates) > 0 {
						leaf := st.PeerCertificates[0]
						res.CertSigAlg, res.CertKeyAlg = leaf.SignatureAlgorithm.String(), leaf.PublicKeyAlgorithm.String()
						inter := x509.NewCertPool()
						for _, c := range st.PeerCertificates[1:] {
							inter.AddCert(c)
						}
						_, verr := leaf.Verify(x509.VerifyOptions{DNSName: r[0], Roots: roots, Intermediates: inter})
						res.CertValid = verr == nil
					}
					if res.PQ && st.CurveID != tls.SecP384r1MLKEM1024 {
						<-tick.C
						_, err2 := handshake(r[0], []tls.CurveID{tls.SecP384r1MLKEM1024}, *timeout)
						ok := err2 == nil
						res.CNSAHybrid = &ok
					} else if res.PQ {
						ok := true
						res.CNSAHybrid = &ok
					}
				}
				results <- res
			}
		}()
	}
	go func() {
		for _, r := range rows {
			jobs <- r
		}
		close(jobs)
		wg.Wait()
		close(results)
	}()
	o, _ := os.Create(*out)
	enc := json.NewEncoder(o)
	n := 0
	for r := range results {
		enc.Encode(r)
		n++
		if n%200 == 0 {
			fmt.Fprintf(os.Stderr, "%d/%d\n", n, len(rows))
		}
	}
	o.Close()
	fmt.Fprintf(os.Stderr, "done %d hosts\n", n)
}

func truncate(s string, n int) string {
	if len(s) > n {
		return s[:n]
	}
	return s
}
