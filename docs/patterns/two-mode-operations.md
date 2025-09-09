# Two-Mode Operations Pattern

*Scope: Universal | Created: 2025-08-14*

## Overview
Separate safe operations from emergency operations with clear, predictable modes.

## Pattern Description
**Core Pattern**: Graceful mode (preserves data) + Nuclear mode (emergency reset)

**When to Use**: Any system requiring both maintenance and emergency operations

## Example Implementation
```bash
./docker-util.sh graceful   # Normal shutdown, preserves ALL data
./docker-util.sh nuclear    # Emergency reset, destroys containers
```

## Applications
- Database management (graceful backup vs emergency recovery)
- Service deployments (rolling update vs blue-green vs emergency rollback)  
- Backup systems (incremental vs full system restore)
- Container orchestration (planned maintenance vs emergency cleanup)
- Process management (SIGTERM graceful vs SIGKILL force)

## Benefits
- **User Clarity**: No ambiguity about what each mode does
- **Predictable Outcomes**: Each mode has ONE defined result
- **Operational Safety**: Safe mode prevents accidental data loss
- **Emergency Capability**: Nuclear mode handles stuck/corrupted states

## Implementation Guidelines
1. **Name modes clearly**: Use descriptive terms that indicate impact
2. **Document outcomes**: Specify exactly what each mode preserves/destroys
3. **Confirm destructive actions**: Require explicit confirmation for nuclear mode
4. **Provide guidance**: Help users choose the right mode for their situation

## Real-World Example
**Before**: ULog Parser WebApp had confusing "reset" mode with unclear data preservation
**After**: Clear "graceful" vs "nuclear" modes with documented outcomes
**Impact**: User feedback changed from "I don't understand" to "simple, clean, deterministic"

## Related Patterns
- Clear Terminology Pattern
- Deterministic Behavior Pattern
- Fail-Safe Design

---
*This pattern was extracted from: ULog Parser WebApp Docker Management Implementation*