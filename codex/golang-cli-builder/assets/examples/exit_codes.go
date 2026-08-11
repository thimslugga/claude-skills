// cmd/myapp/exit_codes.go
package main

import (
	"errors"
	"fmt"
	"os"
)

// ExitError carries an explicit exit code alongside the error message.
// Use this when you need a non-1 exit code (e.g., usage errors → 2).
type ExitError struct {
	Code int
	Err  error
}

func (e *ExitError) Error() string { return e.Err.Error() }
func (e *ExitError) Unwrap() error { return e.Err }

// Execute is the entrypoint that maps errors to exit codes.
// Kong's ctx.FatalIfErrorf prints the error and exits 1; use this pattern
// when you need richer exit-code semantics.
func executeWithExitCodes() {
	var cli CLI
	// (kong.Parse omitted for brevity — see root.go)

	if err := runApp(&cli); err != nil {
		var exitErr *ExitError
		if errors.As(err, &exitErr) {
			fmt.Fprintf(os.Stderr, "error: %v\n", exitErr.Err)
			os.Exit(exitErr.Code)
		}
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
}

func runApp(cli *CLI) error {
	// Example: surface a usage error with exit code 2
	// return &ExitError{Code: 2, Err: fmt.Errorf("--host is required")}
	return nil
}
