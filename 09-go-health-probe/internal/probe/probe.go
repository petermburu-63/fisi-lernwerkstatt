package probe

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net"
	"net/http"
	"net/url"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"
)

// Target beschreibt ein einzelnes DNS-, TCP- oder HTTP(S)-Pruefziel.
type Target struct {
	Name            string `json:"name"`
	Type            string `json:"type"`
	Host            string `json:"host,omitempty"`
	Port            int    `json:"port,omitempty"`
	URL             string `json:"url,omitempty"`
	ExpectStatusMin int    `json:"expect_status_min,omitempty"`
	ExpectStatusMax int    `json:"expect_status_max,omitempty"`
}

// Result enthaelt das strukturierte Ergebnis eines Prueflaufs.
type Result struct {
	Name             string `json:"name"`
	Type             string `json:"type"`
	Target           string `json:"target"`
	OK               bool   `json:"ok"`
	LatencyMS        int64  `json:"latency_ms"`
	StatusCode       int    `json:"status_code,omitempty"`
	TLSDaysRemaining *int   `json:"tls_days_remaining,omitempty"`
	Detail           string `json:"detail"`
	CheckedAt        string `json:"checked_at"`
}

// Options steuert Timeouts, Parallelitaet und TLS-Ablaufwarnungen.
type Options struct {
	Timeout     time.Duration
	Concurrency int
	TLSWarnDays int
	HTTPClient  *http.Client
	Resolver    *net.Resolver
}

// LoadTargets liest und validiert eine JSON-Zieldatei streng (keine unbekannten Felder).
func LoadTargets(path string) ([]Target, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("open targets: %w", err)
	}
	defer file.Close()

	var targets []Target
	dec := json.NewDecoder(file)
	dec.DisallowUnknownFields()
	if err := dec.Decode(&targets); err != nil {
		return nil, fmt.Errorf("decode targets: %w", err)
	}
	var trailing any
	if err := dec.Decode(&trailing); !errors.Is(err, io.EOF) {
		return nil, errors.New("unexpected trailing JSON data in targets file")
	}
	if len(targets) == 0 {
		return nil, errors.New("targets list must not be empty")
	}
	for i := range targets {
		if err := ValidateTarget(&targets[i]); err != nil {
			return nil, fmt.Errorf("target[%d]: %w", i, err)
		}
	}
	return targets, nil
}

// ValidateTarget prueft Typ, Adresse, Port und Statusbereich.
func ValidateTarget(t *Target) error {
	t.Type = strings.ToLower(strings.TrimSpace(t.Type))
	t.Name = strings.TrimSpace(t.Name)
	t.Host = strings.TrimSpace(t.Host)
	t.URL = strings.TrimSpace(t.URL)
	if t.Name == "" {
		return errors.New("name is required")
	}
	switch t.Type {
	case "dns":
		if t.Host == "" {
			return errors.New("host is required for dns target")
		}
	case "tcp":
		if t.Host == "" {
			return errors.New("host is required for tcp target")
		}
		if t.Port < 1 || t.Port > 65535 {
			return fmt.Errorf("port %d out of range 1..65535", t.Port)
		}
	case "http":
		parsed, err := url.Parse(t.URL)
		if err != nil || parsed.Host == "" {
			return errors.New("valid http or https url is required")
		}
		scheme := strings.ToLower(parsed.Scheme)
		if scheme != "http" && scheme != "https" {
			return fmt.Errorf("unsupported URL scheme %q", parsed.Scheme)
		}
		if t.ExpectStatusMin == 0 {
			t.ExpectStatusMin = 200
		}
		if t.ExpectStatusMax == 0 {
			t.ExpectStatusMax = 399
		}
		if t.ExpectStatusMin < 100 || t.ExpectStatusMax > 599 ||
			t.ExpectStatusMin > t.ExpectStatusMax {
			return errors.New("invalid expected HTTP status range")
		}
	default:
		return fmt.Errorf("unsupported target type %q", t.Type)
	}
	return nil
}

// RunAll fuehrt alle Pruefungen mit begrenztem Worker-Pool in stabiler Reihenfolge aus.
func RunAll(ctx context.Context, targets []Target, opts Options) []Result {
	if opts.Timeout <= 0 {
		opts.Timeout = 4 * time.Second
	}
	if opts.Concurrency <= 0 {
		opts.Concurrency = 4
	}
	if opts.Concurrency > len(targets) {
		opts.Concurrency = len(targets)
	}
	if opts.Resolver == nil {
		opts.Resolver = net.DefaultResolver
	}
	createdClient := false
	if opts.HTTPClient == nil {
		opts.HTTPClient = &http.Client{Timeout: opts.Timeout}
		createdClient = true
	}
	if createdClient {
		defer opts.HTTPClient.CloseIdleConnections()
	}

	type job struct {
		index  int
		target Target
	}
	jobs := make(chan job, len(targets))
	results := make([]Result, len(targets))

	var wg sync.WaitGroup
	for w := 0; w < opts.Concurrency; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := range jobs {
				results[j.index] = Check(ctx, j.target, opts)
			}
		}()
	}

	for i, target := range targets {
		jobs <- job{index: i, target: target}
	}
	close(jobs)
	wg.Wait()
	return results
}

