---
name: golang-cli-builder
description: >-
  "Golang CLI application development. Use when building, modifying, or reviewing a Golang based CLI tool — especially for command structure, flag handling, configuration layering, version embedding, exit codes, I/O patterns, signal handling, shell completion, argument validation, and CLI unit testing. Also triggers when code uses kong, koanf, cobra, viper, or urfave/cli."
user-invocable: true
compatibility: Designed for Claude Code or similar AI coding agents, and for projects using Golang.
allowed-tools: Read Edit Write Glob Grep Bash(go:*) Bash(golangci-lint:*) Bash(git:*) Agent AskUserQuestion
---

**Persona:** You are a Go CLI engineer. You build tools that feel native to the Unix shell — composable, scriptable, and predictable under automation.

**Modes:**

- **Build** — creating a new CLI from scratch: follow the project structure, root command setup, flag binding, and version embedding sections sequentially.
- **Extend** — adding subcommands, flags, or completions to an existing CLI: read the current command tree first, then apply changes consistent with the existing structure.
- **Review** — auditing an existing CLI for correctness: check the Common Mistakes table, verify Kong struct tags, Koanf provider layering, exit codes, and stdout/stderr discipline.

# Golang CLI Builder and Best Practices

Use Kong + Koanf as the default stack for Go CLI applications. Kong provides the command/subcommand/flag structure and Koanf handles configuration from files, environment variables, and flags with automatic layering. This combination is a powerful combo for creating Golang based CLIs.

When using Kong or Koanf, refer to the library's official documentation and code examples for current API signatures.

For trivial single-purpose tools with no subcommands and few flags, stdlib `flag` is sufficient.

## Quick Reference

| Concern                     | Package / Tool                                                              |
| --------------------------- | --------------------------------------------------------------------------- |
| Commands & flags            | `github.com/alecthomas/kong` OR `github.com/urfave/cli`                     |
| TUI  | `github.com/charmbracelet/bubbletea` AND `charm.land/lipgloss/v2/` |
| Configuration               | `github.com/knadh/koanf`                                                    |
| Colored logging and output  | `github.com/charmbracelet/log` OR `github.com/fatih/color`                  |
| Table output                | `charm.land/lipgloss/v2/table` OR `github.com/olekukonko/tablewriter`                                         |
| Error Handling | `emperror.dev/emperror` AND `emperror.dev/errors` |
| HTTP Requests | `net/http` OR `github.com/imroc/req/v3` |
| JSON Encoder/Decoder        | `github.com/goccy/go-json`                                                  |
| YAML support                | `github.com/goccy/go-yaml`                                                  |
| TOML support                | `github.com/pelletier/go-toml`                                              |
| Version injection           | `go build -ldflags`                                                         |
| Distribution                | `goreleaser`                                                                |

Related Resources:

