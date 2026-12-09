import Secure_Mod
import os
from typing import Annotated , Optional , Literal , TypedDict
from pydantic import BaseModel,Field
from langgraph.graph import add_messages
import operator

class ExtractorOutput(BaseModel):
    name_dir: str = Field(
        description="The exact existing project folder name, or a new project folder name if creating one."
    )
    make_new_file: bool = Field(
        default=False,
        description="Set to True ONLY if the user explicitly wants to create a brand-new project that does not exist yet; otherwise False."
    )


class PlannerOutput(BaseModel):
    intent: Literal["build", "chat" , "none"] = Field(
        description="Classify the user's message: choose 'build' to create, edit, fix, or run code; choose 'chat' ONLY to ask questions or get explanations about the active project; choose 'none' for general, personal, or out-of-scope topics unrelated to the project.")



class SubTask(BaseModel):
    title: str = Field(description="Title of the sub-task")
    instructions: str = Field(description="Detailed instructions for the sub-agent")

class TaskPlan(BaseModel):
    # Set a maximum limit here (e.g., 5 tasks) to prevent the model from over-fragmenting the work
    tasks: list[SubTask] = Field(
        description="List of required sub-tasks",
        max_length=5)

# Shared memory for the entire StateGraph (all fields have safe defaults)
class AgentState(BaseModel):
    user_request: str = Field(default="")
    messages: Annotated[list, add_messages]
    name_dir: str = Field(default="", description="Active project folder name")
    make_new_file: bool = Field(default=False, description="True if creating a new project")
    intent: Literal["build", "chat","none"] = Field(default="chat", description="Routing decision from planner: 'chat' or 'build' or 'None' " )
    retry_count: int = Field(default=0, description="Counter of failed attempts for the current step (starts at 0, max 4)")
    tasks: list[SubTask] = Field(default_factory=list, description="Decomposed coding tasks")
    results: Annotated[list[str], operator.add] = Field(default_factory=list, description="Merged worker reports")



class WorkerState(TypedDict):
    task: SubTask
    messages: Annotated[list, add_messages]
    results: Annotated[list[str], operator.add]
