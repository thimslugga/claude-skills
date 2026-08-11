// cmd/myapp/root.go
package main

import (
	"fmt"
	"io"
	"log/slog"
	"os"
	"strings"

	"github.com/alecthomas/kong"
	"github.com/knadh/koanf/v2"
	"github.com/knadh/koanf/parsers/yaml"
	"github.com/knadh/koanf/providers/env"
	"github.com/knadh/koanf/providers/file"
)

// AppContext holds shared resources passed to every command's Run method.
// Inject io.Writer here (not os.Stdout) so commands are testable.
type AppContext struct {
	K      *koanf.Koanf
	Stdout io.Writer
	Stderr io.Writer
}

// CLI is the root command struct. The entire command tree is declared here.
// Global flags are fields; subcommands are embedded structs tagged with cmd:"".
type CLI struct {
	Config   string `help:"Config file (default $HOME/.myapp.yaml)" short:"c" optional:""`
	LogLevel string `help:"Log level (debug, info, warn, error)"   env:"MYAPP_LOG_LEVEL" default:"info"`

	Serve   ServeCmd   `cmd:"" help:"Start the HTTP server"`
	Version VersionCmd `cmd:"" help:"Print version information"`
	Deploy  DeployCmd  `cmd:"" help:"Deploy to an environment"`
}

func Execute() {
	var cli CLI
	ctx := kong.Parse(&cli,
		kong.Name("myapp"),
		kong.Description("A brief description of your application."),
		kong.UsageOnError(),
	)

	k, err := initConfig(cli.Config)
	if err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}

	setupLogging(cli.LogLevel)

	appCtx := &AppContext{
		K:      k,
		Stdout: os.Stdout,
		Stderr: os.Stderr,
	}
	if err := ctx.Run(appCtx); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
}

func initConfig(cfgFile string) (*koanf.Koanf, error) {
	k := koanf.New(".")

	// Resolve config file path
	path := cfgFile
	if path == "" {
		home, err := os.UserHomeDir()
		if err != nil {
			return nil, fmt.Errorf("finding home directory: %w", err)
		}
		path = home + "/.myapp.yaml"
	}

	// Layer 1: config file (lowest precedence among explicit sources)
	if err := k.Load(file.Provider(path), yaml.Parser()); err != nil {
		// Ignore missing file; fail on parse errors
		if !os.IsNotExist(err) {
			return nil, fmt.Errorf("reading config: %w", err)
		}
	}

	// Layer 2: environment variables (MYAPP_PORT → "port", MYAPP_LOG_LEVEL → "log_level")
	k.Load(env.Provider("MYAPP_", ".", func(s string) string {
		return strings.ToLower(strings.TrimPrefix(s, "MYAPP_"))
	}), nil)

	// Note: CLI flags are the highest-precedence layer and are read directly
	// from the Kong-parsed struct fields — no manual binding needed.

	return k, nil
}

func setupLogging(levelStr string) {
	level := slog.LevelInfo
	switch strings.ToLower(levelStr) {
	case "debug":
		level = slog.LevelDebug
	case "warn":
		level = slog.LevelWarn
	case "error":
		level = slog.LevelError
	}
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stderr, &slog.HandlerOptions{Level: level})))
}
