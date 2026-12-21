package probe

import (
	"context"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestCheckTCPAndClosedPort(t *testing.T) {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	addr := ln.Addr().(*net.TCPAddr)
	defer ln.Close()

	opts := Options{Timeout: 2 * time.Second, Concurrency: 2}
	okRes := Check(context.Background(), Target{
		Name: "open-local",
		Type: "tcp",
		Host: "127.0.0.1",
		Port: addr.Port,
	}, opts)
	if !okRes.OK {
		t.Fatalf("expected open port to pass, got detail=%s", okRes.Detail)
	}

	closedLn, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen closed: %v", err)
	}
	closedPort := closedLn.Addr().(*net.TCPAddr).Port
	_ = closedLn.Close()

	failRes := Check(context.Background(), Target{
		Name: "closed-local",
		Type: "tcp",
		Host: "127.0.0.1",
		Port: closedPort,
	}, opts)
	if failRes.OK {
		t.Fatalf("expected closed port to fail")
	}
}

func TestCheckHTTPFallbackAndStatusRange(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/no-head":
			if r.Method == http.MethodHead {
				w.WriteHeader(http.StatusMethodNotAllowed)
				return
			}
			w.WriteHeader(http.StatusOK)
		case "/boom":
			w.WriteHeader(http.StatusInternalServerError)
		default:
			w.WriteHeader(http.StatusOK)
		}
	}))
	defer srv.Close()

	opts := Options{Timeout: 2 * time.Second, HTTPClient: srv.Client()}

	r1 := Check(context.Background(), Target{
		Name: "head-fallback", Type: "http", URL: srv.URL + "/no-head",
	}, opts)
	if !r1.OK || r1.StatusCode != http.StatusOK {
		t.Fatalf("expected fallback GET 200, got ok=%v code=%d detail=%s", r1.OK, r1.StatusCode, r1.Detail)
	}

	r2 := Check(context.Background(), Target{
		Name: "server-error", Type: "http", URL: srv.URL + "/boom",
	}, opts)
	if r2.OK || r2.StatusCode != http.StatusInternalServerError {
		t.Fatalf("expected 500 failure, got ok=%v code=%d", r2.OK, r2.StatusCode)
	}
}

func TestCheckTLSExpiryWarning(t *testing.T) {
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
	}))
	defer srv.Close()

	// httptest TLS certificates are valid for 10 years by default; asking for 36500 days must warn.
	opts := Options{
		Timeout:     2 * time.Second,
		TLSWarnDays: 36500,
		HTTPClient:  srv.Client(),
	}
	res := Check(context.Background(), Target{
		Name: "tls-warn", Type: "http", URL: srv.URL,
	}, opts)
	if res.TLSDaysRemaining == nil {
		t.Fatalf("expected tls_days_remaining to be populated")
	}
	if res.OK {
		t.Fatalf("expected TLS warning failure, got detail=%s", res.Detail)
	}
}

func TestRunAllPreservesOrder(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/slow" {
			time.Sleep(30 * time.Millisecond)
		}
		w.WriteHeader(http.StatusOK)
	}))
	defer srv.Close()

	targets := []Target{
		{Name: "first-slow", Type: "http", URL: srv.URL + "/slow"},
		{Name: "second-fast", Type: "http", URL: srv.URL + "/fast"},
		{Name: "third-dns", Type: "dns", Host: "localhost"},
	}
	results := RunAll(context.Background(), targets, Options{
		Timeout:     2 * time.Second,
		Concurrency: 3,
		HTTPClient:  srv.Client(),
	})
	if len(results) != 3 {
		t.Fatalf("expected 3 results, got %d", len(results))
	}
	for i, want := range []string{"first-slow", "second-fast", "third-dns"} {
		if results[i].Name != want {
			t.Fatalf("index %d: got %s, want %s", i, results[i].Name, want)
		}
	}
}

func TestLoadTargetsRejectsInvalidConfig(t *testing.T) {
	dir := t.TempDir()
	badPath := filepath.Join(dir, "bad.json")
	err := os.WriteFile(badPath, []byte(`[{"name":"x","type":"http","url":"ftp://example.com"}]`), 0o600)
	if err != nil {
		t.Fatalf("write: %v", err)
	}
	if _, err := LoadTargets(badPath); err == nil {
		t.Fatalf("expected invalid scheme to fail")
	}

	unknownField := filepath.Join(dir, "unknown.json")
	err = os.WriteFile(unknownField, []byte(`[{"name":"x","type":"dns","host":"localhost","extra":1}]`), 0o600)
	if err != nil {
		t.Fatalf("write: %v", err)
	}
	if _, err := LoadTargets(unknownField); err == nil {
		t.Fatalf("expected unknown field to fail")
	}
}
