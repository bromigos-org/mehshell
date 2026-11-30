package main

import (
	"bytes"
	"context"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// ── CLI dispatch ──────────────────────────────────────────────

// buildCLI compiles the package into a temporary binary so the tests can
// observe real exit codes and the split between stdout and stderr.
func buildCLI(t *testing.T) string {
	t.Helper()
	bin := filepath.Join(t.TempDir(), "mehshell")
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	out, err := exec.CommandContext(ctx, "go", "build", "-o", bin, ".").CombinedOutput()
	if err != nil {
		t.Fatalf("go build: %v\n%s", err, out)
	}
	return bin
}

func runCLI(t *testing.T, bin string, args ...string) (string, string, int) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, bin, args...)
	home := t.TempDir()
	cmd.Dir = home
	cmd.Env = append(os.Environ(), "HOME="+home, "XDG_CONFIG_HOME="+filepath.Join(home, ".config"))
	var stdout, stderr bytes.Buffer
	cmd.Stdout, cmd.Stderr = &stdout, &stderr
	err := cmd.Run()
	code := 0
	if err != nil {
		var exitErr *exec.ExitError
		if !errors.As(err, &exitErr) {
			t.Fatalf("run %v: %v", args, err)
		}
		code = exitErr.ExitCode()
	}
	return stdout.String(), stderr.String(), code
}

func TestCLIUnknownCommand(t *testing.T) {
	bin := buildCLI(t)
	for _, arg := range []string{"foo", "--halp", "1x", ""} {
		stdout, stderr, code := runCLI(t, bin, arg)
		if code != 2 {
			t.Errorf("mehshell %q: exit %d, want 2", arg, code)
		}
		if stdout != "" {
			t.Errorf("mehshell %q: stdout = %q, want empty", arg, stdout)
		}
		if want := `mehshell: unknown command "` + arg + `"`; !strings.Contains(stderr, want) {
			t.Errorf("mehshell %q: stderr %q lacks %q", arg, stderr, want)
		}
		if !strings.Contains(stderr, usageLine) {
			t.Errorf("mehshell %q: stderr %q lacks the usage line", arg, stderr)
		}
	}
}

func TestCLIHelp(t *testing.T) {
	bin := buildCLI(t)
	for _, arg := range []string{"help", "--help", "-h"} {
		stdout, stderr, code := runCLI(t, bin, arg)
		if code != 0 {
			t.Errorf("mehshell %s: exit %d, want 0 (stderr %q)", arg, code, stderr)
		}
		if strings.TrimSpace(stdout) != usageLine {
			t.Errorf("mehshell %s: stdout = %q, want the usage line", arg, stdout)
		}
	}
}

func TestCLIPromptArguments(t *testing.T) {
	bin := buildCLI(t)
	for _, args := range [][]string{{"1", "5", "80"}, {"0", "0"}, {"-1", "0", "80"}, {"130"}} {
		stdout, stderr, code := runCLI(t, bin, args...)
		if code != 0 {
			t.Errorf("mehshell %v: exit %d, want 0 (stderr %q)", args, code, stderr)
		}
		if stderr != "" {
			t.Errorf("mehshell %v: stderr = %q, want empty", args, stderr)
		}
		lines := strings.Split(strings.TrimSuffix(stdout, "\n"), "\n")
		if len(lines) != 3 {
			t.Fatalf("mehshell %v: %d stdout lines, want 3:\n%s", args, len(lines), stdout)
		}
		for i, prefix := range []string{"_mehshell_transient=", "_mehshell_display=", "if [[ -o promptsubst ]]"} {
			if !strings.HasPrefix(lines[i], prefix) {
				t.Errorf("mehshell %v: line %d = %q, want prefix %q", args, i+1, lines[i], prefix)
			}
		}
	}
}
