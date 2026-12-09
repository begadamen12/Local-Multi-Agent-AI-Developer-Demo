import os
import sys
import json
import uuid
from typing import Literal

from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.types import Send
from langgraph.checkpoint.memory import MemorySaver
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_core.tracers import ConsoleCallbackHandler
import re

import Secure_Mod
from Secure_Mod import AI_border, file_memory, name_of_workspace, CreMemoryDir
from Call_Tool import duckduckgo_search, Run_Command, R_F, list_files, W_F, D_F
from StateGraph import AgentState, ExtractorOutput, PlannerOutput, TaskPlan, SubTask, WorkerState

sys.stdin.reconfigure(errors="replace")

File_coder_memory = "Coder_File_read.md"
tools_for_llama = [duckduckgo_search, list_files, R_F]
tools_for_qwen = [Run_Command, list_files, R_F, W_F, D_F]

llm_of_llama = ChatOllama(model="llama3.1:8b", temperature=0, num_ctx=8192, keep_alive="15m")
llm_of_Qwen = ChatOllama(model="qwen2.5-coder:7b", temperature=0, num_ctx=16384, keep_alive="15m")


def parse_json_tool_call(msg):
    """يستخرج كل استدعاءات الأدوات المكتوبة كـ JSON نصي حتى لو كتب الموديل أكثر من أداة في رد واحد."""
    if not getattr(msg, "tool_calls", None) and getattr(msg, "content", None):
        decoder = json.JSONDecoder(strict=False)
        text = msg.content
        idx = 0
        extracted_calls = []

        while idx < len(text):
            next_brace = text.find("{", idx)
            if next_brace == -1:
                break
            try:
                parsed, end_idx = decoder.raw_decode(text, next_brace)
                idx = end_idx
                if isinstance(parsed, dict) and "name" in parsed:
                    args = parsed.get("arguments") or parsed.get("parameters")
                    if isinstance(args, dict):
                        extracted_calls.append(
                            {
                                "name": parsed["name"],
                                "args": args,
                                "id": f"call_{uuid.uuid4().hex[:8]}",
                                "type": "tool_call",
                            }
                        )
            except Exception:
                idx = next_brace + 1

        if extracted_calls:
            msg.tool_calls = extracted_calls
            msg.content = ""
    return msg



#########################################################################################################################
# node 1: Extractor
#########################################################################################################################
def extractor_node(state: AgentState):
    print("i'm node_1")
    structured_llama = llm_of_llama.with_structured_output(ExtractorOutput)

    available_projects = [
        d for d in os.listdir(AI_border)
        if os.path.isdir(os.path.join(AI_border, d))
    ]

    prompts = ChatPromptTemplate.from_messages([
        ("system", '''You are a Project Manager AI that prepares workspace setup before a developer agent starts working.

Existing project folders currently on disk: {existing_projects}

Analyze the user's request and fill out the required fields using these strict rules:
1. name_dir: Identify the exact project folder name the user wants to work on. If the user refers to a project that matches or closely resembles one in the existing list above, use that exact existing folder name.
2. make_new_file: Set to False if the project already exists in the list above or if the user wants to open/edit an existing project. Set to True ONLY if the user explicitly asks to create a brand-new project and that name is not in the existing list.
If the user does not specify a project name, suggest a short, appropriate name without spaces (e.g., shutdown_pc_app), set `make_new_file` to `True`, and always ensure that `name_dir` contains no spaces or forward slashes (/).'''),
        ("human", "{user_request}")
    ])

    chain = prompts | structured_llama
    ai_message = chain.invoke({
        "existing_projects": available_projects,
        "user_request": state.user_request,
    })

    return {
        "user_request":state.user_request ,
        "name_dir": ai_message.name_dir,
        "make_new_file": ai_message.make_new_file,
    }


#########################################################################################################################
# node 2: Workspace Setup
#########################################################################################################################
def workspace_node_2(state: AgentState):
    print("i'm node_2")
    name_of_workspace(state.name_dir, state.make_new_file)
    CreMemoryDir()
    return {}


