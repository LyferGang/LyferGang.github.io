#!/usr/bin/env python3
"""
BotWave Automation Controller - Interactive CLI for AI Bot Management
Created with Claude Code for efficient API usage

Usage:
    python botwave.py status     # Check system health
    python botwave.py chat       # Start chat with AI
    python botwave.py agent      # Start autonomous agent
    python botwave.py deploy     # Deploy to production
"""

import argparse
import json
import os
import subprocess
import sys
import time
from typing import Optional

# Configuration - Load from environment variables
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

class BotWave:
    def __init__(self):
        self.colors = {
            'green': '\033[92m',
            'blue': '\033[94m',
            'yellow': '\033[93m',
            'red': '\033[91m',
            'reset': '\033[0m'
        }

    def log(self, msg: str, level: str = "info"):
        colors = {'info': 'blue', 'success': 'green', 'warn': 'yellow', 'error': 'red'}
        color = self.colors.get(colors.get(level, 'blue'), '')
        print(f"{color}{msg}{self.colors['reset']}")

    def run_command(self, cmd: list) -> tuple:
        """Run shell command and return (success, output)"""
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)

    def check_health(self):
        """Check all AI services"""
        print(f"\n{self.colors['blue']}{'='*50}")
        print("     🤖 BOTWAVE SYSTEM HEALTH")
        print(f"{'='*50}{self.colors['reset']}\n")

        # Docker
        success, out = self.run_command(["docker", "ps", "--filter", "name=claude", "--format", "{{.Names}}"])
        if success and "claude" in out:
            self.log("🐳 Docker MCP: Running", "success")
        else:
            self.log("🐳 Docker MCP: Stopped", "error")

        # Ollama
        success, out = self.run_command(["curl", "-s", f"{OLLAMA_HOST}/api/tags"])
        if success:
            try:
                models = json.loads(out).get('models', [])
                self.log(f"🦙 Ollama: Running ({len(models)} models)", "success")
                for m in models[:3]:
                    print(f"   - {m['name']}")
            except:
                self.log("🦙 Ollama: Error parsing", "error")
        else:
            self.log("🦙 Ollama: Not running", "warn")

        # GROQ
        success, out = self.run_command([
            "curl", "-s", "https://api.groq.com/openai/v1/models",
            "-H", f"Authorization: Bearer {GROQ_API_KEY}"
        ])
        if success and "llama" in out:
            self.log("🔥 GROQ API: Connected", "success")
        else:
            self.log("🔥 GROQ API: Failed", "error")

        print(f"\n{self.colors['blue']}{'='*50}\n")

    def chat_groq(self, prompt: str, model: str = "llama-3.3-70b-versatile"):
        """Chat with GROQ API using curl"""
        import json
        success, out = self.run_command([
            "curl", "-s", "https://api.groq.com/openai/v1/chat/completions",
            "-H", f"Authorization: Bearer {GROQ_API_KEY}",
            "-H", "Content-Type: application/json",
            "-d", json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
                "max_tokens": 100
            })
        ])
        if success:
            try:
                result = json.loads(out)
                if 'choices' in result:
                    print(f"\n{self.colors['green']}{result['choices'][0]['message']['content']}{self.colors['reset']}\n")
                else:
                    self.log(f"Error: {result}", "error")
            except:
                self.log(f"Parse error: {out[:200]}", "error")
        else:
            self.log(f"Request failed: {out}", "error")

    def chat_ollama(self, prompt: str, model: str = "llama3.2:3b"):
        """Chat with local Ollama using curl"""
        import json
        success, out = self.run_command([
            "curl", "-s", f"{OLLAMA_HOST}/api/generate",
            "-d", json.dumps({"model": model, "prompt": prompt, "stream": False})
        ])
        if success:
            try:
                result = json.loads(out)
                print(f"\n{self.colors['green']}{result.get('response', 'No response')}{self.colors['reset']}\n")
            except:
                self.log(f"Parse error", "error")
        else:
            self.log(f"Request failed", "error")

    def deploy_openclaw(self, agent_name: str):
        """Deploy an agent via OpenClaw"""
        self.log(f"Deploying agent: {agent_name}", "info")
        # This would trigger the agent to start working
        self.run_command(["bash", "-c", f"echo 'Deploying {agent_name} via OpenClaw gateway'"])

    def interactive(self):
        """Interactive chat mode"""
        print(f"\n{self.colors['green']}🤖 BotWave Interactive Mode{self.colors['reset']}")
        print("Type 'exit' to quit, 'ollama' to switch to local, 'groq' for cloud\n")

        provider = "groq"
        while True:
            try:
                prompt = input(f"{'[GROQ] ' if provider == 'groq' else '[OLLAMA] '}> ")
                if prompt.lower() in ['exit', 'quit']:
                    break
                elif prompt.lower() == 'ollama':
                    provider = 'ollama'
                    print("Switched to local Ollama (free)")
                    continue
                elif prompt.lower() == 'groq':
                    provider = 'groq'
                    print("Switched to GROQ (fast)")
                    continue

                if provider == "groq":
                    self.chat_groq(prompt)
                else:
                    self.chat_ollama(prompt)
            except KeyboardInterrupt:
                break


def main():
    parser = argparse.ArgumentParser(description="BotWave Automation Controller")
    parser.add_argument('command', nargs='?', default='status', help='Command to run')
    parser.add_argument('--model', default='llama-3.3-70b-versatile', help='Model to use')
    parser.add_argument('--prompt', help='Prompt to send')

    args = parser.parse_args()
    bot = BotWave()

    if args.command == 'status':
        bot.check_health()
    elif args.command == 'chat':
        if args.prompt:
            bot.chat_groq(args.prompt, args.model)
        else:
            bot.interactive()
    elif args.command == 'agent':
        bot.deploy_openclaw(args.prompt or "default")
    elif args.command == 'test-groq':
        bot.chat_groq("Say hello in 3 words", args.model)
    elif args.command == 'test-ollama':
        bot.chat_ollama("Say hello in 3 words")
    else:
        print(f"Unknown command: {args.command}")
        sys.exit(1)


if __name__ == "__main__":
    main()