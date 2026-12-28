//go:build !windows

package cron

import (
	"os/exec"
	"syscall"
	"time"
)

func configureCronCmd(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error {
		if cmd.Process != nil {
			return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL)
		}
		return nil
	}
	cmd.WaitDelay = 3 * time.Second
}

func cronPythonAbs() string {
	return "/usr/bin/python3"
}

func cronPythonCmd() string {
	return "python3"
}
