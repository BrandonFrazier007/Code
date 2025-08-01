#!/usr/bin/env python3
import sys
import os
import re
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ollama-tool'))
from ollama_client import OllamaClient

def detect_file_extension(content):
    """Detect appropriate file extension based on content"""
    content_lower = content.lower()
    if re.search(r'```python|def |import |from .* import', content):
        return '.py'
    elif re.search(r'```javascript|function |const |let |var ', content):
        return '.js'
    elif re.search(r'```html|<html|<div|<body', content):
        return '.html'
    elif re.search(r'```css|{.*}|@media|\.class', content):
        return '.css'
    elif re.search(r'```bash|#!/bin/bash|chmod|sudo', content):
        return '.sh'
    elif re.search(r'```json|".*":\s*[{\[]', content):
        return '.json'
    elif re.search(r'```|<code>|function |class |def ', content):
        return '.txt'  # Generic code
    else:
        return '.txt'

def clean_content(content, extension):
    """Clean content to ensure proper comment formatting for the target language"""
    if extension in ['.txt', '.html', '.json']:
        return content  # These don't need comment cleaning
    
    lines = content.split('\n')
    cleaned_lines = []
    in_code_block = False
    skip_markdown_blocks = False
    
    # Define comment syntax for each language
    comment_syntax = {
        '.py': '#',
        '.js': '//',
        '.css': '/* {} */',
        '.sh': '#'
    }
    
    comment_char = comment_syntax.get(extension, '#')
    
    for line in lines:
        stripped = line.strip()
        
        # Skip empty lines and already commented lines
        if not stripped or stripped.startswith(('#', '//', '/*', '*')):
            cleaned_lines.append(line)
            continue
        
        # Handle markdown code blocks - extract content and skip the markers
        if stripped.startswith('```'):
            if skip_markdown_blocks:  # We're ending a code block
                skip_markdown_blocks = False
                continue
            elif stripped == '```python' or stripped == '```' + extension[1:] or stripped == '```':
                skip_markdown_blocks = True
                continue
        
        # If we're inside a markdown code block, include the content directly
        if skip_markdown_blocks:
            cleaned_lines.append(line)
            continue
            
        # Check if line looks like explanatory text that should be commented
        should_comment = (
            # Lines that start with explanatory words
            re.match(r'^(This|Here|The|Note|Important|Example|Usage)', stripped, re.IGNORECASE) or
            # Lines that end with colons (explanations)
            stripped.endswith(':') or
            # Lines with no code syntax but contain explanatory phrases
            (not re.search(r'[={}();]', stripped) and 
             re.search(r'\b(will|should|can|creates|generates|returns|explains|includes)\b', stripped, re.IGNORECASE)) or
            # Numbered explanations
            re.match(r'^\d+\)', stripped)
        )
        
        # Don't comment lines that look like actual code
        looks_like_code = (
            re.search(r'^(def|function|class|if|for|while|import|from|const|let|var)\b', stripped) or
            re.search(r'[={}();]', stripped) or
            stripped.startswith(('return', 'print', 'console.', '#!/', 'import ', 'from '))
        )
        
        if should_comment and not looks_like_code:
            if extension == '.css':
                cleaned_lines.append(f"/* {stripped} */")
            else:
                cleaned_lines.append(f"{comment_char} {stripped}")
        else:
            cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)

def save_output(content, save_option, prompt):
    """Save output to file"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outputs_dir = os.path.join("ollama-tool", "outputs")
    
    if save_option == "auto":
        extension = detect_file_extension(content)
        filename = f"output_{timestamp}{extension}"
    elif save_option.startswith("."):
        extension = save_option
        filename = f"output_{timestamp}{save_option}"
    else:
        filename = save_option if '.' in save_option else f"{save_option}.txt"
        extension = '.' + filename.split('.')[-1] if '.' in filename else '.txt'
    
    filepath = os.path.join(outputs_dir, filename)
    
    # Clean content to fix improper comments
    cleaned_content = clean_content(content, extension)
    
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# Prompt: {prompt}\n")
            f.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(cleaned_content)
        
        print(f"\nSaved to: {filepath}")
        return filepath
    except Exception as e:
        print(f"\nError saving file: {e}")
        return None

def main():
    client = OllamaClient()

    # Parse arguments
    save_option = None
    args = sys.argv[1:]

    if "--save" in args:
        save_index = args.index("--save")
        if save_index + 1 < len(args) and not args[save_index + 1].startswith("-"):
            save_option = args[save_index + 1]
            args.pop(save_index + 1)  # Remove save filename
        else:
            save_option = "auto"
        args.pop(save_index)  # Remove --save flag

    if len(args) < 1:
        models_response = client.list_models()
        available_models = []
        if "error" not in models_response:
            available_models = [model['name'] for model in models_response.get("models", [])]
        
        print("Usage: python llm.py 'prompt' [model] [--save [filename]]")
        print("  --save auto    : Auto-detect file type and save")
        print("  --save .py     : Save as Python file")
        print("  --save name.js : Save with custom name")
        if available_models:
            print(f"Available models: {', '.join(available_models)}")
        else:
            print("No models found - make sure Ollama is running")
        sys.exit(1)

    prompt = args[0]

    # Handle model selection
    if len(args) > 1:
        model = args[1]
        
        # Verify model exists
        models_response = client.list_models()
        if "error" not in models_response:
            available_models = [m['name'] for m in models_response.get("models", [])]
            if model not in available_models:
                print(f"Error: Model '{model}' not found.")
                print(f"Available models: {', '.join(available_models)}")
                sys.exit(1)
        
        config = client.load_config()
        config["last_used_model"] = model
        client.save_config(config)
    else:
        config = client.load_config()
        model = config.get("last_used_model")
        
        # If no saved model, use first available
        if not model:
            models_response = client.list_models()
            if "error" not in models_response:
                available_models = [m['name'] for m in models_response.get("models", [])]
                if available_models:
                    model = available_models[0]
                else:
                    print("No models available")
                    sys.exit(1)
            else:
                print("Cannot connect to Ollama")
                sys.exit(1)

    print(f"Using: {model}")

    # Collect output for potential saving
    output_content = ""
    for chunk in client.generate(model, prompt, stream=True):
        if "response" in chunk:
            chunk_text = chunk["response"]
            print(chunk_text, end="", flush=True)
            output_content += chunk_text
        if chunk.get("done", False):
            print()
            break

    # Save output if requested
    if save_option:
        save_output(output_content, save_option, prompt)

if __name__ == "__main__":
    main()