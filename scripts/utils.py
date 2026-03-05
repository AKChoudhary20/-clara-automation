"""
Shared utilities for Clara Automation Pipeline
Handles LLM API calls, file I/O, and common operations
"""

import os
import json
import logging
import time
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime
import re

from dotenv import load_dotenv
from rich.console import Console
from rich.logging import RichHandler

# Load environment variables
load_dotenv()

# Setup rich console for beautiful output
console = Console()

# Setup logging
logging.basicConfig(
    level=logging.INFO if not os.getenv("DEBUG", "false").lower() == "true" else logging.DEBUG,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(rich_tracebacks=True, console=console)]
)
logger = logging.getLogger("clara_automation")


class LLMClient:
    """
    Universal LLM client supporting multiple free-tier providers
    Automatically falls back to next provider if one fails
    """
    
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "groq").lower()
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0.1"))
        self.max_tokens = int(os.getenv("LLM_MAX_TOKENS", "2000"))
        self.max_retries = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
        self.timeout = int(os.getenv("REQUEST_TIMEOUT", "30"))
        
    def call(self, system_prompt: str, user_prompt: str, response_format: str = "text") -> str:
        """
        Make LLM API call with automatic retry and fallback
        
        Args:
            system_prompt: System instructions for the LLM
            user_prompt: User message/query
            response_format: "text" or "json"
            
        Returns:
            LLM response as string
        """
        providers = [self.provider]
        
        # Add fallback providers
        if self.provider != "groq" and os.getenv("GROQ_API_KEY"):
            providers.append("groq")
        if self.provider != "huggingface" and os.getenv("HUGGINGFACE_TOKEN"):
            providers.append("huggingface")
        if self.provider != "ollama":
            providers.append("ollama")
            
        last_error = None
        
        for provider in providers:
            try:
                logger.info(f"Attempting LLM call with provider: {provider}")
                
                if provider == "groq":
                    return self._call_groq(system_prompt, user_prompt, response_format)
                elif provider == "huggingface":
                    return self._call_huggingface(system_prompt, user_prompt)
                elif provider == "ollama":
                    return self._call_ollama(system_prompt, user_prompt, response_format)
                else:
                    logger.warning(f"Unknown provider: {provider}")
                    continue
                    
            except Exception as e:
                last_error = e
                logger.warning(f"Provider {provider} failed: {e}")
                continue
        
        raise Exception(f"All LLM providers failed. Last error: {last_error}")
    
    def _call_groq(self, system_prompt: str, user_prompt: str, response_format: str) -> str:
        """Call Groq API (recommended, free tier, fast)"""
        try:
            from openai import OpenAI
        except ImportError:
            raise Exception("openai package required for Groq. Install: pip install openai")
        
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise Exception("GROQ_API_KEY not set in environment")
        
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1"
        )
        
        model = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "timeout": self.timeout
        }
        
        # Groq supports JSON mode
        if response_format == "json":
            kwargs["response_format"] = {"type": "json_object"}
        
        response = client.chat.completions.create(**kwargs)
        return response.choices[0].message.content
    
    def _call_huggingface(self, system_prompt: str, user_prompt: str) -> str:
        """Call HuggingFace Inference API (free tier available)"""
        import requests
        
        api_token = os.getenv("HUGGINGFACE_TOKEN")
        if not api_token:
            raise Exception("HUGGINGFACE_TOKEN not set in environment")
        
        model = os.getenv("HF_MODEL", "mistralai/Mixtral-8x7B-Instruct-v0.1")
        
        api_url = f"https://api-inference.huggingface.co/models/{model}"
        headers = {"Authorization": f"Bearer {api_token}"}
        
        # Combine prompts
        full_prompt = f"<s>[INST] {system_prompt}\n\n{user_prompt} [/INST]"
        
        payload = {
            "inputs": full_prompt,
            "parameters": {
                "temperature": self.temperature,
                "max_new_tokens": self.max_tokens,
                "return_full_text": False
            }
        }
        
        response = requests.post(api_url, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        result = response.json()
        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "")
        return str(result)
    
    def _call_ollama(self, system_prompt: str, user_prompt: str, response_format: str) -> str:
        """Call local Ollama instance (fully local, zero cost)"""
        import requests
        
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "llama3")
        
        url = f"{base_url}/api/generate"
        
        # Combine prompts
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        
        payload = {
            "model": model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens
            }
        }
        
        if response_format == "json":
            payload["format"] = "json"
        
        response = requests.post(url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        
        return response.json().get("response", "")


def sanitize_account_id(company_name: str) -> str:
    """
    Convert company name to a valid account ID
    
    Example: "ACME Fire Protection, Inc." -> "acme_fire_protection_inc"
    """
    # Remove special characters, convert to lowercase
    account_id = re.sub(r'[^a-zA-Z0-9\s]', '', company_name.lower())
    # Replace spaces with underscores
    account_id = re.sub(r'\s+', '_', account_id.strip())
    # Remove duplicate underscores
    account_id = re.sub(r'_+', '_', account_id)
    return account_id


def load_json(file_path: str) -> Dict[str, Any]:
    """Load JSON file with error handling"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {file_path}: {e}")
        raise


def save_json(data: Dict[str, Any], file_path: str, indent: int = 2) -> None:
    """Save data to JSON file with proper formatting"""
    # Create directory if it doesn't exist
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    
    logger.info(f"Saved: {file_path}")


def load_text(file_path: str) -> str:
    """Load text file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise


def save_text(content: str, file_path: str) -> None:
    """Save text to file"""
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Saved: {file_path}")


def get_timestamp() -> str:
    """Get ISO 8601 formatted timestamp"""
    return datetime.utcnow().isoformat() + "Z"


def extract_json_from_text(text: str) -> Optional[Dict[str, Any]]:
    """
    Extract JSON from text that might contain markdown code blocks or extra text
    Tries multiple strategies to find valid JSON
    """
    # Strategy 1: Try to parse the whole text as JSON
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Strategy 2: Look for JSON in code blocks
    json_block_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
    matches = re.findall(json_block_pattern, text, re.DOTALL)
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    # Strategy 3: Find first { and last } and try to parse that
    first_brace = text.find('{')
    last_brace = text.rfind('}')
    if first_brace != -1 and last_brace != -1 and first_brace < last_brace:
        try:
            return json.loads(text[first_brace:last_brace + 1])
        except json.JSONDecodeError:
            pass
    
    logger.warning("Could not extract valid JSON from text")
    return None


def validate_business_hours(hours: Dict[str, Any]) -> bool:
    """Validate business hours structure"""
    required_fields = ["timezone", "schedule"]
    
    if not all(field in hours for field in required_fields):
        return False
    
    # Check if schedule has at least one day
    if not isinstance(hours.get("schedule"), dict) or len(hours["schedule"]) == 0:
        return False
    
    return True


def merge_dicts(base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively merge two dictionaries
    Updates override base values, but None values in updates are ignored
    """
    result = base.copy()
    
    for key, value in updates.items():
        if value is None:
            continue
            
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    
    return result


class ProgressTracker:
    """Simple progress tracker for batch operations"""
    
    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.current = 0
        self.description = description
        self.start_time = time.time()
        
    def update(self, increment: int = 1):
        self.current += increment
        elapsed = time.time() - self.start_time
        rate = self.current / elapsed if elapsed > 0 else 0
        
        console.print(
            f"[cyan]{self.description}:[/cyan] "
            f"{self.current}/{self.total} "
            f"({self.current/self.total*100:.1f}%) "
            f"[dim]{rate:.2f} items/sec[/dim]"
        )
    
    def finish(self):
        elapsed = time.time() - self.start_time
        console.print(
            f"[green]✓ {self.description} complete![/green] "
            f"{self.total} items in {elapsed:.2f}s"
        )


# Initialize global LLM client
llm_client = LLMClient()


if __name__ == "__main__":
    # Test LLM connection
    console.print("[bold]Testing LLM Connection...[/bold]")
    
    try:
        response = llm_client.call(
            system_prompt="You are a helpful assistant. Respond with a brief greeting.",
            user_prompt="Say hello and confirm you're working."
        )
        console.print(f"[green]✓ LLM Response:[/green] {response}")
    except Exception as e:
        console.print(f"[red]✗ LLM Test Failed:[/red] {e}")
