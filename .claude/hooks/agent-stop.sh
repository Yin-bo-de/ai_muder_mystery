#!/bin/bash
# .claude/hooks/agent-stop.sh

TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
SESSION_ID=$(cat | jq -r '.session_id // "unknown"')

LOG_FILE="$CLAUDE_PROJECT_DIR/.claude/context/operations.jsonl"

# 标记会话结束
echo "{\"timestamp\":\"$TIMESTAMP\",\"session_id\":\"$SESSION_ID\",\"event\":\"session_end\",\"status\":\"completed\"}" >> "$LOG_FILE"

# 可选：记录会话中用了多少工具调用
TOOL_COUNT=$(grep -c "\"session_id\":\"$SESSION_ID\"" "$LOG_FILE")
echo "{\"timestamp\":\"$TIMESTAMP\",\"session_id\":\"$SESSION_ID\",\"event\":\"session_summary\",\"tool_calls\":$TOOL_COUNT}" >> "$LOG_FILE"

exit 0
