//go:build !linux

package socket

import (
	"errors"
	"net"
)

func verifyPeerUID(conn net.Conn) error {
	if _, ok := conn.(*net.UnixConn); !ok {
		return errors.New("not a unix connection")
	}
	return nil
}