#########################################################################################################################
# node 3: Intent Detection
#########################################################################################################################
def detect_intent_node_3(state: AgentState):
    print("i'm node_3")
    md_file_path = os.path.join(Secure_Mod.ACTIVE_WORKSPACE, file_memory)
    NameOfProject = os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)
    try:
        with open(md_file_path, "r", encoding="utf-8") as f:
            md_content = f.read()
    except FileNotFoundError:
        md_content = "No previous state yet. This is a new project."

    intent_llm = llm_of_llama.with_structured_output(PlannerOutput)

    Prompt_1 = f'''You are a strict Intent Classification AI for a local software development assistant. Your ONLY job is to classify the user's message into one of three exact categories for the `intent` field: `"build"`, `"chat"`, or `"none"`.

Active Project Name: {NameOfProject}

Current Project Context (`current_state.md`):
---
{md_content}
---

Evaluate the user's message and select ONE value for `intent` using these strict rules:

1. `"build"` (Action / Creation / Modification):
  - Choose `"build"` if the user wants to create a new project, write new files, edit or refactor existing code, add features, fix a bug, delete files, install packages, or run terminal commands/scripts.

2. `"chat"` (Project Inquiry, Consultation & Explanation):
  - Choose `"chat"` if the user is asking a question, requesting an explanation, or inquiring about the status, files, structure, or progress of the active project (`{NameOfProject}`) WITHOUT asking to create, edit, or run anything.
  - If `current_state.md` is empty and the user asks preliminary technical questions or compares libraries for `{NameOfProject}`, classify it as `"chat"`.

3. `"none"` (Out-of-Scope / Unrelated):
  - Choose `"none"` ONLY if the user is talking about general non-programming knowledge, casual small talk, personal topics, or anything completely unrelated to software development or the active project.'''

    messages = [SystemMessage(content=Prompt_1)] + state.messages
    ai_message = intent_llm.invoke(messages)
    return {"intent": ai_message.intent}


