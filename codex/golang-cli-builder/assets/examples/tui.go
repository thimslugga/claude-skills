// cmd/myapp/tui.go
package main

// Bubbletea uses The Elm Architecture: every state change flows through
//   Update(msg tea.Msg) (tea.Model, tea.Cmd)
// and the current state is rendered by
//   View() string
//
// This file shows two patterns most useful in CLI tools:
//   1. Spinner — feedback during a long-running operation
//   2. Confirm prompt — "are you sure?" before destructive actions

import (
	"fmt"
	"os"

	"github.com/charmbracelet/bubbles/spinner"
	"github.com/charmbracelet/bubbles/textinput"
	tea "github.com/charmbracelet/bubbletea"
)

// ──────────────────────────────────────────────
// Pattern 1: Spinner for long-running operations
// ──────────────────────────────────────────────

// doneMsg is sent by the background goroutine when work completes.
type doneMsg struct{ err error }

// spinnerModel holds all UI state. Fields are value types — no pointers,
// no shared mutable state. Update() returns a new copy of the model.
type spinnerModel struct {
	spinner  spinner.Model
	label    string
	quitting bool
	err      error
}

func newSpinnerModel(label string) spinnerModel {
	s := spinner.New()
	s.Spinner = spinner.Dot
	return spinnerModel{spinner: s, label: label}
}

func (m spinnerModel) Init() tea.Cmd {
	return m.spinner.Tick // start the spinner animation
}

func (m spinnerModel) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyMsg:
		if msg.String() == "ctrl+c" {
			m.quitting = true
			return m, tea.Quit
		}
	case doneMsg:
		m.err = msg.err
		m.quitting = true
		return m, tea.Quit
	case spinner.TickMsg:
		var cmd tea.Cmd
		m.spinner, cmd = m.spinner.Update(msg)
		return m, cmd
	}
	return m, nil
}

func (m spinnerModel) View() string {
	if m.quitting {
		if m.err != nil {
			return fmt.Sprintf("✗ %s\n", m.err)
		}
		return fmt.Sprintf("✓ %s\n", m.label)
	}
	return fmt.Sprintf("%s %s\n", m.spinner.View(), m.label)
}

// RunWithSpinner runs fn in the background and shows a spinner until it finishes.
// This is the main integration point — commands call this instead of running
// long work directly, which keeps the terminal responsive during the operation.
func RunWithSpinner(label string, fn func() error) error {
	m := newSpinnerModel(label)
	p := tea.NewProgram(m)

	// Run fn in a goroutine; send the result back as a tea.Msg.
	go func() {
		err := fn()
		p.Send(doneMsg{err: err})
	}()

	result, err := p.Run()
	if err != nil {
		return fmt.Errorf("spinner: %w", err)
	}
	if final, ok := result.(spinnerModel); ok && final.err != nil {
		return final.err
	}
	return nil
}

// Usage in a command:
//
//   func (d *DeployCmd) Run(ctx *AppContext) error {
//       return RunWithSpinner("deploying to "+d.Environment, func() error {
//           return deploy(d.Environment)
//       })
//   }

// ──────────────────────────────────────────────
// Pattern 2: Confirm prompt for destructive actions
// ──────────────────────────────────────────────

type confirmModel struct {
	input    textinput.Model
	prompt   string
	confirmed bool
	done     bool
}

func newConfirmModel(prompt string) confirmModel {
	ti := textinput.New()
	ti.Placeholder = "y/N"
	ti.CharLimit = 1
	ti.Focus()
	return confirmModel{input: ti, prompt: prompt}
}

func (m confirmModel) Init() tea.Cmd {
	return textinput.Blink
}

func (m confirmModel) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.KeyMsg:
		switch msg.String() {
		case "enter":
			v := m.input.Value()
			m.confirmed = v == "y" || v == "Y"
			m.done = true
			return m, tea.Quit
		case "ctrl+c", "esc":
			m.done = true
			return m, tea.Quit
		}
	}
	var cmd tea.Cmd
	m.input, cmd = m.input.Update(msg)
	return m, cmd
}

func (m confirmModel) View() string {
	if m.done {
		if m.confirmed {
			return fmt.Sprintf("%s [y/N] y\n", m.prompt)
		}
		return fmt.Sprintf("%s [y/N] N\n", m.prompt)
	}
	return fmt.Sprintf("%s [y/N] %s\n", m.prompt, m.input.View())
}

// Confirm shows an interactive y/N prompt. Returns true only if the user types "y".
// Returns false on ctrl+c, esc, or any non-"y" input.
func Confirm(prompt string) (bool, error) {
	m := newConfirmModel(prompt)
	p := tea.NewProgram(m, tea.WithOutput(os.Stderr))
	result, err := p.Run()
	if err != nil {
		return false, fmt.Errorf("confirm: %w", err)
	}
	final, ok := result.(confirmModel)
	return ok && final.confirmed, nil
}

// Usage in a destructive command:
//
//   func (d *DeleteCmd) Run(ctx *AppContext) error {
//       if !d.Force {
//           ok, err := Confirm(fmt.Sprintf("Delete %q?", d.Name))
//           if err != nil || !ok {
//               return err  // nil err + !ok = user declined
//           }
//       }
//       return deleteResource(d.Name)
//   }
