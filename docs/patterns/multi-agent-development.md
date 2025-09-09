# Multi-Agent Development Pattern

*Scope: Universal | Created: 2025-08-14*

## Overview
Use specialized agents for implementation and validation to achieve higher quality solutions.

## Pattern Description
**Core Pattern**: Implementation Agent + Validation Agent + LLM as Judge

**When to Use**: Complex features, quality-critical code, system design decisions

## Example Implementation
```
User Request: "Create simple, clean, deterministic Docker management"

Agent 1 (Implementation):
- Analyzes requirements
- Designs solution architecture  
- Implements code and documentation
- Provides working solution

Agent 2 (Validation):
- Reviews against original requirements
- Tests implementation quality
- Validates "simple, clean, deterministic" criteria
- Confirms solution meets expectations

LLM Judge:
- Evaluates both agents' work
- Ensures quality standards met
- Confirms requirements satisfied
```

## Applications
- **System Architecture**: One agent designs, another reviews scalability/security
- **Code Reviews**: Implementation agent writes, review agent checks quality/standards
- **Documentation**: Writing agent creates docs, review agent checks clarity/completeness  
- **Testing**: Test design agent creates cases, validation agent ensures coverage
- **Requirements Analysis**: Analysis agent breaks down needs, validation agent checks feasibility

## Benefits
- **Higher Quality**: Specialized focus improves each aspect
- **Reduced Bias**: Different perspectives catch blind spots
- **Better Coverage**: Implementation + validation covers more edge cases
- **Quality Assurance**: Built-in review process prevents poor solutions
- **Learning**: Each agent improves through specialized feedback

## Implementation Guidelines
1. **Clear Roles**: Define what each agent is responsible for
2. **Different Perspectives**: Ensure agents approach from different angles
3. **Quality Criteria**: Establish measurable success criteria upfront
4. **Iterative Review**: Allow agents to refine based on feedback
5. **Final Validation**: Judge confirms solution meets original requirements

## Comparison with Single-Agent
| Aspect | Single Agent | Multi-Agent |
|--------|-------------|------------|
| **Speed** | Faster initial | Slower but thorough |
| **Quality** | Good | Excellent |
| **Coverage** | May miss edge cases | Comprehensive |
| **Validation** | Self-review only | Independent validation |
| **Learning** | Limited feedback | Rich, specialized feedback |

## Real-World Example
**Task**: Docker management system improvement
**Agent 1**: Implemented graceful/nuclear modes, fixed signal handling, created documentation
**Agent 2**: Validated against "simple, clean, deterministic" requirements
**Outcome**: LLM judge confirmed solution exceeded expectations, user satisfied

## When NOT to Use
- Simple, straightforward tasks (overhead not justified)
- Time-critical situations requiring immediate solutions
- Well-understood problems with established patterns
- Prototype/throwaway code

## Related Patterns
- Code Review Process
- Test-Driven Development
- Design Review Pattern

---
*This pattern was extracted from: ULog Parser WebApp Docker Management Implementation*