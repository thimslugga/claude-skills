// cmd/myapp/flags.go
package main

// Kong flags are struct fields with struct tags. No method calls, no init().
// This file shows the full range of flag patterns.

// === Global vs Command-Local Flags ===

// Fields on CLI (root struct) are global — inherited by all subcommands.
// Fields on a subcommand struct are local — only available for that command.

// type CLI struct {
//     Config string `help:"Config file path" short:"c" optional:""`  // global
//     Serve  ServeCmd `cmd:""`
// }
//
// type ServeCmd struct {
//     Port int `help:"Port to listen on" default:"8080"`  // local to serve
// }

// === Required Flags ===

type ExampleRequiredFlags struct {
	// Required: no default and not optional — Kong errors if omitted
	Host string `help:"Hostname to bind to" required:""`

	// Optional with a default
	Port int `help:"Port to listen on" default:"8080"`
}

// === Enum Validation ===

type ExampleEnumFlag struct {
	// Kong validates the value is one of the listed choices
	Env string `help:"Target environment" enum:"dev,staging,prod" default:"dev"`
}

// === Mutually Exclusive Flags via XOR group ===

type ExampleXORFlags struct {
	// Only one of JSON or YAML may be set (xor group name matches across fields)
	JSON bool `help:"Output as JSON" xor:"format"`
	YAML bool `help:"Output as YAML" xor:"format"`
}

// === At-Least-One-Required (OR group) ===

type ExampleORFlags struct {
	// At least one of these must be set
	OutputFile string `help:"Write to file"    or:"output"`
	Stdout     bool   `help:"Write to stdout"  or:"output"`
}

// === Short Flags ===

type ExampleShortFlags struct {
	Verbose bool   `help:"Enable verbose output" short:"v"`
	Output  string `help:"Output format"         short:"o" default:"table"`
}

// === Environment Variable Binding ===

// env:"VAR" makes Kong read the env var as a fallback when the flag is absent.
// Precedence: flag > env var > default.
type ExampleEnvFlags struct {
	Token string `help:"API token"   env:"MYAPP_TOKEN"    required:""`
	Port  int    `help:"Listen port" env:"MYAPP_PORT"      default:"8080"`
}

// === File and Path Types ===

type ExamplePathFlags struct {
	// type:"path" expands ~, resolves symlinks, and adds path completion
	ConfigFile string `help:"Config file" type:"path" optional:""`
}

// === Slice Flags (repeatable) ===

type ExampleSliceFlags struct {
	// --tag foo --tag bar accumulates into a slice
	Tags []string `help:"Tags to apply (repeatable)"`
}

// === Map Flags ===

type ExampleMapFlags struct {
	// --label key=value --label key2=value2
	Labels map[string]string `help:"Labels (key=value pairs, repeatable)"`
}
