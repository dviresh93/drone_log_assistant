# Expert System Testing Strategy

## What We Removed and Why

Removed 6 test files (1,469 lines) and all mock expert classes because they:
- Hid real integration failures (Ollama, MCP, config issues)
- Created false confidence in system stability  
- Masked architectural problems (tight coupling)
- Required constant maintenance to match reality

## Better Testing Approach

1. **Integration testing** with real Ollama/MCP servers
2. **Contract testing** for interface compliance
3. **End-to-end testing** with real flight data
4. **Performance testing** for response times
5. **Error handling** for real failure scenarios

Use frameworks like DeepEval for semantic answer quality testing.

No more mock classes. Test the real system with real dependencies.
