//go:build linux

package socket

import (
	"errors"
	"fmt"
	"net"
	"os"
	"syscall"
)

func verifyPeerUID(conn net.Conn) error {
	uc, ok := conn.(*net.UnixConn)
	if !ok {
		return errors.New("not a unix connection")
	}
	raw, err := uc.SyscallConn()
	if err != nil {
		return err
	}
	var credErr error
	var uid uint32
	if err := raw.Control(func(fd uintptr) {
		ucred, gerr := syscall.GetsockoptUcred(int(fd), syscall.SOL_SOCKET, syscall.SO_PEERCRED)
		if gerr != nil {
			credErr = gerr
			return
		}
		uid = ucred.Uid
	}); err != nil {
		return err
	}
	if credErr != nil {
		return credErr
	}
	if int(uid) != os.Getuid() {
		return fmt.Errorf("unauthorized peer uid %d", uid)
	}
	return nil
}
