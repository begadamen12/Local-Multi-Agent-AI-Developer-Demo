# 🤖 Local Multi-Agent AI Software Developer (LangGraph & Ollama)

> ⚠️ **Important Disclaimer (Demo / Proof of Concept):**
>
> This project is an **experimental prototype (Demo)** and is **not production-ready**. It was built to explore local multi-agent orchestration, sandboxing, and automated code generation.

## 📖 Project Overview

This is a **100% local AI software development assistant** powered by **LangGraph** and **Ollama**. It takes user coding requests, analyzes intent, drafts an architectural blueprint, and decomposes the work into isolated sub-tasks executed by specialized **Sub-Agents**, all wrapped inside a strict security sandbox to prevent unauthorized file access or dangerous terminal commands.

### 💡 Key Takeaway: High Performance on 8GB VRAM
This prototype demonstrates that a **lightweight local model running on an 8GB VRAM GPU** can achieve remarkably strong software engineering performance when given proper architectural orchestration, structured memory, and the right tools—proving that effective agentic workflows are not exclusively dependent on massive cloud models.

## 🏗️ System Architecture & Workflow

The system uses a LangGraph `StateGraph` composed of **7 core nodes**, dividing responsibilities between two local LLMs:

* **`llama3.1:8b`**: Handles workspace extraction, intent classification, architectural planning, and final report synthesis.
* **`qwen2.5-coder:7b`**: Handles task decomposition, code generation, syntax verification, and end-to-end testing.

### Execution Pipeline:

1. **`Extractor Node`**: Identifies the target project folder name and determines whether to create a new project or open an existing one.
2. **`Workspace Node`**: Sets up the isolated project workspace and prompts the user in the terminal for explicit approval (`y/n`) before creating new directories.
3. **`Intent Detection Node`**: Classifies the user's input into one of three intents:
   * `build`: Create a new project, write/edit code, delete files, or execute terminal commands.
   * `chat`: Read-only technical Q&A and explanations about the active project.
   * `none`: General or off-topic conversations unrelated to software development.
4. **`Planner Node`**: Generates a structured architectural blueprint in `Coder_File_read.md` and logs project context into `current_state.md`.
5. **`Orchestrator Node`**: Reads the blueprint and breaks it down into sequential, file-based `SubTasks`.
6. **`Sub-Agent Workers (Orchestrator-Worker Pattern)`**: Spawns an isolated sub-agent (`WorkerState`) for each sub-task to execute a mini-lifecycle: **Inspect** $\rightarrow$ **Write** $\rightarrow$ **Verify/Test** $\rightarrow$ **Report**.
7. **`Synthesizer Node`**: Aggregates all sub-agent reports into a concise final delivery summary and updates persistent memory.

## 📂 Project Structure

* **`model.py`**: The core engine containing LLM initializations, node definitions, routing logic, the worker subgraph, and the main `StateGraph`.
* **`StateGraph.py`**: Defines Pydantic schemas (`ExtractorOutput`, `PlannerOutput`, `TaskPlan`, `SubTask`) and shared graph states (`AgentState`, `WorkerState`).
* **`Call_Tool.py`**: Provides the toolset available to the agents (`list_files`, `R_F` for reading, `W_F` for writing, `D_F` for user-approved deletion, `Run_Command` for terminal execution, and `duckduckgo_search`).
* **`Secure_Mod.py`**: The security and sandboxing layer. Restricts all AI file operations strictly inside the `Projects/` directory, blocks directory traversal (`../`), and intercepts risky system commands (`rm`, `del`, `shutdown`, etc.) for manual user confirmation.

## ✨ Key Problems Solved

### Solving Context Loss & "Forgetting" in Local Models

Small local models often lose focus or forget earlier file structures when asked to build an entire application in a single pass. This project solves that through two mechanisms:

* **Persistent Markdown Memory (`current_state.md`):** Maintains a running log of user requests, architectural decisions, and completed work inside each project workspace.
* **Sub-Agent Task Decomposition:** Instead of having one model generate the entire codebase at once, the **Orchestrator** splits the blueprint into isolated file-level **Sub-Tasks**, allowing dedicated **Sub-Agents** to focus on writing and verifying one file at a time.

## ⚠️ Current Limitations & Future Roadmap

1. **Limited Web Search & Outdated Library Knowledge:**
   * The project currently relies on free `DuckDuckGo` search (`ddgs`), which is insufficient for helping local models retrieve the latest framework documentation or modern library APIs.
   * **Impact:** The system performs well when relying on the model's **internal training memory** and standard stacks, but struggles with cutting-edge libraries or fast-changing frameworks.
   * **Recommended Upgrade:** Integrate dedicated AI search APIs built for agents, such as **Tavily AI**, **Exa (Metaphor)**, **Serper.dev**, or **Brave Search API**.

2. **No Evaluator / Critic Agent Yet:**
   * Currently, sub-agents perform basic verification (e.g., `py_compile` or `unittest`). A great next step is adding a dedicated **Evaluator Node** (Evaluator-Optimizer pattern) to review code quality, logic, and edge cases before finalizing the build.

## ⚙️ Configuration & Customization

### Adjusting the Maximum Number of Sub-Agents

You can control how many sub-tasks (and consequently how many sub-agents) the orchestrator can generate at once by modifying the `max_length` parameter in `StateGraph.py`:

```python
class TaskPlan(BaseModel):
    # Set a maximum limit here (e.g., 5 tasks) to prevent the model from over-fragmenting the work
    tasks: list[SubTask] = Field(
        description="List of required sub-tasks",
        max_length=5  # <-- Adjust this number based on your hardware and project size
    )
```

*(Note: Remember to also update the matching limit instruction inside `Prompt_orchestrator` in `model.py` so the prompt aligns with the Pydantic schema).*

## 🚀 Prerequisites & Setup

1. **Install Ollama and pull the required models:**
   > **💡 Pro Tip for Code Quality:** It is strongly recommended to use the **Q6 quantized version** (`qwen2.5-coder:7b-instruct-q6_K`) rather than the default `Q4` quantization for noticeably better coding accuracy and fewer syntax mistakes.
   ```bash
   ollama pull llama3.1:8b
   ollama pull qwen2.5-coder:7b-instruct-q6_K
   ```
   *(If you pull the `q6_K` tag, make sure to update the model name in `model.py` accordingly).*

2. **Optimize Ollama for 8GB VRAM Efficiency (Linux):**
   To enable Flash Attention and 8-bit KV cache quantization so the models run fast and fit comfortably within 8GB VRAM with larger context windows (`num_ctx=16384`), edit the Ollama systemd service:
   ```bash
   sudo systemctl edit ollama.service
   ```
   Add the following environment variables under the `[Service]` section:
   ```ini
   [Service]
   Environment="OLLAMA_FLASH_ATTENTION=1"
   Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
   ```
   Save the file and restart Ollama:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart ollama
   ```

3. **Install Python dependencies:**
   ```bash
   pip install langgraph langchain-ollama langchain-core pydantic python-dotenv ddgs
   ```

4. **Configure environment variables:**
   Create a `.env` file in the root directory and define the workspace path:
   ```env
   path=./Projects
   ```

5. **Run the application:**
   ```bash
   python model.py
   ```