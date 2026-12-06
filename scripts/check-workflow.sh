#!/usr/bin/env bash
# Check a task record against its lane and phase gates.
# Usage: scripts/check-workflow.sh <record>
#        scripts/check-workflow.sh --all [root]
# --all checks every record in <root>/.agents/tasks except template.md.
set -uo pipefail

usage() {
  printf 'usage: check-workflow.sh <state-file>\n       check-workflow.sh --all [root]\n' >&2
  exit 2
}

failures=0
local_bad=0

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  local_bad=$((local_bad + 1))
  failures=$((failures + 1))
}

field() {
  local key=$1
  awk -v key="$key" '
    BEGIN { fm=0 }
    /^---[[:space:]]*$/ { fm++; next }
    fm==1 {
      prefix=key ":"
      if (substr($0,1,length(prefix))==prefix) {
        value=substr($0,length(prefix)+1)
        sub(/^[[:space:]]*/,"",value)
        sub(/[[:space:]]*$/,"",value)
        if (value ~ /^".*"$/ || value ~ /^\047.*\047$/) value=substr(value,2,length(value)-2)
        print value
        exit
      }
    }
  ' "$2"
}

check_one() {
  local state=$1
  local task lane phase change_type root
  local_bad=0
  task=$(field task "$state")
  lane=$(field lane "$state")
  phase=$(field phase "$state")
  change_type=$(field change_type "$state")

  # Evidence paths are relative to the repository that holds .agents/tasks/<record>.
  # A record kept anywhere else resolves them against the current directory.
  local dir
  # CDPATH is cleared so cd prints nothing and resolves only the path given.
  dir=$(CDPATH= cd -- "$(dirname -- "$state")" && pwd)
  case "$dir" in
    */.agents/tasks) root=${dir%/.agents/tasks}; root=${root:-/} ;;
    *) root=$PWD ;;
  esac

  if [ -z "$task" ]; then
    fail "$state: missing task"
  elif [ "$task" != "$(basename "$state" .md)" ]; then
    fail "$state: task '$task' does not match the file name"
  fi
  case "$lane" in quick|standard|high-risk|unattended) ;; *) fail "$state: bad lane '$lane'" ;; esac
  case "$phase" in frame|impact|build|prove|review|interrogate|done) ;; *) fail "$state: bad phase '$phase'" ;; esac
  case "$change_type" in behavior|docs|config) ;; *) fail "$state: bad change_type '$change_type'" ;; esac

  if [ "$local_bad" -gt 0 ]; then
    return
  fi

  local base_req
  if [ "$change_type" = "behavior" ]; then base_req=failing_test; else base_req=check; fi

  local need=()
  case "$phase" in
    frame) ;;
    impact) need+=("impact") ;;
    build)
      [ "$lane" = "high-risk" ] && need+=("impact")
      need+=("$base_req")
      ;;
    prove)
      [ "$lane" = "high-risk" ] && need+=("impact")
      need+=("$base_req" verification)
      ;;
    review)
      [ "$lane" = "high-risk" ] && need+=("impact")
      need+=("$base_req" verification review)
      ;;
    interrogate)
      [ "$lane" = "high-risk" ] && need+=("impact")
      need+=("$base_req" verification review interrogate)
      ;;
    done)
      need+=("$base_req" verification)
      [ "$lane" != "quick" ] && need+=("review")
      [ "$lane" = "high-risk" ] && need+=("impact" interrogate)
      [ "$lane" = "unattended" ] && need+=("trail")
      ;;
  esac

  local missing=()
  local key value path
  # The guarded expansion keeps an empty list safe under set -u on Bash before 4.4.
  for key in ${need[@]+"${need[@]}"}; do
    value=$(field "$key" "$state")
    if [ -z "$value" ]; then
      missing+=("$key (no path recorded)")
      continue
    fi
    case "$value" in
      /*) path=$value ;;
      *) path="$root/$value" ;;
    esac
    if [ -f "$path" ]; then
      continue
    elif [ -e "$path" ]; then
      missing+=("$key -> $value (not a file)")
    else
      missing+=("$key -> $value (not found)")
    fi
  done

  if [ "${#missing[@]}" -eq 0 ]; then
    printf 'PASS: %s lane=%s phase=%s change_type=%s\n' "$task" "$lane" "$phase" "$change_type"
    return
  fi

  fail "$task: phase '$phase' needs ${#missing[@]} artifact(s):"
  local item
  for item in "${missing[@]}"; do
    printf '  - %s\n' "$item" >&2
  done
}

if [ "${1:-}" = "--all" ]; then
  root=${2:-$PWD}
  dir="$root/.agents/tasks"
  if [ ! -d "$dir" ]; then
    fail "no task directory: $dir"
  else
    shopt -s nullglob
    files=()
    for f in "$dir"/*.md; do
      [ "$(basename "$f")" = template.md ] || files+=("$f")
    done
    if [ "${#files[@]}" -eq 0 ]; then
      fail "no task records in $dir"
    fi
    for f in ${files[@]+"${files[@]}"}; do
      check_one "$f"
    done
  fi
else
  [ -n "${1:-}" ] || usage
  if [ ! -f "$1" ]; then
    fail "no state file: $1"
  else
    check_one "$1"
  fi
fi

if [ "$failures" -eq 0 ]; then
  exit 0
fi
printf '%d check(s) failed.\n' "$failures" >&2
exit 1
