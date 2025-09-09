# Anti-Pattern: Confusing Terminology

*Created: 2025-08-14*

## ⚠️ Problem Description
Using clever or ambiguous names that obscure system behavior, making users unable to predict what operations will do.

**Why This is Harmful**: Users can't confidently use the system when they can't predict outcomes

## 🔍 Detection Signs
- Users ask "What does this do?" frequently
- Support tickets about unexpected behavior
- Users say "I don't understand [feature] too well"
- Inconsistent usage patterns (users avoiding certain features)
- Need for extensive documentation to explain basic operations

## ❌ Example (What NOT to Do)
```bash
# Confusing - users can't predict behavior
./manage.sh reset     # Does this preserve data? Which data?
./manage.sh clean     # How thorough? What gets removed?
./manage.sh optimize  # What kind of optimization?

# API endpoints
DELETE /users/process    # What processing? Soft delete? Hard delete?
POST /data/handle       # Handle how? Transform? Validate? Store?

# Configuration options
advanced_mode = true    # Advanced how? What changes?
smart_caching = false   # Smart in what way?
```

## ✅ Solution
Replace ambiguous terms with descriptive, specific alternatives:

```bash
# Clear - intent is obvious
./manage.sh graceful-shutdown  # Preserves data, gentle approach
./manage.sh nuclear-reset      # Obviously destructive, emergency only
./manage.sh status            # Just shows information

# API endpoints  
DELETE /users/deactivate      # Soft delete, preserves data
DELETE /users/permanently     # Hard delete, data gone forever
POST /data/validate-and-store # Exactly what it does

# Configuration options
strict_validation = true      # Specific behavior
preserve_cache_on_restart = false  # Exact outcome described
```

## 🎯 Prevention Strategy
1. **User Testing**: Ask unfamiliar users what they think terms mean
2. **Specificity Over Cleverness**: "Archive" beats "Remove"
3. **Document Impact**: What exactly happens when this runs?
4. **Follow Conventions**: Use industry-standard terminology when available
5. **Code Review Checklist**: Flag ambiguous naming during reviews

## 📊 Impact Measurement
**Before**: "I don't understand reset too well (wording / functionality is not very clear)"
**After**: "Simple, clean, deterministic"
**Metrics**: Reduced support questions, increased feature adoption, higher user confidence

## 🔄 Common Variations
- **Magic Numbers**: `timeout = 42` (why 42?)
- **Acronym Overload**: `processRTCData()` (what's RTC?)
- **Domain Jargon**: Technical terms without explanation
- **Verb Ambiguity**: "Process", "Handle", "Manage" without specifics

## 🚨 Real Consequences
- **User Frustration**: People avoid features they don't understand
- **Support Overhead**: More questions and tickets
- **Adoption Barriers**: New users struggle to get started
- **Data Loss**: Users accidentally trigger destructive operations
- **Team Inefficiency**: Developers spend time explaining instead of building

## 💡 Quick Fixes
1. **Rename Operations**: `reset` → `graceful-shutdown` + `nuclear-reset`
2. **Add Descriptions**: Include brief explanations in UI/docs
3. **Use Examples**: Show typical use cases for each option
4. **Confirm Destructive Actions**: "This will permanently delete X. Continue?"

---
*Avoid this anti-pattern to prevent user confusion and improve system adoption.*