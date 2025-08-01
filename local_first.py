#!/usr/bin/env python3
"""
Local-First Development Assistant
Routes tasks to local LLMs to minimize Claude Code token usage
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ollama-tool'))
from ollama_client import OllamaClient

class LocalFirstAssistant:
    def __init__(self):
        self.client = OllamaClient()
        self.code_model = "qwen2.5-coder:7b"  # Best for code
        self.general_model = "gemma3:4b"      # Good for general tasks
    
    def generate_code(self, request, save=True):
        """Use local LLM for code generation"""
        prompt = f"Write clean, well-commented code for: {request}"
        
        response = self.client.generate(self.code_model, prompt, stream=False)
        if hasattr(response, 'get'):
            content = response.get('response', '')
        else:
            content = str(response)
        
        if save and content:
            self._save_output(content, request, 'code')
        
        return content
    
    def explain_code(self, code_snippet):
        """Use local LLM for code explanations"""
        prompt = f"Explain this code clearly and concisely:\n\n{code_snippet}"
        
        response = self.client.generate(self.general_model, prompt, stream=False)
        return response.get('response', '')
    
    def create_documentation(self, topic, save=True):
        """Use local LLM for documentation"""
        prompt = f"Create clear, professional documentation for: {topic}"
        
        response = self.client.generate(self.general_model, prompt, stream=False)
        content = response.get('response', '')
        
        if save and content:
            self._save_output(content, topic, 'docs')
        
        return content
    
    def refactor_code(self, code, instructions):
        """Use local LLM for code refactoring"""
        prompt = f"Refactor this code based on these instructions: {instructions}\n\nCode:\n{code}"
        
        response = self.client.generate(self.code_model, prompt, stream=False)
        return response.get('response', '')
    
    def batch_process(self, tasks):
        """Process multiple tasks locally"""
        results = {}
        
        for task_name, task_data in tasks.items():
            task_type = task_data['type']
            prompt = task_data['prompt']
            
            model = self.code_model if task_type == 'code' else self.general_model
            response = self.client.generate(model, prompt, stream=False)
            results[task_name] = response.get('response', '')
        
        return results
    
    def _save_output(self, content, topic, category):
        """Save output to appropriate folder"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        
        folder = os.path.join("ollama-tool", "outputs", category)
        os.makedirs(folder, exist_ok=True)
        
        filename = f"{topic.replace(' ', '_')}_{timestamp}.txt"
        filepath = os.path.join(folder, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"# Topic: {topic}\n")
                f.write(f"# Generated: {datetime.datetime.now()}\n\n")
                f.write(content)
            print(f"Saved: {filepath}")
        except Exception as e:
            print(f"Save error: {e}")

def main():
    if len(sys.argv) < 3:
        print("Local-First Assistant - Minimize Claude Code Token Usage")
        print("\nUsage:")
        print("  python local_first.py code 'create a web scraper'")
        print("  python local_first.py explain 'path/to/file.py'")
        print("  python local_first.py docs 'API documentation for user system'")
        print("  python local_first.py refactor 'path/to/file.py' 'make it more efficient'")
        print("  python local_first.py batch  # Process multiple tasks")
        sys.exit(1)
    
    assistant = LocalFirstAssistant()
    command = sys.argv[1]
    
    if command == 'code':
        request = sys.argv[2]
        result = assistant.generate_code(request)
        print("=== CODE GENERATED ===")
        print(result)
    
    elif command == 'explain':
        file_path = sys.argv[2]
        if os.path.exists(file_path):
            with open(file_path, 'r') as f:
                code = f.read()
            result = assistant.explain_code(code)
        else:
            result = assistant.explain_code(file_path)  # Treat as code snippet
        
        print("=== EXPLANATION ===")
        print(result)
    
    elif command == 'docs':
        topic = sys.argv[2]
        result = assistant.create_documentation(topic)
        print("=== DOCUMENTATION ===")
        print(result)
    
    elif command == 'refactor':
        file_path = sys.argv[2]
        instructions = sys.argv[3] if len(sys.argv) > 3 else "improve code quality"
        
        with open(file_path, 'r') as f:
            code = f.read()
        
        result = assistant.refactor_code(code, instructions)
        print("=== REFACTORED CODE ===")
        print(result)
    
    elif command == 'batch':
        # Example batch processing
        tasks = {
            'function': {'type': 'code', 'prompt': 'Create a function to validate email addresses'},
            'tests': {'type': 'code', 'prompt': 'Write unit tests for email validation'},
            'docs': {'type': 'general', 'prompt': 'Document the email validation function'}
        }
        
        print("Processing batch tasks locally...")
        results = assistant.batch_process(tasks)
        
        for task_name, result in results.items():
            print(f"\n=== {task_name.upper()} ===")
            print(result)

if __name__ == "__main__":
    main()