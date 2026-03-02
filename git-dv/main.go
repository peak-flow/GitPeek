package main

import (
	"flag"
	"fmt"
	"os"
)

func main() {
	port := flag.Int("port", 0, "Port to listen on (default: random available port)")
	noOpen := flag.Bool("no-open", false, "Don't open browser automatically")
	dir := flag.String("dir", "", "Git repository directory (default: current directory)")

	flag.Usage = func() {
		fmt.Fprintf(os.Stderr, "git-dv — local git diff viewer\n\n")
		fmt.Fprintf(os.Stderr, "Usage: git-dv [flags]\n\n")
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

	fmt.Printf("git-dv starting (port=%d, dir=%s, open=%v)\n", *port, repoDir, !*noOpen)
	// TODO: start server
}
