# gitpeek

A local git diff viewer with an embedded web UI. Single binary, zero dependencies.

## Features

- 4 diff modes: **Staged**, **Uncommitted**, **Branch compare**, **Commit view**
- File sidebar with click-to-filter (click a file to isolate its diff)
- Keyboard shortcuts: `R` refresh, `J/K` navigate files, `[/]` navigate hunks, `1-4` switch modes, `Esc` show all files
- Nord-inspired dark theme (auto light mode)
- Manual refresh — no file watchers, no background processes

## Install

Requires [Go 1.21+](https://go.dev/dl/).

```bash
# Clone and build
cd gitpeek
go build -ldflags="-s -w" -o gitpeek .

# Install to PATH
cp gitpeek /usr/local/bin/

# Or symlink (rebuilds take effect immediately)
ln -sf "$(pwd)/gitpeek" /usr/local/bin/gitpeek
```

### Cross-compile

```bash
# Apple Silicon
GOOS=darwin GOARCH=arm64 go build -ldflags="-s -w" -o gitpeek-arm64 .

# Intel Mac
GOOS=darwin GOARCH=amd64 go build -ldflags="-s -w" -o gitpeek-amd64 .

# Universal binary (both architectures)
lipo -create -output gitpeek gitpeek-arm64 gitpeek-amd64

# Linux
GOOS=linux GOARCH=amd64 go build -ldflags="-s -w" -o gitpeek-linux .
```

### macOS Gatekeeper

If you receive a binary from someone else, macOS may block it. Fix with one of:

- **Right-click > Open** (first time only)
- **System Settings > Privacy & Security > Allow Anyway**
- `xattr -d com.apple.quarantine /path/to/gitpeek`

Building from source avoids this entirely.

## Usage

```bash
cd /path/to/any/git/repo
gitpeek
```

Opens your browser automatically. Default: random port. Override with `--port`:

```bash
gitpeek --port 3000
```

### Options

| Flag | Description |
|------|-------------|
| `--port` | Server port (default: random) |
| `--no-open` | Don't auto-open browser |
| `--dir` | Git repo path (default: current directory) |

## How it works

Single Go binary with the web UI embedded via `go:embed`. Runs a local HTTP server with 3 API endpoints:

- `GET /api/diff?mode={staged|uncommitted|branch|commit}&ref={branch|sha}`
- `GET /api/branches`
- `GET /api/status`

No external dependencies. No Node.js. No build step for the frontend.
