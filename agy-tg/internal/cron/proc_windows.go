//go:build windows

package cron

import (
	"os/exec"
	"strconv"
	"syscall"
	"time"
)

const createNoWindow = 0x08000000

func configureCronCmd(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{
		CreationFlags: syscall.CREATE_NEW_PROCESS_GROUP | createNoWindow,
	}
	cmd.Cancel = func() error {
		if cmd.Process != nil {
			tk := exec.Command("taskkill", "/T", "/F", "/PID", strconv.Itoa(cmd.Process.Pid))
			tk.SysProcAttr = &syscall.SysProcAttr{CreationFlags: createNoWindow}
			_ = tk.Run()
			return cmd.Process.Kill()
		}
		return nil
	}
	cmd.WaitDelay = 3 * time.Second
}

func cronPythonAbs() string {
	return cronPythonCmd()
}

func cronPythonCmd() string {
	for _, cand := range []string{"python3", "python"} {
		if p, err := exec.LookPath(cand); err == nil && p != "" {
			return p
		}
	}
	return "python"
}
