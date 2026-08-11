// cmd/myapp/args.go
package main

import "fmt"

// Kong positional arguments use the arg:"" tag on struct fields.
// The field type drives validation: string accepts any value, enum restricts it.

// === Required Positional Argument ===

type DeployCmd struct {
	// A single required positional arg: myapp deploy prod
	Environment string `arg:"" help:"Target environment" enum:"dev,staging,prod"`
}

func (d *DeployCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "deploying to %s\n", d.Environment)
	return nil
}

// === Optional Positional Argument ===

type ListCmd struct {
	// Optional arg: myapp list          (uses default)
	// or:           myapp list staging
	Environment string `arg:"" optional:"" help:"Filter by environment" default:"all"`
}

func (l *ListCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "listing %s environments\n", l.Environment)
	return nil
}

// === Multiple Positional Arguments ===

type CopyCmd struct {
	Src string `arg:"" help:"Source path"      type:"path"`
	Dst string `arg:"" help:"Destination path" type:"path"`
}

func (c *CopyCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "copying %s → %s\n", c.Src, c.Dst)
	return nil
}

// === Variadic Positional Arguments ===

type RemoveCmd struct {
	// Accepts one or more paths: myapp remove a.txt b.txt c.txt
	Paths []string `arg:"" help:"Paths to remove" type:"path" min:"1"`
}

func (r *RemoveCmd) Run(ctx *AppContext) error {
	for _, p := range r.Paths {
		fmt.Fprintf(ctx.Stdout, "removing %s\n", p)
	}
	return nil
}

// === Custom Validation via Validate() ===
// Kong calls Validate() after parsing if the method exists.

type TagCmd struct {
	Name string `arg:"" help:"Tag name"`
}

func (t *TagCmd) Validate() error {
	if len(t.Name) > 63 {
		return fmt.Errorf("tag name must be 63 characters or fewer")
	}
	for _, c := range t.Name {
		if !isValidTagChar(c) {
			return fmt.Errorf("tag name contains invalid character %q", c)
		}
	}
	return nil
}

func (t *TagCmd) Run(ctx *AppContext) error {
	fmt.Fprintf(ctx.Stdout, "tagged: %s\n", t.Name)
	return nil
}

func isValidTagChar(c rune) bool {
	return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-'
}
