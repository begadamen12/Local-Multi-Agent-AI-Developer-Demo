import os
from dotenv import load_dotenv
load_dotenv()
# that's for Workspace folder
File_Name = "Projects"

FileForNotCreate = os.path.join(File_Name, "Just.txt")

if os.path.exists(File_Name) == True :
    if len(os.listdir(File_Name)) > 0 and os.path.exists(FileForNotCreate):
       print(f"The folder is exist and file text , your dir is {os.getcwd()} ")

    elif len(os.listdir(File_Name)) == 0:
        enter_path = os.path.join(File_Name)
        os.chdir(enter_path)
        with open("Just.txt","w")as file:
            file.write("I'M Here")
        os.chdir("../")

        print("Maked Txt file",os.getcwd())
    else:
        # that's for the file is exist but not empty
        enter_path = os.path.join(File_Name)
        os.makedirs(enter_path, exist_ok=True)
        os.chdir(enter_path)
        with open("Just.txt","w")as file:
            file.write("I'M Here")
        os.chdir("../")
        print(f"Created folder called {File_Name}, your dir is {os.getcwd()}")

else :
    # that's for the file is not
    enter_path = os.path.join(File_Name)
    os.makedirs(enter_path, exist_ok=True)
    os.chdir(enter_path)
    with open("Just.txt","w")as file:
        file.write("I'M Here")
    os.chdir("../")
    print(f"Created folder called {File_Name} , your dir is {os.getcwd()}")


# that for Ai Validate
file_memory = "current_state.md"
is_dangerous_command = ["rmdir","del","rm","taskkill","reboot","shutdown","format","../"]
Twisting_tactics = ["cd /"]
AI_border = os.path.abspath(os.getenv("path")) # Dotenv
ACTIVE_WORKSPACE = AI_border


