#!/usr/bin/env bash
# Claude Code environment setup for Meta Muse Video 2 & Muse Image 2 via BeatAPI.
# 1. Create an API key at https://beatapi.io/dashboard
# 2. Source this file before launching Claude Code: source configs/claude-code.sh

export BEATAPI_API_KEY="${BEATAPI_API_KEY:-sk-your-beatapi-key}"
export BEATAPI_BASE_URL="https://api.beatapi.io"

# Optional: connect BeatAPI live docs MCP server in Claude Code
# claude mcp add --transport http beatapi-docs https://docs.beatapi.io/_mcp/server

echo "BeatAPI Muse 2 environment ready:"
echo "  Video endpoint: ${BEATAPI_BASE_URL}/v1/videos/tasks (model: muse-video-2, \$0.01/s)"
echo "  Image endpoint: ${BEATAPI_BASE_URL}/v1/images/tasks (model: muse-image-2, \$0.008/img)"
