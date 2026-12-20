//go:build windows

package router

import (
	"os/exec"
	"syscall"
)

const createNoWindow = 0x08000000

func configureUtilCmd(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{CreationFlags: createNoWindow}
}