def name_of_workspace(name_dir: str, make_new_file: bool = False):
    global ACTIVE_WORKSPACE

    # Extract a list of actual projects (directories only) and exclude regular files such as Just.txt
    available_projects = [
        d for d in os.listdir(AI_border)
        if os.path.isdir(os.path.join(AI_border, d))
    ]

    if make_new_file:
        Path_Of_New_Project = os.path.abspath(os.path.join(AI_border, name_dir))

        # 1. Security Gateway: Reject paths outside the 'Projects' folder or empty names
        if os.path.commonpath([AI_border, Path_Of_New_Project]) != AI_border or Path_Of_New_Project == AI_border:
            print("Error: Invalid project path. It must be inside the Projects directory.")
            return "Error: Invalid project path. It must be inside the Projects directory."

        if os.path.isdir(Path_Of_New_Project):
            print(f"this Projects already exists ({name_dir}) ;call again with `make_new_file=False` to access it, or choose a different name.\n")
            ACTIVE_WORKSPACE = Path_Of_New_Project
            print("Active workspace set to:", ACTIVE_WORKSPACE)
            return f"this Projects already exists ({name_dir}) ;call again with `make_new_file=False` to access it, or choose a different name."

        max_attempt = 3
        while max_attempt > 0:
            Resp_Clint = input(
                f"The model wants to create a new Project called '{name_dir}'.\n"
                "Press 'y' if you agree, or 'n' if you don't: "
            ).strip().lower()

            if Resp_Clint == "y":
                os.makedirs(Path_Of_New_Project, exist_ok=True)
                ACTIVE_WORKSPACE = Path_Of_New_Project
                print(f"Agreed: Created new project '{name_dir}'")
                return f"Workspace is created and set to '{name_dir}'. You can now work on files inside it."

            elif Resp_Clint == "n":
                max_attempt_n = 3
                while max_attempt_n > 0:
                    Rej_Request = input(f"Select an existing folder name from {available_projects}: ").strip()

                    if Rej_Request in available_projects:
                        ACTIVE_WORKSPACE = os.path.abspath(os.path.join(AI_border, Rej_Request))
                        print(f"Sent existing project '{Rej_Request}' to the model.")
                        return (
                            f"User rejected creating '{name_dir}' and selected existing project '{Rej_Request}'. "
                            f"Workspace is now set to '{Rej_Request}'."
                        )
                    else:
                        max_attempt_n -= 1
                        print(f"Wrong folder name. You have {max_attempt_n} attempts left.")

                # If all three attempts to select an alternative folder are exhausted, the new project is created.
                print(f"Attempts exhausted. Creating the new project as requested by the model... called {name_dir}")
                os.makedirs(Path_Of_New_Project, exist_ok=True)
                ACTIVE_WORKSPACE = Path_Of_New_Project
                return f"Workspace is created and set to '{name_dir}'. You can now work on files inside it."

            else:
                # max_attempt -= 1
                print(f"Wrong input.")

        # If the input 'y' or 'n' is entered incorrectly 3 times, the operation is rejected as a security measure.
        return "Error: User failed to confirm project creation after 3 attempts. Action cancelled."

    else:
        Dir_Worksp = os.path.abspath(os.path.join(AI_border, name_dir))

        if os.path.commonpath([AI_border, Dir_Worksp]) == AI_border and os.path.isdir(Dir_Worksp) and Dir_Worksp != AI_border:
            ACTIVE_WORKSPACE = Dir_Worksp
            print("Active workspace set to:", ACTIVE_WORKSPACE)
            return f"Workspace is set to '{name_dir}'. You can now work on files inside it."
        else:
            max_attempt = 3
            while max_attempt > 0:
                Resp_Clint = input(
                    f"NO Project called '{name_dir}' Do you want make new project.\n"
                    "Press 'y' if you agree, or 'n' if you don't: "
                ).strip().lower()

                if Resp_Clint == "y":
                    os.makedirs(Dir_Worksp, exist_ok=True)
                    ACTIVE_WORKSPACE = Dir_Worksp
                    print(f"Agreed: Created new project '{name_dir}'")
                    return f"Workspace is created and set to '{name_dir}'. You can now work on files inside it."

                elif Resp_Clint == "n":
                    max_attempt_n = 3
                    while max_attempt_n > 0:
                        Rej_Request = input(f"Select an existing folder name from {available_projects}: ").strip()

                        if Rej_Request in available_projects:
                            ACTIVE_WORKSPACE = os.path.abspath(os.path.join(AI_border, Rej_Request))
                            print(f"Sent existing project '{Rej_Request}' to the model.")
                            return (
                                f"User rejected creating '{name_dir}' and selected existing project '{Rej_Request}'. "
                                f"Workspace is now set to '{Rej_Request}'."
                            )
                        else:
                            max_attempt_n -= 1
                            print(f"Wrong folder name. You have {max_attempt_n} attempts left.")

                    # If all three attempts to select an alternative folder are exhausted, the new project is created.
                    print(f"Attempts exhausted. Creating the new project as requested by the model... called {name_dir}")
                    os.makedirs(Dir_Worksp, exist_ok=True)
                    ACTIVE_WORKSPACE = Dir_Worksp
                    return f"Workspace is created and set to '{name_dir}'. You can now work on files inside it."
            # return f"Error: Project '{name_dir}' not found. Available projects are: {available_projects}"



def CreMemoryDir():
    global file_memory
    if not os.path.isfile(os.path.join(ACTIVE_WORKSPACE,file_memory)):
       try: # if available_projects not in ["current_state.md"]:
           with open(os.path.join(ACTIVE_WORKSPACE,file_memory) , "r",encoding="utf-8") as rf:
               rf.read()
               print("the file current_state.md is empty")
       except Exception as err :
           print(f"there error{err}")

    else:
        print("the file current_state.md is exists")

def get_safe_path(path_from_model: str ):
    global ACTIVE_WORKSPACE
    # 1. Integrating boundaries with the model request and calculating the final, true path
    full_path = os.path.abspath(os.path.join(ACTIVE_WORKSPACE, path_from_model))
    # 2. Ensure that the final path is indeed located within the Projects folder.
    if os.path.commonpath([ACTIVE_WORKSPACE, full_path]) == ACTIVE_WORKSPACE:
        return full_path  # Allowed; it returns the full path, ready for use.
    else:
        print("you are out of the work spase")
        return None


def iscommand(scan_command: str) -> bool:
    MakeSplit = set(scan_command.lower().split())
    is_risky = bool(MakeSplit & set(is_dangerous_command)) or (".." in scan_command) or (scan_command.strip() in Twisting_tactics)

    if is_risky:
        attempts = 3
        while attempts > 0:
            hh = input(
                f"The model wants to run a risky command: '{scan_command}'\n"
                "Press 'y' to allow, or 'n' to reject: "
            ).strip().lower()

            if hh == "y":
                print("Command approved by user.")
                return True
            elif hh == "n":
                print("Command rejected by user.")
                return False
            else:
                attempts -= 1
                print(f"Wrong input. {attempts} attempts left.")

        return False

    return True
