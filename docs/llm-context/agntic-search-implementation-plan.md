### Guiding Principles

1.  **LLM as the Brain:** The core of this system will be an LLM-powered agent that reasons about the user's query and decides which tools to use. We will not write complex, hardcoded `if/else` logic for orchestration.
2.  **Tools on Demand:** We will use the existing `default_api` tools (`search_file_content`, `glob`, `read_file`) and `run_shell_command` for `git` access. We will not build new, complex tools unless absolutely necessary.
3.  **Configuration over Code:** Domain-specific knowledge (like the `PX4_DOMAIN_MAP`) will be stored in YAML files and fed to the LLM as context, not hardcoded as rules.

---

### Phase 1: Scaffolding and Basic Integration (The "Plumbing")

**Goal:** Set up the foundational files and integrate the new agent into the existing chat flow.

*   **Step 1.1: Create the Agent File**
    *   **What:** Create a new file: `backend/modules/agents/agentic_search_agent.py`.
    *   **How:** This file will contain a new class, `AgenticSearchAgent`, which inherits from `BaseAgent`. It will have a primary method, `async def search(self, query: str)`.
    *   **Reasoning:** This isolates the new search logic into its own module, following the existing agent-based architecture. It keeps the codebase clean and modular.

*   **Step 1.2: Create the Configuration File**
    *   **What:** Create a new YAML file: `backend/config/agentic_search_px4_map.yaml`.
    *   **How:** Populate this file with the `PX4_DOMAIN_MAP` content from the discussion document.
    *   **Reasoning:** Externalizing configuration makes the agent more flexible. We can update our domain knowledge without changing any Python code, which is a core principle of good software design.

*   **Step 1.3: Update the Chat Agent for Routing**
    *   **What:** Modify `backend/modules/agents/chat_agent.py`.
    *   **How:** The logic in `_should_use_px4_expert` will be updated. It will be repurposed to decide whether a query is a general chat question or a technical codebase question. If it's a technical question, it will instantiate and call our new `AgenticSearchAgent`.
    *   **Reasoning:** This reuses the existing entry point and decision-making logic. We are simply redirecting the "expert" consultation to our new, more powerful agentic search system instead of the old one.

---

### Phase 2: The LLM-Powered Reasoning Loop (The "Brain")

**Goal:** Implement the core agentic loop where the LLM uses tools to answer a query. This is the most critical phase.

*   **Step 2.1: Implement the `search` Method**
    *   **What:** Flesh out the `search` method in `AgenticSearchAgent`.
    *   **How:** This method will not contain complex logic. Instead, it will construct a single, powerful prompt for the LLM and execute it. This prompt will instruct the LLM to behave as a "Reason+Act" (ReAct) agent.
    *   **Reasoning:** This is the essence of "leveraging the LLM". We are offloading the complex task of planning and tool selection to the model itself, which is far more flexible and powerful than any logic we could write by hand.

*   **Step 2.2: Design the ReAct Prompt**
    *   **What:** Create a prompt template for the agent.
    *   **How:** The prompt will contain the following sections:
        1.  **Persona:** "You are an expert PX4 software engineer. Your goal is to answer the user's question by exploring the codebase."
        2.  **Instructions:** "Think step-by-step. First, form a plan. Then, use the available tools to execute your plan. Observe the results from each tool call and refine your plan. Repeat until you have enough information."
        3.  **Tools:** "You have the following tools available: `glob`, `read_file`, `search_file_content`, `run_shell_command`. [Tool definitions will be injected here]."
        4.  **User Query:** The user's actual question.
        5.  **Scratchpad:** A section for the LLM to write down its thoughts, the tool it's using, and the results.
    *   **Reasoning:** The ReAct framework is a proven method for enabling LLMs to solve complex problems by interacting with tools. By explicitly telling the model to "think" and "act", we guide it to break down the problem and show its work, leading to more accurate and transparent results.

---

### Phase 3: Contextual Enhancement (The "Expert Hints")

**Goal:** Make the agent smarter by providing it with our expert domain knowledge.

*   **Step 3.1: Load the Domain Map**
    *   **What:** In `AgenticSearchAgent`, load the `agentic_search_px4_map.yaml` file.
    *   **How:** Use the existing `config_loader.py` utility to parse the YAML into a Python dictionary.
    *   **Reasoning:** Reusing existing utilities is efficient and consistent with the project's standards.

*   **Step 3.2: Inject Hints into the Prompt**
    *   **What:** Add a new section to the ReAct prompt from Phase 2.
    *   **How:** Before the "User Query" section, add a "Hints" section. It will say: "Here are some hints about the PX4 codebase structure to help you get started: [Insert formatted content of the domain map here]".
    *   **Reasoning & Tradeoff:** This is a critical design choice. Instead of using the domain map as a rigid set of rules (e.g., `if query mentions 'sensors', then glob('src/drivers')`), we provide it as a *suggestion* to the LLM.
        *   **Benefit:** This is far more flexible. The LLM can use the hint as a starting point, but if its reasoning leads it elsewhere, it's free to explore. This allows the agent to discover information in unexpected places, something a hardcoded system could never do.
        *   **Tradeoff:** This may be slightly slower than a hardcoded rule, but the massive gain in flexibility and robustness is well worth it.

---

### Phase 4: Response Synthesis and Finalization

**Goal:** Consolidate the gathered information into a clear, final answer for the user.

*   **Step 4.1: The Synthesis Step**
    *   **What:** Once the ReAct loop from Phase 2 is complete, the agent will have a "scratchpad" full of tool outputs (file contents, search results, etc.). The final step is to synthesize this information.
    *   **How:** We will make a *second*, separate LLM call. The prompt for this call will be: "You are a helpful assistant. Based on the following context gathered from the PX4 codebase, please provide a comprehensive answer to the user's original query. Cite file paths and line numbers where appropriate."
    *   **Reasoning:** This separates the task of "finding information" from "explaining information". The ReAct loop is an expert at tool use, and a separate summarization prompt is an expert at generating high-quality, human-readable text. This separation of concerns leads to a better final result.