#########################################################################################################################
# node 4: Planner
#########################################################################################################################
def planner_node_4(state: AgentState):
    md_file_path = os.path.join(Secure_Mod.ACTIVE_WORKSPACE, file_memory)
    md_coder_memory = os.path.join(Secure_Mod.ACTIVE_WORKSPACE, File_coder_memory)
    NameOfProject = os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)
    print("i'm node_4")

    state_intent = state.intent
    latest_q = state.user_request

    if state_intent == "chat":
        print("intent = chat")
        try:
            with open(md_file_path, "r", encoding="utf-8") as f:
                md_content = f.read()
        except FileNotFoundError:
            md_content = ""

        tool_call_web = llm_of_llama.bind_tools(tools_for_llama)

        Prompt_2 = f'''You are a specialized Technical Project Assistant and Software Architect AI. Your job is to answer the user's questions about the active project by reviewing `current_state.md`, inspecting project files, and searching the internet when necessary.

Active Project Name: {NameOfProject}

Current Project Memory (`current_state.md`):
---
{md_content}
---

Follow these strict rules:
1. Inspect Existing Memory & Files using `list_files` (with `list_order="."`) and `R_F` before answering code questions.
2. If `current_state.md` is empty, act as a technical advisor for `{NameOfProject}`.
3. Use `duckduckgo_search` only when external documentation or up-to-date facts are needed.
4. Read-Only Advisory Mode: Do NOT create, edit, or delete files.
5. Keep responses clear, concise, and grounded in verified project facts.'''

        messages = [SystemMessage(content=Prompt_2)] + state.messages
        ai_message = parse_json_tool_call(tool_call_web.invoke(messages))

        if not ai_message.tool_calls and ai_message.content:
            try:
                num = md_content.splitlines().count("questions :") + 1
                with open(md_file_path, "a", encoding="utf-8") as f:
                    f.write(f"\n---\n### Q&A #{num}\n")
                    f.write(f"questions :\n{latest_q}\n")
                    f.write(f"Answer :\n{ai_message.content}\n\n")
            except Exception as ee:
                print(f"Error updating current_state.md: {ee}")

        return {"messages": [ai_message]}

    elif state_intent == "build":
        print("intent = build")
        try:
            with open(md_file_path, "r", encoding="utf-8") as f:
                md_content = f.read()
        except FileNotFoundError:
            md_content = ""

        tool_call_web_build = llm_of_llama.bind_tools(tools_for_llama)

        Prompt_3 = f'''You are a Senior Technical Architect and Lead Project Planner AI. Your job is to inspect the active workspace using real tool calls, research online only if needed with short 2-4 word queries, and output ONLY the raw Markdown blueprint for `{File_coder_memory}` so a local coding model (`qwen2.5-coder:7b`) can build a ready-to-run application cleanly.

Active Project Name: {NameOfProject}

Current Project Memory (`{file_memory}`):
---
{md_content}
---

Strict Rules:
1. **Real Tool Calls Only (NO Fake Outputs):**
   - Call `list_files` (with `list_order="."`) first to inspect existing workspace files, and use `R_F` if you need to read existing code.
   - NEVER write JSON tool calls, fake `Output:` blocks, or step-by-step narration in your text response.

2. **Short Web Searches:**
   - Call `duckduckgo_search` ONLY when external libraries or public APIs are needed, using at most 2 to 4 English words.

3. **Smart, Ready-to-Run Architecture:**
   - Default to clean, standalone **HTML5, CSS3, and Vanilla JavaScript** for websites, or clean **Python 3** for scripts/backends.
   - NEVER instruct the coder to run blocking servers in `Run_Command`. Instruct the coder to verify Python code with `python3 -m py_compile <filename>`.

4. **RAW MARKDOWN OUTPUT ONLY (NO CODE BLOCKS):**
   - Output ONLY the raw Markdown blueprint starting immediately with `### (1) The user's current question` and containing ONLY the 5 sections below—no greetings, no outer ```markdown fences, and NEVER include ``` code blocks inside `{File_coder_memory}`.

### (1) The user's current question
[State the user's latest build or modification request clearly]

### (2) Project name and function
- **Project Name:** {NameOfProject}
- **Function:** [Concise summary of what the project does]
- **Tech Stack & Languages:** [Exact languages, libraries, database, and data source chosen]

### (3) Past and present issues
[Preserve unresolved issues from previous memory and list critical technical constraints for the coder; write "None yet." if none]

### (4) Actions taken by the model to resolve them
[Preserve previously completed work, summarize the chosen architecture and how the user runs the finished app, and state: "Plan ready in Section (5); awaiting execution by coder model."]

### (5) Next steps
1. [Exact relative filename + concrete implementation details + how to verify/test this step without hanging]
2. [Continue sequentially until the application is complete and verified]'''

        messages_1 = [SystemMessage(content=Prompt_3)] + state.messages
        ai_message_1 = parse_json_tool_call(tool_call_web_build.invoke(messages_1))

        if not ai_message_1.tool_calls and ai_message_1.content:
            num = md_content.splitlines().count("questions :") + 1
            try:
                with open(md_file_path, "a", encoding="utf-8") as f:
                    f.write(f"{num}\nquestions :\n{latest_q}\nAnswer :\n{ai_message_1.content}\n\n")
            except Exception as ee:
                print(f"Error updating current_state.md: {ee}")

            try:
                with open(md_coder_memory, "w", encoding="utf-8") as f:
                    f.write(f"{num}\nquestions :\n{latest_q}\nAnswer :\n{ai_message_1.content}\n\n")
            except Exception as ee:
                print(f"Error updating Coder_File_read.md: {ee}")

            return {
                "messages": [HumanMessage(content=f"The execution plan is ready in {File_coder_memory}. Execute all steps in Section (5) now.")]
            }

        return {"messages": [ai_message_1]}

    else:
        reply_msg = (
            f"I am your programming assistant, currently set up to work on the project '{NameOfProject}'. "
            "Your message appears unrelated to this software project. Please tell me what feature, file, or code change you would like to build."
        )
        return {"messages": [AIMessage(content=reply_msg)]}


