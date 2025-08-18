# Context Files Index - ULog Parser WebApp

*Central index of all context files and their purposes*

---

## 📁 **ACTIVE CONTEXT FILES**

### **Primary Context File**
| File | Purpose | Content | Update Frequency |
|------|---------|---------|------------------|
| [`ACTIVE.md`](./ACTIVE.md) | **Main coordination file** - Current state, priorities, and active discussions | 5 sections: Discuss, Plan, TODO, Feedback, Summary | Daily during development |

### **Architecture & Development Files**
| File | Purpose | Content | Update Frequency |
|------|---------|---------|------------------|
| [`ARCHITECTURE_GUIDE.md`](./ARCHITECTURE_GUIDE.md) | **Architecture documentation** - Agent system, expert system, development patterns | Agent/expert patterns, file locations, workflows | When architecture changes |
| [`DEVELOPMENT_PROCESS.md`](./DEVELOPMENT_PROCESS.md) | **Development workflow** - Processes, standards, and guidelines | Development standards, code quality, review process | When processes change |

### **Planning & TODO Files**  
| File | Purpose | Content | Update Frequency |
|------|---------|---------|------------------|
| [`../../todo.md`](../../todo.md) | **Next implementation tasks** - Specific actionable items with priorities | Critical priorities, success criteria, completed items | Weekly or per milestone |
| [`../../summary.md`](../../summary.md) | **Project overview** - High-level achievements, current state, next steps | Major milestones, lessons learned, vision | Monthly or major releases |

### **Historical Context Files**
| File | Purpose | Content | Update Frequency |
|------|---------|---------|------------------|
| [`../llm-context/discussion.md`](../llm-context/discussion.md) | **Implementation discussions** - Technical decisions and architecture debates | MCP analysis, expert system design | Archive (read-only) |
| [`../llm-context/plan.md`](../llm-context/plan.md) | **Implementation planning** - Detailed phase breakdowns and requirements | Week-by-week implementation plan | Archive (read-only) |
| [`../llm-context/feedback.md`](../llm-context/feedback.md) | **Development feedback** - Reviews, validation, and lessons learned | Implementation quality assessment | Archive (read-only) |

---

## 📋 **CONTEXT FILE USAGE GUIDELINES**

### **For Daily Development** → Use `ACTIVE.md`
- Add quick updates to relevant sections
- Keep entries concise and cite files/functions
- Append to sections, don't rewrite

### **For Task Management** → Use `todo.md`
- Critical priorities with clear success criteria
- Specific file paths and implementation details
- Mark items complete when actually finished

### **For Project Status** → Use `summary.md`
- High-level progress and achievements
- Major architectural decisions
- Overall project direction and vision

### **For Historical Reference** → Use `llm-context/` files
- Previous implementation phases
- Technical research and analysis
- Detailed planning documents (archived)

---

## 🔄 **CONTEXT UPDATE WORKFLOW**

### **Daily Updates**
1. **During Development**: Add to `ACTIVE.md` sections
2. **Task Completion**: Update `todo.md` status
3. **Major Changes**: Update `ACTIVE.md` current state

### **Weekly Reviews**
1. **Consolidate**: Move completed items from `ACTIVE.md` to `summary.md`
2. **Clean Up**: Archive old discussions to `llm-context/`
3. **Refresh**: Update priorities in `todo.md`

### **Milestone Reviews**
1. **Archive**: Move implementation details to `llm-context/`
2. **Summarize**: Update `summary.md` with achievements
3. **Plan**: Reset `ACTIVE.md` for next phase

---

## 🚫 **DEPRECATED/ARCHIVE FILES**

These files are kept for reference but no longer actively updated:

- `docs/llm-context/implementation_reality_check.md` - Analysis of incomplete implementation
- `docs/llm-context/missing_pieces_analysis.md` - Gap analysis (already addressed)
- `docs/llm-context/hardcoding_origin_analysis.md` - Root cause analysis of issues
- `docs/llm-context/phase-*-implementation-summary.md` - Phase-specific summaries

---

## 🎯 **CONTEXT MANAGEMENT PRINCIPLES**

1. **Single Source of Truth**: `ACTIVE.md` for current state
2. **Clear Purposes**: Each file has specific role and audience
3. **Regular Cleanup**: Archive old content, keep active files clean
4. **Honest Assessment**: Status must match actual implementation
5. **Actionable Items**: TODOs must be specific and measurable

---

## 🔧 **CONTEXT UPDATE TOOL**

**Automated Context Updates**: Use `backend/scripts/update_context.py` for programmatic updates

### **Quick Commands**
```bash
# Add to active discussion (during development)
python backend/scripts/update_context.py discuss "Fixed bug in chat interface"

# Add TODO item to both active and todo.md  
python backend/scripts/update_context.py todo "Implement parameter validation"

# Archive completed feedback
python backend/scripts/update_context.py feedback "Code review completed" --target split

# Show detailed help
python backend/scripts/update_context.py --help-usage
```

### **Tool Features**
- ✅ **Centralized Updates**: Updates both ACTIVE.md and individual files
- ✅ **Automatic Timestamps**: Updates "Last Updated" in ACTIVE.md
- ✅ **Smart File Creation**: Creates files with appropriate headers
- ✅ **Archive Support**: Handles both active and archived content
- ✅ **Validation**: Checks that required context files exist

---

## 🔧 **QUICK REFERENCE**

**Need to add a quick update?** → Use update tool or edit `ACTIVE.md` directly  
**Need to track a new task?** → `python backend/scripts/update_context.py todo "task description"`  
**Need project overview?** → `summary.md`  
**Need historical context?** → `llm-context/` files  

**File too long?** → Archive old content to `llm-context/`  
**Status unclear?** → Check this index for file purposes