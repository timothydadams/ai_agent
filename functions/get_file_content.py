import os
from config import TRUNCATE_CHAR_COUNT
from google.genai import types

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description=f"Reads and returns the first {TRUNCATE_CHAR_COUNT} characters of the content from a specified file within the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The path to the file whose content should be read, relative to the working directory.",
            ),
        },
        required=["file_path"]
    ),
)

def get_file_content(working_dir, file_path):
    absolute_working_dir = os.path.abspath(working_dir)
    absolute_file_path = os.path.abspath(os.path.join(working_dir,file_path))

    if not absolute_file_path.startswith(absolute_working_dir):
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    if not os.path.isfile(absolute_file_path):
        return f'Error: File not found or is not a regular file: "{file_path}"'
    
    try:
        with open(absolute_file_path, "r") as f:
            content = f.read(TRUNCATE_CHAR_COUNT)
            if os.path.getsize(absolute_file_path) > TRUNCATE_CHAR_COUNT:
                content += (
                    f'[...File "{file_path}" truncated at {TRUNCATE_CHAR_COUNT} characters]'
                )
        return content
    except Exception as e:
        return f'Error reading file "{file_path}": {e}'