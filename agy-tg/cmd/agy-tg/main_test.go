package main

import (
	"bytes"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestCLISubcommandsVersionCheckHookAndCronCreate(t *testing.T) {
	// 0. In-process unit coverage for runCLI subcommands
	var outBuf, errBuf bytes.Buffer
	if code := runCLI([]string{"version"}, &outBuf, &errBuf); code != 0 || !strings.Contains(outBuf.String(), "agy-tg "+version) {
		t.Fatalf("in-process version mismatch: code=%d out=%q", code, outBuf.String())
	}
	outBuf.Reset()
	errBuf.Reset()
	if code := runCLI([]string{"bogus-cmd"}, &outBuf, &errBuf); code != 2 || !strings.Contains(errBuf.String(), "Usage:") {
		t.Fatalf("unknown cmd mismatch: code=%d err=%q", code, errBuf.String())
	}
	outBuf.Reset()
	errBuf.Reset()
	if code := runCLI([]string{"cron", "bogus"}, &outBuf, &errBuf); code != 2 {
		t.Fatalf("cron usage mismatch: code=%d err=%q", code, errBuf.String())
	}

	tmp := t.TempDir()
	home := filepath.Join(tmp, "home")
	hermesDir := filepath.Join(home, ".hermes")
	_ = os.MkdirAll(filepath.Join(hermesDir, "memories"), 0o700)
	_ = os.MkdirAll(filepath.Join(hermesDir, "cron"), 0o700)
	_ = os.WriteFile(filepath.Join(hermesDir, "SOUL.md"), []byte("SOUL_CLI"), 0o600)
	_ = os.WriteFile(filepath.Join(hermesDir, "cron", "jobs.json"), []byte(`{"jobs":[]}`), 0o600)
	fakeAgy := filepath.Join(tmp, "fake-agy")
	_ = os.WriteFile(fakeAgy, []byte("#!/bin/sh\nexit 0\n"), 0o755)

	t.Setenv("HOME", home)
	t.Setenv("HERMES_HOME", hermesDir)
	t.Setenv("AGY_ROUTER_BINARY", fakeAgy)
	t.Setenv("AGY_TG_CRON_JOBS_PATH", filepath.Join(hermesDir, "cron", "jobs.json"))
	outBuf.Reset()
	errBuf.Reset()
	if code := runCLI([]string{"check"}, &outBuf, &errBuf); code != 0 || !strings.Contains(outBuf.String(), "OK") {
		t.Fatalf("in-process check mismatch: code=%d out=%q err=%q", code, outBuf.String(), errBuf.String())
	}
	outBuf.Reset()
	errBuf.Reset()
	if code := runCLI([]string{"hook-session-start"}, &outBuf, &errBuf); code != 0 || !bytes.Contains(outBuf.Bytes(), []byte("SOUL_CLI")) {
		t.Fatalf("in-process hook mismatch: code=%d out=%q err=%q", code, outBuf.String(), errBuf.String())
	}
	sched := time.Now().Add(10 * time.Minute).Format("2006-01-02T15:04:05")
	outBuf.Reset()
	errBuf.Reset()
	if code := runCLI([]string{"cron", "create", sched, "--name", "cli-inproc", "--script", "test.sh", "--no-agent"}, &outBuf, &errBuf); code != 0 || !strings.Contains(outBuf.String(), "cli-inproc") {
		t.Fatalf("in-process cron create mismatch: code=%d out=%q err=%q", code, outBuf.String(), errBuf.String())
	}

	// 1. Compiled binary end-to-end check
	bin := filepath.Join(tmp, "agy-tg-test")
	build := exec.Command("go", "build", "-o", bin, ".")
	if out, err := build.CombinedOutput(); err != nil {
		t.Fatalf("go build failed: %v\n%s", err, string(out))
	}

	out, err := exec.Command(bin, "version").CombinedOutput()
	if err != nil || !strings.Contains(string(out), "agy-tg "+version) {
		t.Fatalf("version mismatch: err=%v out=%q", err, string(out))
	}

	env := append(os.Environ(),
		"HOME="+home,
		"HERMES_HOME="+hermesDir,
		"AGY_ROUTER_BINARY="+fakeAgy,
		"AGY_TG_CRON_JOBS_PATH="+filepath.Join(hermesDir, "cron", "jobs.json"),
	)

	chk := exec.Command(bin, "check")
	chk.Env = env
	chkOut, err := chk.CombinedOutput()
	if err != nil || !strings.Contains(string(chkOut), "OK") {
		t.Fatalf("check failed: err=%v out=%q", err, string(chkOut))
	}

	hk := exec.Command(bin, "hook-session-start")
	hk.Env = env
	hkOut, err := hk.Output()
	if err != nil || !bytes.Contains(hkOut, []byte("SOUL_CLI")) {
		t.Fatalf("hook-session-start failed: err=%v out=%q", err, string(hkOut))
	}

	cr := exec.Command(bin, "cron", "create", sched, "--name", "cli-test", "--script", "test.sh", "--no-agent", "--deliver", "local")
	cr.Env = env
	crOut, err := cr.CombinedOutput()
	if err != nil {
		t.Fatalf("cron create failed: err=%v out=%q", err, string(crOut))
	}
	var created map[string]any
	if err := json.Unmarshal(crOut, &created); err != nil || created["name"] != "cli-test" {
		t.Fatalf("unexpected cron create output: %q (%v)", string(crOut), err)
	}

	// 2. Single-instance serve.lock guard
	lockDir := filepath.Join(tmp, "lockrt")
	rel1, err := acquireServeLock(lockDir)
	if err != nil {
		t.Fatalf("first acquireServeLock failed: %v", err)
	}
	if _, err := acquireServeLock(lockDir); err == nil {
		t.Fatal("expected second concurrent acquireServeLock to fail")
	}
	rel1()
	rel2, err := acquireServeLock(lockDir)
	if err != nil {
		t.Fatalf("re-acquireServeLock after release failed: %v", err)
	}
	rel2()
}
