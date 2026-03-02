package server

import (
	"embed"
	"fmt"
	"io/fs"
	"net"
	"net/http"
	"os/exec"
	"runtime"
)

// New creates and returns a configured HTTP server.
func New(repoDir string, webFS embed.FS) *http.ServeMux {
	mux := http.NewServeMux()
	h := &handler{repoDir: repoDir}

	// API routes
	mux.HandleFunc("GET /api/diff", h.handleDiff)
	mux.HandleFunc("GET /api/branches", h.handleBranches)
	mux.HandleFunc("GET /api/status", h.handleStatus)

	// Serve embedded frontend
	webSub, err := fs.Sub(webFS, "web")
	if err != nil {
		panic(fmt.Sprintf("failed to get web sub-filesystem: %v", err))
	}
	mux.Handle("GET /", http.FileServer(http.FS(webSub)))

	return mux
}

// ListenAndServe starts the server. If port is 0, picks a random available port.
func ListenAndServe(mux *http.ServeMux, port int, openBrowser bool) error {
	addr := fmt.Sprintf(":%d", port)
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("failed to listen on %s: %w", addr, err)
	}

	actualAddr := ln.Addr().(*net.TCPAddr)
	url := fmt.Sprintf("http://localhost:%d", actualAddr.Port)
	fmt.Printf("gitpeek serving at %s\n", url)
	fmt.Println("Press Ctrl+C to stop")

	if openBrowser {
		openURL(url)
	}

	return http.Serve(ln, mux)
}

func openURL(url string) {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "darwin":
		cmd = exec.Command("open", url)
	case "linux":
		cmd = exec.Command("xdg-open", url)
	case "windows":
		cmd = exec.Command("cmd", "/c", "start", url)
	}
	if cmd != nil {
		_ = cmd.Start()
	}
}
