#!/bin/sh
# Offline smoke test. Run with sh scripts/test-dev-setup.sh.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'cd "$root" && rm -rf "$tmp"' EXIT
mkdir -p "$tmp/test project/scripts" "$tmp/test project/backend" "$tmp/bin"
cd "$tmp/test project"
cp "$root/scripts/dev-setup.sh" "$root/scripts/start-backend.sh" scripts/
: > backend/requirements.txt
export PATH="$tmp/bin:$PATH"
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1

# Avoid network access and prevent setup from starting a local database.
for cmd in npm docker supabase; do
  cat > "$tmp/bin/$cmd" <<'EOF'
#!/bin/sh
[ "$1" = install ]
EOF
  chmod +x "$tmp/bin/$cmd"
done

sh scripts/dev-setup.sh
test -f .env.local
test -f backend/.env
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*|Windows_NT) test -x .venv/Scripts/python.exe ;;
  *) test -x .venv/bin/python3 ;;
esac

# Check both layouts with only the exact interpreter name present.
mv .venv native-venv
mkdir -p .venv/Scripts
cat > .venv/Scripts/python.exe <<'EOF'
#!/bin/sh
echo "$*" >> "$LOG"
EOF
chmod +x .venv/Scripts/python.exe
export LOG="$tmp/calls"
sh scripts/dev-setup.sh
sh scripts/start-backend.sh
cat > "$tmp/expected" <<'EOF'
-m pip install --quiet --upgrade pip
-m pip install --quiet -r backend/requirements.txt
-m uvicorn main:app --reload --port 8000
EOF
diff "$tmp/expected" "$LOG"
mkdir .venv/bin
mv .venv/Scripts/python.exe .venv/bin/python3
: > "$LOG"
sh scripts/dev-setup.sh
sh scripts/start-backend.sh
diff "$tmp/expected" "$LOG"
echo "Setup checks passed"