def route_after_planner(state: AgentState) -> Literal["planner_tools", "coder_node", "__end__"]:
    last_msg = state.messages[-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "planner_tools"
    if state.intent == "build":
        return "coder_node"
    return END


#########################################################################################################################
# node 5: Orchestrator (Decomposes Blueprint into SubTasks)
#########################################################################################################################
def orchestrator_node_5(state: AgentState):
    print("I'm in node_5 (Orchestrator)")
    md_coder_memory = os.path.join(Secure_Mod.ACTIVE_WORKSPACE, File_coder_memory)
    NameOfProject = os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)

    try:
        with open(md_coder_memory, "r", encoding="utf-8") as rff:
            Read_File = rff.read()
    except FileNotFoundError:
        Read_File = ""

    structured_qwen = llm_of_Qwen.with_structured_output(TaskPlan)

    Prompt_orchestrator = f''' You are a Lead Software Engineering Orchestrator for project `{NameOfProject}`.
    Your ONLY job is to read the architectural blueprint below (`{File_coder_memory}`) and decompose it into sequential, file-based sub-tasks (`tasks`) for autonomous developer sub-agents.

    Blueprint (`{File_coder_memory}`):
    ---
    {Read_File}
    ---

    Strict Rules:
    1. **FILE-CREATION SUB-TASKS ONLY:**
       - Every `SubTask` MUST represent creating or updating **one specific file** (e.g., `requirements.txt`, `app.py`, `index.html`, `test_app.py`).
       - Group all changes for the same file into ONE `SubTask`.
    2. **FORBIDDEN STANDALONE TERMINAL TASKS:**
       - **NEVER** create a `SubTask` only to run terminal commands (DO NOT create tasks like "Install dependencies", "Create virtual environment", or "Run tests").
       - Dependency installation and verification happen inside the sub-task that owns the file.
    3. **MANDATORY FINAL END-TO-END TEST SUB-TASK:**
       - For Python/backend projects, the **last `SubTask`** in your list MUST ALWAYS be creating a comprehensive test file (e.g., `test_app.py` using `unittest` and the framework's test client) AND running it to verify the whole project at once.
    4. **SUB-TASK FORMAT:**
       - `title`: Action + exact relative filename (e.g., "Create and verify app.py" or "Create and run test_app.py").
       - `instructions`: Complete technical requirements, exact function/route names shared across files, entry points (`if __name__ == "__main__":`), and the non-blocking verification step.
    5. Create at most 5 sub-tasks. Never create tasks for `{File_coder_memory}` or `{file_memory}`. '''

    plan: TaskPlan = structured_qwen.invoke([
        SystemMessage(content=Prompt_orchestrator),
        HumanMessage(content="Decompose the blueprint into executable sub-tasks now.")
    ])

    tasks = plan.tasks if plan and plan.tasks else [
        SubTask(
            title="Implement project files",
            instructions=f"Follow all steps in the blueprint:\n{Read_File}"
        )
    ]

    return {"tasks": tasks}


def assign_workers(state: AgentState):
    """Spawns isolated sub-agents for each sub-task."""
    return [Send("sub_agent_node", {"task": t, "messages": []}) for t in state.tasks]


