#!/usr/bin/env bash
# Create a task record from .agents/tasks/template.md.
# Usage: scripts/new-task.sh <slug> [lane] [root]
# Env:   CHANGE_TYPE=behavior|docs|config (default behavior)
#        BASE=<branch or commit> (default main)
set -euo pipefail

usage() {
  printf 'usage: new-task.sh <slug> [lane] [root]\n' >&2
  printf 'lanes: quick | standard | high-risk | unattended\n' >&2
  exit 2
}

slug=${1:-}
lane=${2:-standard}
root=${3:-$PWD}
change_type=${CHANGE_TYPE:-behavior}
base=${BASE:-main}

[ -n "$slug" ] || usage
case "$slug" in
  [!a-z0-9]*|*[!a-z0-9-]*) printf 'invalid slug: %s (use lowercase kebab-case starting with a letter or digit)\n' "$slug" >&2; exit 1 ;;
esac
case "$lane" in
  quick|standard|high-risk|unattended) ;;
  *) printf 'invalid lane: %s\n' "$lane" >&2; exit 1 ;;
esac
case "$change_type" in
  behavior|docs|config) ;;
  *) printf 'invalid CHANGE_TYPE: %s\n' "$change_type" >&2; exit 1 ;;
esac
case "$base" in
  *$'\n'*) printf 'invalid BASE: must be one line\n' >&2; exit 1 ;;
esac

task_dir="$root/.agents/tasks"
template="$task_dir/template.md"
receipt_dir="$root/.agents/receipts/$slug"
state="$task_dir/$slug.md"

if [ ! -f "$template" ]; then
  printf 'no task template: %s\n' "$template" >&2
  exit 1
fi
if [ -e "$state" ]; then
  printf 'state already exists: %s\n' "$state" >&2
  exit 1
fi

created=$(date -u +%Y-%m-%dT%H:%M:%SZ)
content=$(cat "$template")
# Unquoted replacements are literal on every Bash once patsub_replacement (Bash 5.2+,
# where & means the match) is off; quoting inside the replacement changed across versions.
shopt -u patsub_replacement 2>/dev/null || true
content=${content//'{{task}}'/$slug}
content=${content//'{{lane}}'/$lane}
content=${content//'{{change_type}}'/$change_type}
content=${content//'{{created}}'/$created}
# BASE goes last so placeholder text inside it stays literal.
content=${content//'{{base}}'/$base}

mkdir -p "$receipt_dir"
printf '%s\n' "$content" > "$state"

printf 'created %s\n' "$state"
printf 'lane=%s change_type=%s base=%s\n' "$lane" "$change_type" "$base"
printf 'next: fill Intent, Scope, and Done when, then run scripts/check-workflow.sh %s\n' "$state"
