import os
import sys
import argparse
from datetime import datetime, timezone
from typing import Dict, List, Optional

# Token estimation heuristics: ~4 characters per token if tiktoken is unavailable
try:
    import tiktoken
    _TIKTOKEN_AVAILABLE = True
except ImportError:
    _TIKTOKEN_AVAILABLE = False

MEMORY_FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "docs",
    "memory",
    "TOKEN_USAGE.md"
)

# Standard estimated pricing per 1M tokens (Input / Output in USD)
MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "gemini-3.6-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "claude-3.5-sonnet": {"input": 3.00, "output": 15.00},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "default": {"input": 0.10, "output": 0.40},
}


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """Counts or estimates token count for a text string."""
    if not text:
        return 0
    if _TIKTOKEN_AVAILABLE:
        try:
            encoding = tiktoken.get_encoding(encoding_name)
            return len(encoding.encode(text))
        except Exception:
            pass
    # Fallback heuristic: 1 token ~ 4 characters
    return max(1, len(text) // 4)


def calculate_cost(input_tokens: int, output_tokens: int, model: str) -> float:
    """Calculates total estimated cost in USD for given input/output token counts and model."""
    model_key = model.lower().strip()
    pricing = MODEL_PRICING.get(model_key, MODEL_PRICING["default"])
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    return round(input_cost + output_cost, 6)


def record_token_usage(
    category: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    description: str,
    file_path: str = MEMORY_FILE_PATH
) -> Dict:
    """Appends a new token usage record to the markdown log file."""
    total_tokens = prompt_tokens + completion_tokens
    cost = calculate_cost(prompt_tokens, completion_tokens, model)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    if not os.path.exists(file_path):
        init_token_usage_file(file_path)

    log_entry = (
        f"| {timestamp} | `{category}` | `{model}` | {prompt_tokens:,} | "
        f"{completion_tokens:,} | {total_tokens:,} | ${cost:.6f} | {description} |\n"
    )

    with open(file_path, "a", encoding="utf-8") as f:
        f.write(log_entry)

    return {
        "timestamp": timestamp,
        "category": category,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": cost,
        "description": description
    }


def init_token_usage_file(file_path: str = MEMORY_FILE_PATH):
    """Initializes the TOKEN_USAGE.md file header structure."""
    header = (
        "# TOKEN_USAGE.md\n\n"
        "Project token usage log categorized by task category and model.\n\n"
        "## 📊 Token Usage Ledger\n\n"
        "| Date & Time | Category | Model | Prompt Tokens | Completion Tokens | Total Tokens | Est. Cost (USD) | Description |\n"
        "|---|---|---|---|---|---|---|---|\n"
    )
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(header)


def count_file_tokens(target_path: str) -> int:
    """Counts total tokens for a single file or recursively for all text files in a directory."""
    if os.path.isfile(target_path):
        try:
            with open(target_path, "r", encoding="utf-8", errors="ignore") as f:
                return count_tokens(f.read())
        except Exception:
            return 0
    total = 0
    if os.path.isdir(target_path):
        for root, _, files in os.walk(target_path):
            for file in files:
                if file.endswith((".py", ".html", ".js", ".css", ".md", ".json", ".yaml", ".yml", ".toml")):
                    full_p = os.path.join(root, file)
                    total += count_file_tokens(full_p)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Trilho Token Counter & Logger")
    parser.add_argument("--category", type=str, default="General Development", help="Task category")
    parser.add_argument("--model", type=str, default="Gemini 3.6 Flash (High)", help="Model used")
    parser.add_argument("--prompt-tokens", type=int, default=0, help="Prompt tokens count")
    parser.add_argument("--completion-tokens", type=int, default=0, help="Completion tokens count")
    parser.add_argument("--description", type=str, default="Task execution", help="Description of task")
    parser.add_argument("--count-path", type=str, default=None, help="Count tokens in a file/directory path")

    args = parser.parse_args()

    if args.count_path:
        tokens = count_file_tokens(args.count_path)
        print(f"Total estimated tokens in '{args.count_path}': {tokens:,}")
    else:
        rec = record_token_usage(
            category=args.category,
            model=args.model,
            prompt_tokens=args.prompt_tokens,
            completion_tokens=args.completion_tokens,
            description=args.description
        )
        print(f"Recorded token usage: {rec['total_tokens']:,} tokens (${rec['cost_usd']:.6f}) under category '{rec['category']}' using model '{rec['model']}'.")
