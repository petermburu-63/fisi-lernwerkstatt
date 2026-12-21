package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"net/http"
	"os"
	"time"

	"github.com/petermburu-63/fisi-lernwerkstatt/09-go-health-probe/internal/probe"
)

func main() {
	targetsPath := flag.String("targets", "targets.example.json", "Path to JSON target definitions")
	timeout := flag.Duration("timeout", 4*time.Second, "Per-target timeout")
	concurrency := flag.Int("concurrency", 4, "Maximum concurrent checks")
	tlsWarnDays := flag.Int("tls-warn-days", 14, "Fail HTTPS checks when cert expires in fewer days (0 disables)")
	jsonOut := flag.Bool("json", false, "Emit structured JSON report")
	flag.Parse()

	if flag.NArg() != 0 {
		fmt.Fprintf(os.Stderr, "FEHLER: Unerwartete Argumente: %v\n", flag.Args())
		os.Exit(2)
	}
	if *timeout <= 0 || *concurrency < 1 || *tlsWarnDays < 0 {
		fmt.Fprintln(os.Stderr, "FEHLER: timeout > 0, concurrency >= 1 und tls-warn-days >= 0 erforderlich.")
		os.Exit(2)
	}

	targets, err := probe.LoadTargets(*targetsPath)
	if err != nil {
		fmt.Fprintf(os.Stderr, "FEHLER: %v\n", err)
		os.Exit(2)
	}

	client := &http.Client{Timeout: *timeout}
	results := probe.RunAll(context.Background(), targets, probe.Options{
		Timeout:     *timeout,
		Concurrency: *concurrency,
		TLSWarnDays: *tlsWarnDays,
		HTTPClient:  client,
	})
	client.CloseIdleConnections()

	failed := 0
	for _, r := range results {
		if !r.OK {
			failed++
		}
	}

	if *jsonOut {
		payload := struct {
			Total   int            `json:"total"`
			Failed  int            `json:"failed"`
			Results []probe.Result `json:"results"`
		}{
			Total:   len(results),
			Failed:  failed,
			Results: results,
		}
		enc := json.NewEncoder(os.Stdout)
		enc.SetIndent("", "  ")
		if err := enc.Encode(payload); err != nil {
			fmt.Fprintf(os.Stderr, "FEHLER: JSON-Ausgabe fehlgeschlagen: %v\n", err)
			os.Exit(2)
		}
	} else {
		fmt.Println("=== Parallele Dienstpruefung (Go) ===")
		for _, r := range results {
			status := "OK"
			if !r.OK {
				status = "FAIL"
			}
			fmt.Printf("[%-4s] %-4s %-20s %-26s %4d ms  %s\n",
				status, r.Type, r.Name, r.Target, r.LatencyMS, r.Detail)
		}
		fmt.Printf("\nGesamt: %d  Fehlgeschlagen: %d\n", len(results), failed)
	}

	if failed > 0 {
		os.Exit(1)
	}
}
