// cmd/myapp/signal.go
package main

import (
	"context"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

// ServeWithSignalCmd shows graceful shutdown using signal.NotifyContext.
// signal.NotifyContext cancels the context on SIGINT/SIGTERM — the server
// goroutine sees ctx.Done() and shuts down cleanly.
type ServeWithSignalCmd struct {
	Port int `help:"Port to listen on" default:"8080" short:"p" env:"MYAPP_PORT"`
}

func (s *ServeWithSignalCmd) Run(ctx *AppContext) error {
	sigCtx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	srv := &http.Server{Addr: fmt.Sprintf(":%d", s.Port)}

	go func() {
		<-sigCtx.Done()
		shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		if err := srv.Shutdown(shutdownCtx); err != nil {
			slog.Error("shutdown error", "error", err)
		}
	}()

	slog.Info("server starting", "addr", srv.Addr)
	if err := srv.ListenAndServe(); err != http.ErrServerClosed {
		return fmt.Errorf("server failed: %w", err)
	}
	return nil
}
