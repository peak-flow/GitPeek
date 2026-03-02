package main

import (
	"embed"
	"flag"
	"fmt"
	"os"

	"gitpeek/internal/server"
)

//go:embed web/*
var webFS embed.FS

func main() {
	port := flag.Int("port", 0, "Port to listen on (default: random available port)")
	noOpen := flag.Bool("no-open", false, "Don't open browser automatically")
	dir := flag.String("dir", "", "Git repository directory (default: current directory)")

	flag.Usage = func() {
		fmt.Fprintf(os.Stderr, "gitpeek — local git diff viewer\n\n")
		fmt.Fprintf(os.Stderr, "Usage: gitpeek [flags]\n\n")
		flag.PrintDefaults()
	}

	flag.Parse()

	// Skip "serve" subcommand if present
	args := flag.Args()
	if len(args) > 0 && args[0] == "serve" {
		// Already parsed flags, just ignore the subcommand word
	}

	repoDir := *dir
	if repoDir == "" {
		var err error
		repoDir, err = os.Getwd()
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error: %v\n", err)
			os.Exit(1)
		}
	}

	mux := server.New(repoDir, webFS)

	if err := server.ListenAndServe(mux, *port, !*noOpen); err != nil {
		fmt.Fprintf(os.Stderr, "Error: %v\n", err)
		os.Exit(1)
	}
}
