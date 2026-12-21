#!/usr/bin/env bash
set -euo pipefail

# Local developer environment bootstrap & read-only audit script.
# Usage:
#   bash scripts/bootstrap-env.sh [--check-only] [--strict]

CHECK_ONLY=0
STRICT=0

for arg in "$@"; do
    case "$arg" in
        --check-only)
            CHECK_ONLY=1
            ;;
        --strict)
            STRICT=1
            ;;
        -h|--help)
            cat <<'EOF'
Usage: bash scripts/bootstrap-env.sh [--check-only] [--strict]

Options:
  --check-only   Read-only audit; do not modify git config or install hooks.
  --strict       Exit non-zero if any warnings or version mismatches are found.
  -h, --help     Show this help text.
EOF
            exit 0
            ;;
        *)
            echo "[error] Unknown argument: $arg" >&2
            exit 2
            ;;
    esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if git -C "$SCRIPT_DIR" rev-parse --show-toplevel >/dev/null 2>&1; then
    REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
    IN_GIT_REPO=1
else
    REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
    IN_GIT_REPO=0
fi

WARNINGS=0
DRIFT=0

ok() {
    printf '[ok]    %s\n' "$1"
}

warn() {
    printf '[warn]  %s\n' "$1"
    WARNINGS=$((WARNINGS + 1))
}

drift() {
    printf '[drift] %s\n' "$1"
    DRIFT=$((DRIFT + 1))
}

check_or_set_git_config() {
    local key="$1"
    local expected="$2"
    local current=""
    current="$(git -C "$REPO_ROOT" config --local --get "$key" 2>/dev/null || true)"

    if [[ "$current" == "$expected" ]]; then
        ok "git config $key = $expected"
        return 0
    fi

    if [[ "$CHECK_ONLY" -eq 1 ]]; then
        if [[ -z "$current" ]]; then
            drift "git config $key is unset (expected: $expected)"
        else
            drift "git config $key = $current (expected: $expected)"
        fi
    else
        git -C "$REPO_ROOT" config --local "$key" "$expected"
        ok "set git config $key = $expected"
    fi
}

echo "==> bootstrap-env ($( [[ "$CHECK_ONLY" -eq 1 ]] && echo "check-only" || echo "apply" )) at $REPO_ROOT"

# 1. Repo-local git config
if [[ "$IN_GIT_REPO" -eq 1 ]]; then
    TEMPLATE_PATH=""
    if [[ -f "$REPO_ROOT/dotfiles/tools/git/.stCommitMsg" ]]; then
        TEMPLATE_PATH="dotfiles/tools/git/.stCommitMsg"
    elif [[ -f "$REPO_ROOT/../config/dotfiles/tools/git/.stCommitMsg" ]]; then
        TEMPLATE_PATH="../config/dotfiles/tools/git/.stCommitMsg"
    fi

    if [[ -n "$TEMPLATE_PATH" ]]; then
        check_or_set_git_config "commit.template" "$TEMPLATE_PATH"
    else
        warn "commit template not found at ./dotfiles/tools/git/.stCommitMsg or ../config/dotfiles/tools/git/.stCommitMsg"
    fi

    check_or_set_git_config "push.autoSetupRemote" "true"
    check_or_set_git_config "pull.ff" "only"
else
    warn "not inside a git repository; skipping git config checks"
fi

# 2. pre-commit hooks
if [[ -f "$REPO_ROOT/.pre-commit-config.yaml" ]]; then
    if command -v pre-commit >/dev/null 2>&1; then
        if [[ "$CHECK_ONLY" -eq 1 ]]; then
            if [[ "$IN_GIT_REPO" -eq 1 ]]; then
                GIT_DIR="$(git -C "$REPO_ROOT" rev-parse --git-dir)"
                if [[ "$GIT_DIR" != /* ]]; then
                    GIT_DIR="$REPO_ROOT/$GIT_DIR"
                fi
                MISSING_HOOKS=""
                for hook in pre-commit commit-msg pre-push; do
                    hook_file="$GIT_DIR/hooks/$hook"
                    if [[ ! -f "$hook_file" ]] || ! grep -q "pre-commit" "$hook_file" 2>/dev/null; then
                        MISSING_HOOKS="${MISSING_HOOKS:+$MISSING_HOOKS, }$hook"
                    fi
                done
                if [[ -z "$MISSING_HOOKS" ]]; then
                    ok "pre-commit hooks installed (pre-commit, commit-msg, pre-push)"
                else
                    drift "pre-commit hooks missing or outdated: $MISSING_HOOKS"
                fi
            else
                warn "cannot verify git hooks outside a git repository"
            fi
        else
            (cd "$REPO_ROOT" && pre-commit install --install-hooks)
            ok "installed pre-commit hooks for configured hook types"
        fi
    else
        warn "pre-commit is not installed; skipping hook setup (install with: brew install pre-commit / pipx install pre-commit)"
    fi
else
    ok "no .pre-commit-config.yaml found; skipping pre-commit hook check"
fi

# 3. .env.example presence check (NEVER read or print any .env* file contents)
if [[ -f "$REPO_ROOT/.env.example" ]]; then
    ok ".env.example is present"
else
    warn ".env.example not found at repo root"
fi

# 4. Runtime version checks against .nvmrc and .python-version
if [[ -f "$REPO_ROOT/.nvmrc" ]]; then
    EXPECTED_NODE="$(tr -d '[:space:]' < "$REPO_ROOT/.nvmrc")"
    EXPECTED_NODE="${EXPECTED_NODE#v}"
    EXPECTED_NODE_MAJOR="${EXPECTED_NODE%%.*}"
    if command -v node >/dev/null 2>&1; then
        ACTUAL_NODE="$(node -v | tr -d '[:space:]')"
        ACTUAL_NODE_CLEAN="${ACTUAL_NODE#v}"
        ACTUAL_NODE_MAJOR="${ACTUAL_NODE_CLEAN%%.*}"
        if [[ "$ACTUAL_NODE_MAJOR" == "$EXPECTED_NODE_MAJOR" ]]; then
            ok "node version $ACTUAL_NODE matches .nvmrc ($EXPECTED_NODE)"
        else
            warn "node version $ACTUAL_NODE does not match .nvmrc ($EXPECTED_NODE)"
        fi
    else
        warn "node not installed (.nvmrc expects $EXPECTED_NODE)"
    fi
fi

if [[ -f "$REPO_ROOT/.python-version" ]]; then
    EXPECTED_PY="$(tr -d '[:space:]' < "$REPO_ROOT/.python-version")"
    EXPECTED_PY_MM="$(printf '%s' "$EXPECTED_PY" | cut -d. -f1-2)"
    if command -v python3 >/dev/null 2>&1; then
        ACTUAL_PY="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
        ACTUAL_PY_MM="$(printf '%s' "$ACTUAL_PY" | cut -d. -f1-2)"
        if [[ "$ACTUAL_PY_MM" == "$EXPECTED_PY_MM" ]]; then
            ok "python3 version $ACTUAL_PY matches .python-version ($EXPECTED_PY)"
        else
            warn "python3 version $ACTUAL_PY does not match .python-version ($EXPECTED_PY)"
        fi
    else
        warn "python3 not installed (.python-version expects $EXPECTED_PY)"
    fi
fi

echo "==> summary: drift=$DRIFT warnings=$WARNINGS"

if [[ "$STRICT" -eq 1 && ( "$DRIFT" -gt 0 || "$WARNINGS" -gt 0 ) ]]; then
    echo "[error] bootstrap-env failed under --strict mode." >&2
    exit 1
fi
