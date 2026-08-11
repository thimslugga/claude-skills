// cmd/myapp/config_formats.go
package main

// This file shows YAML and TOML support in two contexts:
//   1. As Koanf parsers (drop-in replacement for the yaml.Parser() in config.go)
//   2. Direct marshal/unmarshal when you need more control than Koanf provides

import (
	"fmt"
	"os"

	goyaml "github.com/goccy/go-yaml"
	"github.com/knadh/koanf/v2"
	"github.com/knadh/koanf/providers/file"
	koanftoml "github.com/knadh/koanf/parsers/toml"
	koanfyaml "github.com/knadh/koanf/parsers/yaml"
	gotoml "github.com/pelletier/go-toml/v2"
)

// === Koanf: YAML vs TOML parsers ===
// Swap the parser to change the config file format — everything else stays the same.

func loadYAMLConfig(path string) (*koanf.Koanf, error) {
	k := koanf.New(".")
	if err := k.Load(file.Provider(path), koanfyaml.Parser()); err != nil {
		if !os.IsNotExist(err) {
			return nil, fmt.Errorf("reading yaml config: %w", err)
		}
	}
	return k, nil
}

func loadTOMLConfig(path string) (*koanf.Koanf, error) {
	k := koanf.New(".")
	if err := k.Load(file.Provider(path), koanftoml.Parser()); err != nil {
		if !os.IsNotExist(err) {
			return nil, fmt.Errorf("reading toml config: %w", err)
		}
	}
	return k, nil
}

// === Struct tags for each format ===
//
// Use the format-specific tag on config structs.
// If a struct is used with multiple formats, you can stack tags.

type AppConfig struct {
	Port     int    `yaml:"port"     toml:"port"     koanf:"port"`
	Host     string `yaml:"host"     toml:"host"     koanf:"host"`
	LogLevel string `yaml:"log_level" toml:"log_level" koanf:"log_level"`
}

// Example config files:
//
// .myapp.yaml          .myapp.toml
// ──────────────       ──────────────
// port: 8080           port = 8080
// host: "0.0.0.0"      host = "0.0.0.0"
// log_level: "info"    log_level = "info"

// === Direct YAML (go-yaml) ===
// Use when you need YAML-specific features: anchors, multi-document streams,
// custom types, or fine-grained encoding control.

func marshalYAML(cfg AppConfig) ([]byte, error) {
	data, err := goyaml.Marshal(cfg)
	if err != nil {
		return nil, fmt.Errorf("marshaling yaml: %w", err)
	}
	return data, nil
}

func unmarshalYAML(data []byte) (AppConfig, error) {
	var cfg AppConfig
	if err := goyaml.Unmarshal(data, &cfg); err != nil {
		return AppConfig{}, fmt.Errorf("unmarshaling yaml: %w", err)
	}
	return cfg, nil
}

// Stream encoding: write YAML directly to a writer (useful for outputting
// config to stdout without an intermediate []byte allocation).
func encodeYAMLToStdout(cfg AppConfig) error {
	enc := goyaml.NewEncoder(os.Stdout)
	return enc.Encode(cfg)
}

// === Direct TOML (go-toml v2) ===
// Use when you need TOML-specific features: inline tables, multi-line strings,
// or when writing config files that humans will edit (TOML is unambiguous).

func marshalTOML(cfg AppConfig) ([]byte, error) {
	data, err := gotoml.Marshal(cfg)
	if err != nil {
		return nil, fmt.Errorf("marshaling toml: %w", err)
	}
	return data, nil
}

func unmarshalTOML(data []byte) (AppConfig, error) {
	var cfg AppConfig
	if err := gotoml.Unmarshal(data, &cfg); err != nil {
		return AppConfig{}, fmt.Errorf("unmarshaling toml: %w", err)
	}
	return cfg, nil
}

// Stream encoding: write TOML to any io.Writer.
func encodeTOMLToStdout(cfg AppConfig) error {
	enc := gotoml.NewEncoder(os.Stdout)
	return enc.Encode(cfg)
}
