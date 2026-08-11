// cmd/myapp/completion.go
package main

// Kong has built-in shell completion support.
//
// === Enabling Completions ===
// Pass kong.ShellCompletion() (or the equivalent option) to kong.Parse.
// Kong then handles --completion-bash, --completion-zsh, --completion-fish
// flags automatically when the option is enabled.
//
// Example (in root.go Execute()):
//
//   ctx := kong.Parse(&cli,
//       kong.Name("myapp"),
//       kong.UsageOnError(),
//       kong.ShellCompletion(),  // enables --completion-* flags
//   )
//
// Install completions for the user:
//
//   # bash
//   myapp --completion-bash > /etc/bash_completion.d/myapp
//
//   # zsh
//   myapp --completion-zsh > "${fpath[1]}/_myapp"
//
//   # fish
//   myapp --completion-fish > ~/.config/fish/completions/myapp.fish

// === Enum Completions (automatic) ===
// Fields tagged with enum:"..." get automatic completions at no extra cost.
// The shell will only suggest the listed values.
//
//   type DeployCmd struct {
//       Env string `arg:"" enum:"dev,staging,prod" help:"Target environment"`
//   }

// === Predictor-Based Completions ===
// For dynamic completions (e.g., list active services from an API),
// implement kong.Predictor and register it as a named type.
//
//   type ServicePredictor struct{}
//
//   func (p *ServicePredictor) Predict(prefix string) []string {
//       services, _ := fetchServices()  // call your API
//       var matches []string
//       for _, s := range services {
//           if strings.HasPrefix(s, prefix) {
//               matches = append(matches, s)
//           }
//       }
//       return matches
//   }
//
//   // Register in kong.Parse:
//   ctx := kong.Parse(&cli,
//       kong.NamedMapper("service", kong.MapperFunc(...)),
//   )
//
//   // Use on the struct field:
//   type DeployCmd struct {
//       Service string `arg:"" type:"service" help:"Service to deploy"`
//   }
