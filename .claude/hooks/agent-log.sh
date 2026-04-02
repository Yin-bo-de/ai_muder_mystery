#!/bin/bash
INPUT=$(cat)

TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name')
TOOL_INPUT=$(echo "$INPUT" | jq -c '.tool_input')
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // "unknown"')

LOG_FILE="$CLAUDE_PROJECT_DIR/.claude/context/operations.jsonl"

# 确保目录存在
mkdir -p "$(dirname "$LOG_FILE")"

# 追加 JSONL 格式（每行一个JSON，便于流式解析）
echo "{\"timestamp\":\"$TIMESTAMP\",\"session_id\":\"$SESSION_ID\",\"tool\":\"$TOOL_NAME\",\"input\":$TOOL_INPUT,\"status\":\"success\"}" >> "$LOG_FILE"

exit 0
