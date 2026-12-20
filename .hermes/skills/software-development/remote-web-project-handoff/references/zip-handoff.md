# Clean ZIP Handoff

Archive the project directory itself, but exclude generated and secret paths:

```bash
zip -qr project.zip . \
  -x 'node_modules/*' '.next/*' 'out/*' 'dist/*' \
     '.env' '.env.*' '**/.env' '**/.env.*' '*.zip'
```

Verify size, entry count, and absence of sensitive/generated filenames:

```bash
stat -c '%s bytes' project.zip
unzip -Z1 project.zip | wc -l
unzip -Z1 project.zip | grep -E '(^|/)(node_modules|\.next|out|dist|\.env)' || true
```

Prefer one project archive. Split only after the single attachment is actually
rejected by the messaging platform.