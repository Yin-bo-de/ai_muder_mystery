#!/bin/bash
# .claude/hooks/agent-log-failure.sh

INPUT=$(cat)

TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name')
TOOL_INPUT=$(echo "$INPUT" | jq -c '.tool_input')
ERROR_MSG=$(echo "$INPUT" | jq -r '.error // "unknown error"')
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // "unknown"')

LOG_FILE="$CLAUDE_PROJECT_DIR/.claude/context/operations.jsonl"

mkdir -p "$(dirname "$LOG_FILE")"

echo "{\"timestamp\":\"$TIMESTAMP\",\"session_id\":\"$SESSION_ID\",\"tool\":\"$TOOL_NAME\",\"input\":$TOOL_INPUT,\"status\":\"failure\",\"error\":\"$ERROR_MSG\"}" >> "$LOG_FILE"

exit 0
