// cmd/myapp/serve.go
package main

import "fmt"

// ServeCmd starts the HTTP server.
// Flags are declared as struct fields — no registration in init() needed.
type ServeCmd struct {
	Port int    `help:"Port to listen on"  short:"p" env:"MYAPP_PORT" default:"8080"`
	Host string `help:"Host to bind to"    env:"MYAPP_HOST"           default:"0.0.0.0"`
}

func (s *ServeCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "listening on %s:%d\n", s.Host, s.Port)
	// start server...
	return nil
}

// Command groups: nest subcommands under a parent struct tagged cmd:"".
// Kong renders them as separate sections in the help output automatically.
//
// Example:
//
//	type ManagementCmd struct {
//	    Serve   ServeCmd   `cmd:"" help:"Start the HTTP server"`
//	    Migrate MigrateCmd `cmd:"" help:"Run database migrations"`
//	}
//
//	type CLI struct {
//	    Management ManagementCmd `cmd:"" help:"Management commands"`
//	}