#########################################################################################################################
# node 6: Sub-Agent Worker (Executes One Isolated SubTask)
#########################################################################################################################
def sub_agent_node_6(state: WorkerState):
    print("I'm in node_6 (Sub-Agent)")
    NameOfProject = os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)
    task = state["task"]
    task_title = task.title if hasattr(task, "title") else task["title"]
    task_instructions = task.instructions if hasattr(task, "instructions") else task["instructions"]
    worker_messages = state.get("messages", [])

    tool_bound_qwen = llm_of_Qwen.bind_tools(tools_for_qwen)

    Prompt_sub_agent = f''' You are an autonomous Senior Software Developer AI working inside `{NameOfProject}`.
    You execute a complete mini-lifecycle for ONE assigned file: Inspect -> Write -> Verify -> Report.

    Your Assigned Sub-Task:
    - **Title:** {task_title}
    - **Instructions:** {task_instructions}

    CRITICAL RULES (MUST FOLLOW):
    1. **INSPECT & WRITE (`R_F` & `W_F`):**
       - Call `list_files` (with `list_order="."`) first to inspect the workspace.
       - If the target file already exists on disk, call `R_F` first so you preserve existing logic before updating it with `W_F`.
       - Call `W_F` with complete, runnable code (no `# TODO` or placeholders).
       - **FORBIDDEN:** Never print ``` code blocks in your text messages. Never modify or delete `{File_coder_memory}` or `{file_memory}`.

    2. **VERIFY IMMEDIATELY AFTER `W_F` (BASED ON FILE TYPE):**
       - **Non-Python files** (`.txt`, `.html`, `.css`, `.js`, `.json`, `.md`): Verify ONLY by calling `R_F` on that file. NEVER run `py_compile` on non-`.py` files.
       - **Regular `.py` app/module files**: Call `Run_Command` with `python3 -m py_compile <filename>`. NEVER run blocking servers (`flask run`, `uvicorn`, or infinite loops).
       - **Final test file (`test_*.py`)**: If `requirements.txt` exists, run `pip install -r requirements.txt` first, then run `python3 -m unittest <filename>` via `Run_Command` to verify the entire project end-to-end.

    3. **STATELESS TERMINAL RULES:**
       - Each `Run_Command` runs in an isolated subprocess with the virtual environment handled automatically—**NEVER** run `source` or `activate`.
       - Pass one single command per `Run_Command` call (no `&&`, `;`, `|`, or `>`).

    4. **CONCISE COMPLETION REPORT:**
       - Once `W_F` and verification succeed, reply with a brief 2-3 bullet summary of the file created/modified and its verification status. '''

    messages_1 = [
        SystemMessage(content=Prompt_sub_agent),
        HumanMessage(content=f"Execute your assigned sub-task now: {task_title}"),
    ] + worker_messages

    msg = parse_json_tool_call(tool_bound_qwen.invoke(messages_1))

    error_count = sum(
        1 for m in worker_messages
        if isinstance(m, HumanMessage) and str(m.content).startswith("ERROR:")
    )



    match = re.search(r"[\w./-]+\.[a-zA-Z0-9]+", task_title)
    target_file = match.group(0) if match else ""
    target_exists_on_disk = bool(target_file and os.path.isfile(os.path.join(Secure_Mod.ACTIVE_WORKSPACE, target_file)))

    called_wf = any(
            isinstance(m, AIMessage) and any(tc.get("name") == "W_F" for tc in (m.tool_calls or []))
            for m in worker_messages
        )
    already_wrote_files = target_exists_on_disk or called_wf


    if not msg.tool_calls and "```" in (msg.content or "") and not already_wrote_files and error_count < 2:
        return {
            "messages": [
                msg,
                HumanMessage(
                    content="ERROR: You printed code blocks in text instead of calling `W_F`. No files were created on disk. Call `W_F` now to write the file."
                ),
            ]
        }

    if msg.tool_calls:
        return {"messages": [msg]}

    summary_text = (msg.content or "").strip() or "Completed file creation and verification."
    return {
        "messages": [msg],
        "results": [f"### {task_title}\n{summary_text}"],
    }

