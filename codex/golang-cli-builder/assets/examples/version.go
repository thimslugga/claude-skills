// cmd/myapp/version.go
package main

import (
	"fmt"
	"runtime/debug"
)

// Set via ldflags at build time — see build command at the bottom of this file.
var (
	version = "dev"
	commit  = "unknown"
	date    = "unknown"
)

// VersionCmd prints version and build information.
type VersionCmd struct{}

func (v *VersionCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "myapp %s (commit: %s, built: %s)\n", version, commit, date)

	if info, ok := debug.ReadBuildInfo(); ok {
		fmt.Fprintf(ctx.Stdout, "go: %s\n", info.GoVersion)
	}
	return nil
}

// Build with:
//
//   go build -ldflags "-X main.version=1.2.3 \
//     -X main.commit=$(git rev-parse --short HEAD) \
//     -X main.date=$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
//     -o bin/myapp ./cmd/myapp
