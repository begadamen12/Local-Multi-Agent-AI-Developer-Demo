import Secure_Mod
from langchain_core.tools import tool
import os
from Secure_Mod import iscommand , file_memory ,get_safe_path
from ddgs import DDGS
import subprocess
import shlex

# tools
# this for show the folders and files
@tool
def list_files(list_order: str = ".") -> str:
    """List all files and folders inside the active project workspace.

    Args:
        list_order: Relative folder path inside the project. Always pass "." to list the root of the active project workspace.
    """
    Valid = get_safe_path(list_order)

    if Valid is not None:
        if os.path.isdir(Valid):
            items = os.listdir(Valid)
            if len(items) == 0:
                print("this folder is empty")
                return "this folder is empty"
            else:
                print(str(items))
                return str(items)
        else:
            print("this path not exist")
            return "Error: Directory does not exist. Pass '.' to list the project root."
    else:
        print("get out")
        return "Error: Access denied. Path is outside the workspace."

# this for show the content of files
@tool
def R_F(file_name:str):
    """ usage this function if you need to read a file """
    print(f"\n[LIVE ACTION] 📖 Reading file...: {file_name}", flush=True)
    check_dir = get_safe_path(file_name)
    if check_dir is not None:
        if os.path.isfile(check_dir) == True:
            try:
                print(f"tring open file... ({file_name})")
                with open(check_dir,"r") as rf:
                    data = rf.read()
                    if len(data) <=8000:
                        print(data)
                        return data
                    else:
                        print(f"this file ({file_name}) has alot of words")
                        sl = slice(0,8000)
                        print(data[sl])
                        return data[sl] + "\n\n[Truncated: Showing only the first 8,000 characters because this file is too large.]"

            except UnicodeDecodeError as err:
                print("This file not Text form")
                return "Error: This file is binary or non-text and cannot be read directly. Write and run a short Python script in the terminal to inspect its contents."
        else:
            print("this file not exist")
            return "Error: File not found. Verify the exact filename and path using list_files and try again."
    else:
        return "Error: Access denied. The requested path is outside the allowed project workspace."

@tool
def W_F(filename: str, input_model: str):
    """Create a new file or completely overwrite an existing file inside the active project workspace.

    Args:
        filename: Relative path to the file inside the active project (e.g., 'main.py' or 'src/app.py'). Do not include the project folder name or full system paths.
        input_model: The complete text or code to write into the file. Warning: This overwrites the entire file, so always pass the full file content, never partial snippets.
    """
    print(f"\n[LIVE ACTION] ✍️ Writing the file...: {filename} \n the model writing : {input_model}", flush=True)
    check_dir = get_safe_path(filename)

    if check_dir is None:
        return "Error: Access denied. The requested path is outside the allowed project workspace."

    protected_file = os.path.abspath(os.path.join(Secure_Mod.ACTIVE_WORKSPACE, file_memory))
    if check_dir == protected_file:
        return f"Error: Access denied. You cannot overwrite '{file_memory}' directly."

    try:
        os.makedirs(os.path.dirname(check_dir), exist_ok=True)
        print(f"Writing file... ({filename})")
        with open(check_dir, "w", encoding="utf-8") as rf:
            rf.write(input_model)
        return f"Successfully wrote '{filename}'."
    except IsADirectoryError as err:
        return f"Error writing to '{filename}': {err}"
    except Exception as err:
        return f"Error writing to '{filename}': {err}"


@tool
def D_F(file_name: str):
    """Permanently delete a single file inside the active project workspace.

    Args:
        file_name: Relative path to the file inside the active project (e.g., 'old_test.py' or 'src/temp.py'). Do not include the project folder name, full system paths, or directory names—this tool only deletes individual files, not folders.
    """
    print(f"\n[LIVE ACTION] 🗑️ Deleting file...: {file_name}", flush=True)
    check_dir = get_safe_path(file_name)

    if check_dir is None:
        return "Error: Access denied. The requested path is outside the allowed project workspace."

    protected_file = os.path.abspath(os.path.join(Secure_Mod.ACTIVE_WORKSPACE, file_memory))
    if check_dir == protected_file:
        print(f"You can't remove {file_memory}")
        return f"Error: Access denied. You cannot delete '{file_memory}'."

    if os.path.isfile(check_dir):
        attempts = 3
        while attempts > 0:
            Requ_clin = input(
                f"\nThe model wants to delete '{file_name}' from project '{os.path.basename(Secure_Mod.ACTIVE_WORKSPACE)}'.\n"
                "Press 'y' if you agree, or 'n' if you don't: "
            ).strip().lower()

            if Requ_clin == "y":
                try:
                    print(f"Deleting file... ({file_name})")
                    os.remove(check_dir)
                    print("Successfully deleted")
                    return f"Successfully deleted '{file_name}'."
                except Exception as err:
                    print(f"Error: {err}")
                    return f"Error deleting '{file_name}': {err}"
            elif Requ_clin == "n":
                print("Deletion refused by user.")
                return "The client refused the deletion; do not delete this file."
            else:
                attempts -= 1
                print(f"Wrong input. {attempts} attempts left, please enter 'y' or 'n'.")

        return "The client refused the deletion after 3 attempts."
    else:
        print(f"File '{file_name}' does not exist.")
        return f"Error: File '{file_name}' does not exist."

# this tool for commands line execute
@tool
def Run_Command(Com_Line:str):
    """Execute a single terminal command inside the active project workspace directory.

        Args:
            Com_Line: A single command string to run (e.g., 'python3 main.py' or 'pytest tests/'). Rules:
                - Pass only ONE command per call; shell operators like '&&', ';', '|', or '>' are not supported.
                - Use relative paths inside the active project.
                - Do not run interactive commands (such as bare 'python' without a script) or infinite servers.
        """
    print(f"\n[LIVE ACTION] 💻 Executing terminal command : {Com_Line}", flush=True)
    examination = iscommand(Com_Line)
    print(type(examination))
    if examination == True :
        try:
            spi_comm = shlex.split(Com_Line)
            if not spi_comm:
                print("Error: Empty command.")
                return f"Error: Empty command {spi_comm}"
            res = subprocess.run(spi_comm,cwd=Secure_Mod.ACTIVE_WORKSPACE ,capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL,check=True)
            output = res.stdout[:3000]
            print(output)
            return output if output.strip() else "Command executed successfully (exit code 0, no stdout output)."

        except FileNotFoundError:
            print("The executable itself was not found.")
            return "The executable itself was not found."
        except subprocess.CalledProcessError as e:
            print(f"Command failed with exit code {e.returncode}")
            print(f"Error message: {e.stderr.strip()}")
            return f"Error message: {e.stderr.strip()}"
        except subprocess.TimeoutExpired:
            print("Command took too long and was terminated.")
            return "Command took too long and was terminated."
        except ValueError as e:
            print("the command is in complete or not working")
            return f"the command is in complete or not working{e}"
    else:
        print("the model is attempting to use a blocked command")
        return "you're attempting to use a blocked command or the command "

#Web searching
@tool
def duckduckgo_search(query: str) -> str:
    """Search the internet using DuckDuckGo to obtain up-to-date information."""
    print("Web searching...")
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        if not results:
            return "No results found."
        return "\n\n".join(
            f"the address: {r['title']}\nLink: {r['href']}\nAbstract: {r['body']}"
            for r in results
        )
    except Exception as e:
            return f"No results found (search returned: {e})."
