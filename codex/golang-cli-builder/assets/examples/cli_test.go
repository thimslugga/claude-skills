package main

import (
	"bytes"
	"testing"

	"github.com/alecthomas/kong"
	"github.com/knadh/koanf/v2"
)

// testAppContext returns an AppContext with output captured in a bytes.Buffer.
// Pass the same buffer as both stdout and stderr when you only care about
// combined output; use separate buffers to assert each stream independently.
func testAppContext(out *bytes.Buffer) *AppContext {
	return &AppContext{
		K:      koanf.New("."),
		Stdout: out,
		Stderr: out,
	}
}

// executeCommand parses args against the CLI struct and runs the matched command.
// Returns combined output and any error — mirrors how the real CLI behaves.
func executeCommand(t *testing.T, args ...string) (string, error) {
	t.Helper()
	var cli CLI
	buf := new(bytes.Buffer)
	appCtx := testAppContext(buf)

	parser, err := kong.New(&cli,
		kong.Name("myapp"),
		kong.Writers(buf, buf), // Kong's own error/usage output
		kong.Exit(func(int) {}), // prevent os.Exit in tests
	)
	if err != nil {
		t.Fatalf("kong.New: %v", err)
	}

	ctx, err := parser.Parse(args)
	if err != nil {
		return buf.String(), err
	}
	err = ctx.Run(appCtx)
	return buf.String(), err
}

func TestServeCommand(t *testing.T) {
	tests := []struct {
		name    string
		args    []string
		want    string
		wantErr bool
	}{
		{
			name: "default port",
			args: []string{"serve"},
			want: "listening on 0.0.0.0:8080\n",
		},
		{
			name: "custom port",
			args: []string{"serve", "--port", "9090"},
			want: "listening on 0.0.0.0:9090\n",
		},
		{
			name: "short flag",
			args: []string{"serve", "-p", "7777"},
			want: "listening on 0.0.0.0:7777\n",
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := executeCommand(t, tt.args...)
			if (err != nil) != tt.wantErr {
				t.Fatalf("error = %v, wantErr %v", err, tt.wantErr)
			}
			if !tt.wantErr && got != tt.want {
				t.Errorf("output = %q, want %q", got, tt.want)
			}
		})
	}
}

// TestServeCmdDirect tests the command struct in isolation — no CLI parsing needed.
// Prefer this for unit tests; use executeCommand for integration/flag-wiring tests.
func TestServeCmdDirect(t *testing.T) {
	buf := new(bytes.Buffer)
	cmd := &ServeCmd{Port: 3000, Host: "127.0.0.1"}
	if err := cmd.Run(testAppContext(buf)); err != nil {
		t.Fatal(err)
	}
	want := "listening on 127.0.0.1:3000\n"
	if got := buf.String(); got != want {
		t.Errorf("got %q, want %q", got, want)
	}
}

func TestDeployEnumValidation(t *testing.T) {
	_, err := executeCommand(t, "deploy", "production") // not in enum
	if err == nil {
		t.Fatal("expected error for invalid environment")
	}
}
