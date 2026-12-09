package main

import (
	"strings"
	"testing"
)

// TestCLIHelpListsEveryOption checks that the help names the options the
// program accepts but the usage line used to leave out.
func TestCLIHelpListsEveryOption(t *testing.T) {
	bin := buildCLI(t)
	stdout, stderr, code := runCLI(t, bin, "--help")
	if code != 0 {
		t.Fatalf("mehshell --help: exit %d, want 0 (stderr %q)", code, stderr)
	}
	for _, opt := range []string{"--plain", "--exit-code", "-v"} {
		found := false
		for _, field := range strings.FieldsFunc(stdout, func(r rune) bool {
			return strings.ContainsRune(" \n|[],", r)
		}) {
			if field == opt {
				found = true
			}
		}
		if !found {
			t.Errorf("mehshell --help: %q does not list %s", stdout, opt)
		}
	}
}
