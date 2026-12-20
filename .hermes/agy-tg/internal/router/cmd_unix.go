//go:build !windows

package router

import "os/exec"

func configureUtilCmd(_ *exec.Cmd) {}
