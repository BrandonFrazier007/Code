#!/usr/bin/env python3
import sys
import requests
import json
import threading
from concurrent.futures import ThreadPoolExecutor
import time

class MultiLLMDispatcher:
    def __init__(self):
        self.models = {
            'code': {'port': 11434, 'model': 'qwen3-coder:30b'},
            'general': {'port': 11434, 'model': 'gemma3:4b'},
            'fast': {'port': 11434, 'model': 'phi3:3.8b'}  # If you have it
        }
    
    def query_model(self, task_type, prompt):
        """Query specific model type"""
        config = self.models.get(task_type, self.models['general'])
        
        data = {
            "model": config['model'],
            "prompt": prompt,
            "stream": False
        }
        
        try:
            response = requests.post(
                f"http://localhost:{config['port']}/api/generate",
                json=data,
                timeout=30
            )
            result = response.json()
            return result.get('response', 'No response')
        except Exception as e:
            return f"Error: {e}"
    
    def parallel_query(self, tasks):
        """Run multiple queries in parallel"""
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = []
            for task_type, prompt in tasks:
                future = executor.submit(self.query_model, task_type, prompt)
                futures.append((task_type, future))
            
            results = {}
            for task_type, future in futures:
                results[task_type] = future.result()
            
            return results

def main():
    if len(sys.argv) < 2:
        print("Usage: python multi_llm.py 'prompt' [task_type]")
        print("Task types: code, general, fast")
        sys.exit(1)
    
    dispatcher = MultiLLMDispatcher()
    prompt = sys.argv[1]
    task_type = sys.argv[2] if len(sys.argv) > 2 else 'general'
    
    if task_type == 'parallel':
        # Example parallel tasks
        tasks = [
            ('code', f"Write Python code: {prompt}"),
            ('general', f"Explain the concept: {prompt}"),
            ('general', f"Provide usage examples: {prompt}")
        ]
        
        print("Running parallel queries...")
        results = dispatcher.parallel_query(tasks)
        
        for task_type, result in results.items():
            print(f"\n=== {task_type.upper()} ===")
            print(result)
    else:
        result = dispatcher.query_model(task_type, prompt)
        print(result)

if __name__ == "__main__":
    main()