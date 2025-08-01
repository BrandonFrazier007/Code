#!/usr/bin/env python3
import requests
import json
import sys
import argparse
import os

class OllamaClient:
    def __init__(self, host="localhost", port=11434):
        self.base_url = f"http://{host}:{port}"
        self.config_file = "config.json"
    
    def list_models(self):
        """List available models"""
        try:
            response = requests.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            return {"error": f"Failed to connect to Ollama: {e}"}
    
    def generate(self, model, prompt, stream=False):
        """Generate response from model"""
        data = {
            "model": model,
            "prompt": prompt,
            "stream": stream
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                stream=stream
            )
            response.raise_for_status()
            
            if stream:
                for line in response.iter_lines():
                    if line:
                        yield json.loads(line.decode('utf-8'))
            else:
                return response.json()
                
        except requests.RequestException as e:
            return {"error": f"Failed to generate response: {e}"}
    
    def load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {"default_model": "llama2", "last_used_model": None}
    
    def save_config(self, config):
        """Save configuration to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except IOError:
            pass
    
    def select_model_interactive(self):
        """Interactive model selection"""
        models_response = self.list_models()
        if "error" in models_response:
            print(f"Error: {models_response['error']}")
            return None
        
        models = [model['name'] for model in models_response.get("models", [])]
        if not models:
            print("No models available")
            return None
        
        config = self.load_config()
        last_used = config.get("last_used_model")
        
        print("\nAvailable models:")
        for i, model in enumerate(models, 1):
            marker = " (last used)" if model == last_used else ""
            print(f"  {i}. {model}{marker}")
        
        if last_used and last_used in models:
            print(f"\nPress Enter to use last model ({last_used}), or select a number:")
        else:
            print(f"\nSelect a model (1-{len(models)}):")
        
        try:
            choice = input().strip()
            if not choice and last_used and last_used in models:
                return last_used
            
            if choice.isdigit():
                index = int(choice) - 1
                if 0 <= index < len(models):
                    selected_model = models[index]
                    config["last_used_model"] = selected_model
                    self.save_config(config)
                    return selected_model
            
            print("Invalid selection")
            return None
            
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled")
            return None

def main():
    parser = argparse.ArgumentParser(description="Simple Ollama Client")
    parser.add_argument("--model", "-m", help="Model to use (if not provided, will prompt for selection)")
    parser.add_argument("--list", "-l", action="store_true", help="List available models")
    parser.add_argument("--prompt", "-p", help="Prompt to send to model")
    parser.add_argument("--stream", "-s", action="store_true", help="Stream response")
    parser.add_argument("--interactive", "-i", action="store_true", help="Force interactive model selection")
    
    args = parser.parse_args()
    
    client = OllamaClient()
    
    if args.list:
        models = client.list_models()
        if "error" in models:
            print(f"Error: {models['error']}")
            sys.exit(1)
        
        print("Available models:")
        for model in models.get("models", []):
            print(f"  - {model['name']}")
        return
    
    if not args.prompt:
        print("Error: Please provide a prompt with --prompt or -p")
        sys.exit(1)
    
    # Model selection logic
    selected_model = None
    if args.model:
        selected_model = args.model
    elif args.interactive or not args.model:
        selected_model = client.select_model_interactive()
        if not selected_model:
            sys.exit(1)
    
    if not selected_model:
        config = client.load_config()
        selected_model = config.get("last_used_model") or config.get("default_model", "llama2")
    
    print(f"Using model: {selected_model}")
    
    if args.stream:
        for chunk in client.generate(selected_model, args.prompt, stream=True):
            if "response" in chunk:
                print(chunk["response"], end="", flush=True)
            if chunk.get("done", False):
                print()
                break
    else:
        result = client.generate(selected_model, args.prompt)
        if "error" in result:
            print(f"Error: {result['error']}")
            sys.exit(1)
        print(result.get("response", "No response"))

if __name__ == "__main__":
    main()