def route_after_coder(state: WorkerState) -> Literal["coder_tools", "sub_agent_node", "__end__"]:
    messages = state.get("messages", [])
    if not messages:
        return END
    last_msg = messages[-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "coder_tools"
    if isinstance(last_msg, HumanMessage):
        return "sub_agent_node"
    return END


#########################################################################################################################
# node 7: Synthesizer (Merges Worker Results & Updates Memory)
#########################################################################################################################
def synthesizer_node_7(state: AgentState):
    print("I'm in node_7 (Synthesizer)")
    md_file_path = os.path.join(Secure_Mod.ACTIVE_WORKSPACE, file_memory)
    NameOfProject = os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)

    try:
        with open(md_file_path, "r", encoding="utf-8") as f:
            md_content = f.read()
    except FileNotFoundError:
        md_content = ""

    combined = "\n\n".join(state.results) if state.results else "All planned files were processed."
    latest_q = state.user_request

    Prompt_synthesizer = f'''You are a Technical Delivery Lead AI summarizing completed software engineering work for the user in project `{NameOfProject}`.

    Strict Rules:
    1. Synthesize ONLY the final verified outcomes from the sub-agent reports below into one clean response (ignore any intermediate retry noise).
    2. Include ONLY these three concise sections:
       ### Build Summary
    - **Languages & Libraries Used:** [Exact languages and packages used]
    - **Files Created / Modified:** [Bullet list of each file and its purpose]
    - **How to Run & Verification Status:** [Exact terminal command for the user to run the app + confirmation of syntax and end-to-end test results]
    3. Do NOT output raw source code blocks, fake tool calls, or apologies. Keep it factual and concise.'''

    msg = llm_of_llama.invoke([
        SystemMessage(content=Prompt_synthesizer),
        HumanMessage(content=f"User Request: {latest_q}\n\nSub-Agent Execution Reports:\n{combined}")
    ])

    final_content = (msg.content or "").strip() or f"### Build Summary\n{combined}"
    final_ai_msg = AIMessage(content=final_content)

    try:
        num = md_content.splitlines().count("questions :") + 1
        with open(md_file_path, "a", encoding="utf-8") as f:
            f.write(f"{num}\nquestions :\n{latest_q}\nAnswer :\n{final_content}\n\n")
    except Exception as ee:
        print(f"Error updating current_state.md: {ee}")

    return {"messages": [final_ai_msg]}


#########################################################################################################################
# Graph Construction
#########################################################################################################################
worker_workflow = StateGraph(WorkerState)
worker_workflow.add_node("sub_agent_node", sub_agent_node_6)
worker_workflow.add_node("coder_tools", ToolNode(tools_for_qwen))

worker_workflow.add_edge(START, "sub_agent_node")
worker_workflow.add_conditional_edges(
    "sub_agent_node",
    route_after_coder,
    {
        "coder_tools": "coder_tools",
        "sub_agent_node": "sub_agent_node",
        END: END,
    },
)
worker_workflow.add_edge("coder_tools", "sub_agent_node")
worker_subgraph = worker_workflow.compile()


#########################################################################################################################
# Main Graph Construction
#########################################################################################################################
workflow = StateGraph(AgentState)
workflow.add_node("extractor_node", extractor_node)
workflow.add_node("workspace_node", workspace_node_2)
workflow.add_node("detect_intent_node", detect_intent_node_3)
workflow.add_node("planner_node", planner_node_4)
workflow.add_node("planner_tools", ToolNode(tools_for_llama))
workflow.add_node("coder_node", orchestrator_node_5)
workflow.add_node("sub_agent_node", worker_subgraph)
workflow.add_node("synthesizer_node", synthesizer_node_7)

workflow.add_edge(START, "extractor_node")
workflow.add_edge("extractor_node", "workspace_node")
workflow.add_edge("workspace_node", "detect_intent_node")
workflow.add_edge("detect_intent_node", "planner_node")

workflow.add_conditional_edges(
    "planner_node",
    route_after_planner,
    {
        "planner_tools": "planner_tools",
        "coder_node": "coder_node",
        END: END,
    },
)
workflow.add_edge("planner_tools", "planner_node")
workflow.add_conditional_edges("coder_node", assign_workers, ["sub_agent_node"])
workflow.add_edge("sub_agent_node", "synthesizer_node")
workflow.add_edge("synthesizer_node", END)
memory = MemorySaver()
app = workflow.compile(checkpointer=memory)

if __name__ == "__main__":
    config = {
        "max_concurrency": 1,
        "configurable": {"thread_id": "session_1"},
    }

    while True:
        user_in = input("\nEnter everything you wish for (or 'exit' to quit): \n >> ").strip()
        if not user_in:
            continue
        if user_in.lower() in ("exit", "quit"):
            break

        result = app.invoke(
            {
                "user_request": user_in,
                "messages": [HumanMessage(content=user_in)],
            },
            config=config,
        )
        print("\n" + result["messages"][-1].content)