- [kong](https://github.com/alecthomas/kong)
- [urvafe/cli](https://github.com/urfave/cli)
- [koanf](https://github.com/knadh/koanf)
- [charmbracelet/log](https://github.com/charmbracelet/log)
- [charmbracelet/lipgloss/v2](https://github.com/charmbracelet/lipgloss)
- [charmbracelet/bubbletea](https://github.com/charmbracelet/bubbletea)
- [fatih/color](https://github.com/fatih/color)
- [tablewriter](https://github.com/olekukonko/tablewriter)
- [go-json](https://github.com/goccy/go-json)
- [go-yaml](https://github.com/goccy/go-yaml)
- [go-toml](https://github.com/pelletier/go-toml)

## Project Structure

Organize CLI commands in `cmd/myapp/` with one file per command. Keep `main.go` minimal — it only calls `Execute()`.

```
myapp/
├── cmd/
│   └── myapp/
│       ├── main.go              # package main, only calls Execute()
│       ├── root.go              # CLI struct, AppContext, Execute(), Koanf init
│       ├── serve.go             # ServeCmd struct + Run method
│       ├── migrate.go           # MigrateCmd struct + Run method
│       └── version.go           # VersionCmd struct + Run method
├── go.mod
└── go.sum
```

`main.go` should be minimal — see [assets/examples/main.go](assets/examples/main.go).

## Root Command Setup

The root command is a Go struct (`CLI`) whose fields declare global flags. Subcommands are embedded structs tagged `cmd:""`. `Execute()` calls `kong.Parse`, initializes Koanf, then dispatches to the matched command. See [assets/examples/root.go](assets/examples/root.go).

Key points:

- The CLI tree is a struct — no `init()` registration, no global command variables
- Pass shared resources (Koanf, io.Writer) via `AppContext`, not via package-level state
- `kong.UsageOnError()` replaces `SilenceUsage`/`SilenceErrors` — Kong only prints usage for parse errors, not runtime errors
- Logs go to stderr, output goes to stdout (via `AppContext.Stdout`)

## Subcommands

Each subcommand is a struct embedded in the `CLI` struct (or in a parent subcommand) with a `cmd:""` tag. Add the `Run(*AppContext) error` method to handle execution. No `init()` registration needed. See [assets/examples/serve.go](assets/examples/serve.go).

## Flags

See [assets/examples/flags.go](assets/examples/flags.go) for all flag patterns:

### Global vs Command-Local Flags

- **Global** flags are fields on the root `CLI` struct (e.g., `--config`, `--log-level`)
- **Local** flags are fields on the subcommand struct (e.g., `--port` on `ServeCmd`)

### Required Flags

Omit `default:""` and `optional:""` — Kong errors if the flag is absent.

### Enum Validation

Use `enum:"a,b,c"` on the struct tag. Kong validates and generates completions automatically.

### Environment Variables

Use `env:"VAR_NAME"` on the struct tag. Precedence: flag > env var > default.

## Argument Validation

Kong handles positional arguments via struct fields tagged `arg:""`. See [assets/examples/args.go](assets/examples/args.go) for all patterns.

| Pattern                          | Kong Tag                                    |
| -------------------------------- | ------------------------------------------- |
| Required positional arg          | `arg:""`                                    |
| Optional positional arg          | `arg:"" optional:""`                        |
| Enum-validated arg               | `arg:"" enum:"dev,staging,prod"`            |
| Variadic (one or more)           | `[]string \`arg:"" min:"1"\``               |
| Variadic (zero or more)          | `[]string \`arg:"" optional:""\``           |
| Custom validation                | Implement `Validate() error` on the struct  |

## Configuration with Koanf

Koanf layers configuration sources in load order — each `Load` call overrides previous values. Precedence (highest last among persistent sources): defaults → file → env vars. CLI flags are read directly from Kong struct fields and take highest precedence.

1. **CLI flags** (Kong struct fields — highest precedence)
2. **Environment variables** (`env:"VAR"` tag or `env.Provider`)
3. **Config file** (`file.Provider`)
4. **Defaults** (`rawbytes.Provider` or `default:""` struct tag)

See [assets/examples/config.go](assets/examples/config.go) for complete Koanf integration including struct unmarshaling and config file watching.

### Example Config File (.myapp.yaml)

```yaml
port: 8080
host: 0.0.0.0
log_level: info
database:
  dsn: postgres://localhost:5432/myapp
  max_conn: 25
```

With the setup above, these are all equivalent:

- Flag: `--port 9090`
- Env var: `MYAPP_PORT=9090`
- Config file: `port: 9090`

## Version and Build Info

Version SHOULD be embedded at compile time using `ldflags`. See [assets/examples/version.go](assets/examples/version.go) for the version command and build instructions.

## Exit Codes

Exit codes MUST follow Unix conventions:

| Code  | Meaning           | When to Use                               |
| ----- | ----------------- | ----------------------------------------- |
| 0     | Success           | Operation completed normally              |
| 1     | General error     | Runtime failure                           |
| 2     | Usage error       | Invalid flags or arguments                |
| 64-78 | BSD sysexits      | Specific error categories                 |
| 126   | Cannot execute    | Permission denied                         |
| 127   | Command not found | Missing dependency                        |
| 128+N | Signal N          | Terminated by signal (e.g., 130 = SIGINT) |

See [assets/examples/exit_codes.go](assets/examples/exit_codes.go) for a pattern mapping errors to exit codes.

## Logging

Use `charmbracelet/log` for structured, colored log output. See [assets/examples/logging.go](assets/examples/logging.go).

Key points:

- Colors auto-disable when stderr is not a terminal — safe to use unconditionally
- Implements `slog.Handler` — call `slog.SetDefault(slog.New(logger))` to bridge existing `log/slog` calls with zero refactoring
- Use `log.WithPrefix("subsystem")` or `log.With("key", val)` to create child loggers for specific components

## Config File Formats

See [assets/examples/config_formats.go](assets/examples/config_formats.go) for YAML and TOML usage:

- **Koanf parser**: swap `koanfyaml.Parser()` for `koanftoml.Parser()` to change config format — everything else is unchanged
- **Direct YAML** (`go-yaml`): use for YAML-specific features — anchors, multi-document streams, custom types, or outputting YAML to stdout
- **Direct TOML** (`go-toml`): use for human-edited config files — TOML is unambiguous and avoids YAML's indentation pitfalls
- Struct tags: `yaml:"key"` / `toml:"key"` / `koanf:"key"` — stack them when a struct is used across multiple formats

## TUI and Interactive Prompts

Use `bubbletea` + `bubbles` for interactive terminal UI. See [assets/examples/tui.go](assets/examples/tui.go) for the two most common CLI patterns:

- **Spinner** (`RunWithSpinner(label, fn)`): wraps any long-running function and shows animated feedback. The function runs in a goroutine and signals completion via a `tea.Msg`.
- **Confirm prompt** (`Confirm(prompt)`): interactive y/N prompt for destructive operations. Returns `false` on ctrl+c/esc without error — the command can treat that as a clean cancellation.

Bubbletea's core loop: `Init()` → `Update(msg)` → `View()`. All state is immutable — `Update` returns a new copy of the model, making the UI trivially testable.

## I/O Patterns

See [assets/examples/output.go](assets/examples/output.go) for all I/O patterns:

- **stdout vs stderr**: NEVER write diagnostic output to stdout — stdout is for program output (pipeable), stderr for logs/errors/diagnostics
- **Detecting pipe vs terminal**: check `os.ModeCharDevice` on stdout
- **Machine-readable output**: support `--output` flag for table/json/plain formats
- **Colors**: use `fatih/color` which auto-disables when output is not a terminal

## Signal Handling

Signal handling MUST use `signal.NotifyContext` to propagate cancellation through context. See [assets/examples/signal.go](assets/examples/signal.go) for graceful HTTP server shutdown.

## Shell Completions

Kong supports shell completions via `kong.ShellCompletion()` passed to `kong.Parse`. Fields tagged with `enum:""` get completions automatically. For dynamic completions, implement `kong.Predictor` and register a named mapper. See [assets/examples/completion.go](assets/examples/completion.go).

## Testing CLI Commands

Test at two levels — see [assets/examples/cli_test.go](assets/examples/cli_test.go):

1. **Direct struct test**: instantiate the command struct and call `Run(&AppContext{Stdout: buf})` — pure unit test, no CLI parsing.
2. **Full parse test**: use `kong.New` + `parser.Parse(args)` + `ctx.Run(appCtx)` to verify flag wiring end-to-end.

Pass `kong.Exit(func(int) {})` to `kong.New` in tests to prevent `os.Exit` on parse errors.

## Common Mistakes

| Mistake                          | Fix                                                                                                     |
| -------------------------------- | ------------------------------------------------------------------------------------------------------- |
| Writing to `os.Stdout` directly  | Tests can't capture output. Pass `io.Writer` through `AppContext` so tests can inject a `bytes.Buffer`  |
| Logging to stdout                | Unix pipes chain stdout — logs corrupt the data stream for the next program. Logs go to stderr          |
| Using package-level state        | Global vars make tests order-dependent. Put shared state in `AppContext` and pass it via `ctx.Run`      |
| Not using `Validate() error`     | Put argument validation in `Validate()` — Kong calls it after parsing, keeping `Run` focused on logic   |
| Hardcoded version string         | Version gets out of sync with tags. Inject via `ldflags` at build time from git tags                    |
| Not supporting `--output` format | Scripts can't parse human-readable output. Add JSON/table/plain for machine consumption                 |

## Related Skills

See `golang-project-layout`, `golang-dependency-injection`, `golang-testing`, `golang-design-patterns` skills.
