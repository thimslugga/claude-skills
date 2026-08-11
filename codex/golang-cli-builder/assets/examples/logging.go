// cmd/myapp/logging.go
package main

import (
	"log/slog"
	"os"
	"strings"

	"github.com/charmbracelet/log"
)

// setupLogging configures charmbracelet/log as the global logger.
// Because charmbracelet/log implements slog.Handler, we set it as the
// slog default so all log/slog calls in the codebase get styled output
// without any further changes.
//
// Colors auto-disable when stderr is not a terminal (e.g. when piped to a
// file or in CI), so no manual isTerminal check is needed.
func setupLogging(levelStr string) {
	level := parseLogLevel(levelStr)

	logger := log.NewWithOptions(os.Stderr, log.Options{
		Level:           level,
		ReportTimestamp: false, // omit timestamp for interactive CLI output
		ReportCaller:    false,
	})

	// Bridge: all log/slog calls now route through charmbracelet/log.
	slog.SetDefault(slog.New(logger))
}

func parseLogLevel(s string) log.Level {
	switch strings.ToLower(s) {
	case "debug":
		return log.DebugLevel
	case "warn", "warning":
		return log.WarnLevel
	case "error":
		return log.ErrorLevel
	default:
		return log.InfoLevel
	}
}

// === Using charmbracelet/log directly ===
//
// Structured key-value pairs follow the message argument.
// The logger renders keys/values in aligned columns with color.

func loggingExamples() {
	// Package-level helpers use the default logger
	log.Info("server starting", "addr", ":8080", "env", "prod")
	log.Warn("config file not found, using defaults", "path", "~/.myapp.yaml")
	log.Error("database connection failed", "dsn", "postgres://...", "error", "timeout")
	log.Debug("parsed config", "port", 8080, "host", "0.0.0.0")

	// === Named loggers for subsystems ===
	// WithPrefix returns a child logger — useful for tagging log output
	// from a specific subsystem without threading a logger everywhere.
	dbLog := log.WithPrefix("db")
	dbLog.Info("connected", "pool_size", 10)

	httpLog := log.With("component", "http")
	httpLog.Info("request", "method", "GET", "path", "/healthz", "status", 200)

	// === Fatal / panic variants ===
	// log.Fatal logs at error level then calls os.Exit(1)
	// log.Panic logs at error level then panics
	// Use sparingly — prefer returning errors up the call stack.
}

// === Custom logger with a specific output target ===
// Useful when a command needs to write logs to a file or a test buffer.

func newLogger(w *os.File, level log.Level) *log.Logger {
	return log.NewWithOptions(w, log.Options{
		Level:           level,
		ReportTimestamp: true,
	})
}