// Check fuehrt genau eine Pruefung mit eigenem Timeout-Kontext aus.
func Check(parent context.Context, t Target, opts Options) Result {
	targetCtx, cancel := context.WithTimeout(parent, opts.Timeout)
	defer cancel()

	start := time.Now()
	res := Result{
		Name:      t.Name,
		Type:      t.Type,
		CheckedAt: start.UTC().Format(time.RFC3339),
	}

	switch t.Type {
	case "dns":
		res.Target = t.Host
		checkDNS(targetCtx, t, opts, &res)
	case "tcp":
		res.Target = net.JoinHostPort(t.Host, strconv.Itoa(t.Port))
		checkTCP(targetCtx, res.Target, opts, &res)
	case "http":
		res.Target = t.URL
		checkHTTP(targetCtx, t, opts, &res)
	default:
		res.Detail = fmt.Sprintf("unsupported target type %q", t.Type)
	}

	res.LatencyMS = time.Since(start).Milliseconds()
	return res
}

func checkDNS(ctx context.Context, t Target, opts Options, res *Result) {
	addrs, err := opts.Resolver.LookupIPAddr(ctx, t.Host)
	if err != nil {
		res.Detail = err.Error()
		return
	}
	if len(addrs) == 0 {
		res.Detail = "no IP addresses returned"
		return
	}
	res.OK = true
	res.Detail = fmt.Sprintf("resolved %s (%d records)", addrs[0].IP.String(), len(addrs))
}

func checkTCP(ctx context.Context, address string, opts Options, res *Result) {
	dialer := net.Dialer{Timeout: opts.Timeout}
	conn, err := dialer.DialContext(ctx, "tcp", address)
	if err != nil {
		res.Detail = err.Error()
		return
	}
	_ = conn.Close()
	res.OK = true
	res.Detail = "tcp handshake succeeded"
}

func doRequest(ctx context.Context, client *http.Client, method, rawURL string) (*http.Response, error) {
	req, err := http.NewRequestWithContext(ctx, method, rawURL, nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("User-Agent", "fisi-healthprobe/1.0")
	return client.Do(req)
}

func checkHTTP(ctx context.Context, t Target, opts Options, res *Result) {
	minCode, maxCode := t.ExpectStatusMin, t.ExpectStatusMax
	if minCode == 0 {
		minCode = 200
	}
	if maxCode == 0 {
		maxCode = 399
	}

	resp, err := doRequest(ctx, opts.HTTPClient, http.MethodHead, t.URL)
	if err != nil {
		res.Detail = err.Error()
		return
	}
	if resp.StatusCode == http.StatusForbidden || resp.StatusCode == http.StatusMethodNotAllowed {
		_ = resp.Body.Close()
		resp, err = doRequest(ctx, opts.HTTPClient, http.MethodGet, t.URL)
		if err != nil {
			res.Detail = err.Error()
			return
		}
	}
	defer resp.Body.Close()
	_, _ = io.Copy(io.Discard, io.LimitReader(resp.Body, 4096))

	res.StatusCode = resp.StatusCode
	if resp.StatusCode < minCode || resp.StatusCode > maxCode {
		res.Detail = fmt.Sprintf("HTTP %d outside expected [%d..%d]", resp.StatusCode, minCode, maxCode)
		return
	}

	if resp.TLS != nil && len(resp.TLS.PeerCertificates) > 0 {
		earliest := resp.TLS.PeerCertificates[0].NotAfter
		for _, cert := range resp.TLS.PeerCertificates[1:] {
			if cert.NotAfter.Before(earliest) {
				earliest = cert.NotAfter
			}
		}
		days := int(math.Floor(time.Until(earliest).Hours() / 24.0))
		res.TLSDaysRemaining = &days
		if opts.TLSWarnDays > 0 && days < opts.TLSWarnDays {
			res.Detail = fmt.Sprintf("HTTP %d, TLS cert expires in %d days (< %d)", resp.StatusCode, days, opts.TLSWarnDays)
			return
		}
		res.OK = true
		res.Detail = fmt.Sprintf("HTTP %d, TLS valid (%d days left)", resp.StatusCode, days)
		return
	}

	res.OK = true
	res.Detail = fmt.Sprintf("HTTP %d", resp.StatusCode)
}
