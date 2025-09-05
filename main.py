import os
import time
import sys
import argparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from system_prompts import system_prompts
from functions.call_functions import available_functions, function_name_mapping

load_dotenv()
gemini_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=gemini_key)
model_name="gemini-2.0-flash-001"

def get_generated_content(messages, delay=2, max_retries=5):
    retry_count = 0
    while retry_count < max_retries:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions],
                    system_instruction=system_prompts
                ),
            )
            #print(response.candidates)
            meta = response.usage_metadata
            return response, meta.prompt_token_count, meta.candidates_token_count
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(delay)
        retry_count += 1
    return "Gemini failed to respond", "N/A", "N/A"

def call_python_function(func, cli_args):
    func.args["working_dir"] = cli_args.work_directory
    if cli_args.verbose:
        print(f"Calling function: {func.name}({func.args})")
    else:
        print(f" - Calling function: {func.name}")

    if func.name not in function_name_mapping:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=func.name,
                    response={"error": f"Unknown function: {func.name}"},
                )
            ],
        )

    try:
        func_ref = function_name_mapping[func.name]
        result = func_ref(**func.args)
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=func.name,
                    response={"result": result},
                )
            ],
        )
    except Exception as e:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=func.name,
                    response={"error": e},
                )
            ],
        )



def main(messages, args):
    iteration_count = 0
    max_iterations = 20

    while iteration_count < max_iterations:
        answer, prompt_tokens, candidate_tokens = get_generated_content(messages)
        if len(answer.candidates) > 0:
            for c in answer.candidates:
                messages.append(c.content)
        
        if not answer.function_calls:
            print(answer.text)
            if args.verbose:
                print(f"Prompt tokens: {prompt_tokens}")
                print(f"Response tokens: {candidate_tokens}")
            break

        if answer.function_calls:
            function_responses = []
            for func in answer.function_calls:
                result = call_python_function(func, args)
                if (not result.parts or not result.parts[0].function_response):
                    raise Exception("empty function call result")
                
                function_responses.append(result.parts[0])
                
                if args.verbose:
                    print(f"-> {result.parts[0].function_response.response}")
                
            if not function_responses:
                raise Exception("no function responses generated, exiting")
            messages.append(types.Content(role="user", parts=function_responses))
            
        iteration_count += 1
                


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI agent to assist with code editing")
    parser.add_argument('user_prompt', type=str, help="text prompt")
    parser.add_argument('-d', '--work_directory', type=str, default='./calculator',help='working directory (optional)')
    parser.add_argument('-v','--verbose', action='store_true', help="Enable verbose output")
    args = parser.parse_args()

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
    
    messages = [
        types.Content(role="user", parts=[types.Part(text=args.user_prompt)]),
    ]

    main(messages, args)


"""
# 2. Add arguments
# Positional argument (required)
parser.add_argument('name', type=str, help='Your name')

# Optional argument with a flag
parser.add_argument('--age', type=int, help='Your age (optional)')

# Optional argument with a default value and short/long flags
parser.add_argument('-g', '--greeting', default='Hello', help='Custom greeting message')

# A boolean switch
parser.add_argument('--verbose', action='store_true', help='Enable verbose output')

# 3. Parse the arguments
args = parser.parse_args()

# 4. Access and use the arguments
print(f"{args.greeting}, {args.name}!")
"""