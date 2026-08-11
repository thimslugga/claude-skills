// cmd/myapp/config.go
package main

// Note: verify exact import paths for koanf v2 sub-modules in go.mod.
// The koanf repo uses separate Go modules per provider/parser under one repo.
//
//   go get github.com/knadh/koanf/v2
//   go get github.com/knadh/koanf/providers/file/v2
//   go get github.com/knadh/koanf/providers/env/v2
//   go get github.com/knadh/koanf/parsers/yaml/v2

import (
	"fmt"
	"log/slog"
	"os"
	"strings"

	"github.com/knadh/koanf/v2"
	"github.com/knadh/koanf/parsers/yaml"
	"github.com/knadh/koanf/providers/env"
	"github.com/knadh/koanf/providers/file"
	"github.com/knadh/koanf/providers/rawbytes"
)

// === Config Struct ===
// Use `koanf:"key"` tags. Keys must match the YAML/env names exactly.

type Config struct {
	Port     int    `koanf:"port"`
	Host     string `koanf:"host"`
	LogLevel string `koanf:"log_level"`
	Database struct {
		DSN     string `koanf:"dsn"`
		MaxConn int    `koanf:"max_conn"`
	} `koanf:"database"`
}

// === Complete Koanf Integration ===
// Koanf layers sources in load order — each Load call overrides previous values.
// Precedence (highest last): defaults → file → env vars.
// CLI flags are read directly from Kong struct fields (highest precedence).

func initConfigComplete(cfgFile string) (*koanf.Koanf, error) {
	k := koanf.New(".")

	// 1. Defaults (lowest precedence)
	defaults := []byte(`
port: 8080
host: "0.0.0.0"
log_level: "info"
database:
  max_conn: 10
`)
	k.Load(rawbytes.Provider(defaults), yaml.Parser())

	// 2. Config file
	path := cfgFile
	if path == "" {
		home, _ := os.UserHomeDir()
		path = home + "/.myapp.yaml"
	}
	if err := k.Load(file.Provider(path), yaml.Parser()); err != nil {
		if !os.IsNotExist(err) {
			return nil, fmt.Errorf("reading config: %w", err)
		}
	}

	// 3. Environment variables (highest precedence among persistent sources)
	// MYAPP_PORT → "port", MYAPP_DATABASE_DSN → "database.dsn"
	k.Load(env.Provider("MYAPP_", ".", func(s string) string {
		s = strings.TrimPrefix(s, "MYAPP_")
		s = strings.ToLower(s)
		s = strings.ReplaceAll(s, "_", ".")  // MYAPP_DATABASE_DSN → "database.dsn"
		return s
	}), nil)

	return k, nil
}

// === Unmarshaling into Structs ===

func loadConfig(k *koanf.Koanf) (Config, error) {
	var cfg Config
	if err := k.Unmarshal("", &cfg); err != nil {
		return Config{}, fmt.Errorf("unmarshaling config: %w", err)
	}
	return cfg, nil
}

// === Direct Key Access ===
// When you don't want to unmarshal a full struct:

func directAccess(k *koanf.Koanf) {
	port := k.Int("port")
	host := k.String("host")
	dsn := k.String("database.dsn") // nested keys use the delimiter (".")
	_ = port
	_ = host
	_ = dsn
}

// === Watching Config File Changes ===
// For long-running processes (servers, daemons).
// Use the fsnotify-based file watcher provider.

func watchConfig(k *koanf.Koanf, path string) {
	w, err := filewatcher.NewWithConf(filewatcher.Conf{
		// see koanf/providers/file documentation for watcher setup
	})
	if err != nil {
		slog.Error("config watcher failed", "error", err)
		return
	}
	w.Watch(path, func(_ fsnotify.Event, err error) {
		if err != nil {
			slog.Error("config watch error", "error", err)
			return
		}
		if err := k.Load(file.Provider(path), yaml.Parser()); err != nil {
			slog.Error("config reload failed", "error", err)
			return
		}
		slog.Info("config reloaded", "file", path)
	})
}
