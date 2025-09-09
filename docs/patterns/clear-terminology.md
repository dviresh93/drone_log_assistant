# Clear Terminology Pattern

*Scope: Universal | Created: 2025-08-14*

## Overview
Use descriptive names that make system behavior obvious and eliminate user confusion.

## Pattern Description
**Core Pattern**: Replace clever/ambiguous terms with clear, descriptive alternatives

**When to Use**: When users express confusion about what operations will do

## Example Implementation
```bash
# ❌ Confusing - users can't predict behavior
./script.sh reset    # Does this preserve data? Which data?
./script.sh clean    # How clean? What gets removed?

# ✅ Clear - intent is obvious
./script.sh graceful # Clearly preserves data, gentle approach
./script.sh nuclear  # Obviously destructive, emergency only
```

## Applications
- API endpoints (`/users/deactivate` vs `/users/delete`)
- Configuration options (`enable_strict_mode` vs `advanced_flag`)
- User interface buttons ("Save Draft" vs "Publish")
- Database operations (`soft_delete` vs `hard_delete`)
- Error messages (specific problem + solution vs generic "error occurred")

## Benefits
- **Eliminates Guesswork**: Users know what will happen before acting
- **Reduces Support**: Fewer "what does this do?" questions
- **Improves Confidence**: Users trust system when behavior is predictable
- **Faster Adoption**: No learning curve for obvious terminology

## Implementation Guidelines
1. **Test with fresh eyes**: Ask someone unfamiliar what they think terms mean
2. **Be specific**: "Archive" is clearer than "Remove"
3. **Indicate impact**: "Destructive Reset" vs "Safe Restart"
4. **Use familiar conventions**: Follow industry standards where they exist
5. **Document edge cases**: Explain what happens in unusual scenarios

## Anti-Pattern Warning
Avoid clever names that require users to learn your vocabulary:
- "Reset" (preserve data? which data?)
- "Clean" (how much cleaning?)
- "Optimize" (what kind of optimization?)
- "Process" (what processing?)

## Real-World Example
**Before**: "reset" mode caused user confusion - "I don't understand reset too well"
**After**: "graceful" vs "nuclear" modes with clear documentation
**Impact**: Immediate user understanding and confidence

## Related Patterns
- Two-Mode Operations Pattern
- Deterministic Behavior Pattern
- Self-Documenting Code

---
*This pattern was extracted from: ULog Parser WebApp Docker Management Implementation*