"""AI engine for generating commit messages using OpenAI or Google Gemini API."""

import os
import json
from typing import List, Optional, Dict, Literal
from openai import OpenAI
import google.generativeai as genai
from dotenv import load_dotenv

from squeezer.git_utils import GitCommit, get_commits_summary

# Load environment variables
load_dotenv()

# Type alias for AI provider
AIProvider = Literal["openai", "gemini"]


class CommitGroup:
    """Represents a group of related commits."""

    def __init__(
        self,
        commits: List[GitCommit],
        category: str,
        description: str,
        suggested_message: str = "",
    ) -> None:
        self.commits = commits
        self.category = category  # e.g., "feat", "fix", "refactor"
        self.description = description  # Brief description of the group
        self.suggested_message = suggested_message

    def __repr__(self) -> str:
        return f"CommitGroup(category={self.category}, commits={len(self.commits)})"

    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            "category": self.category,
            "description": self.description,
            "commit_shas": [c.short_sha for c in self.commits],
            "commit_count": len(self.commits),
            "suggested_message": self.suggested_message,
        }


class AIEngine:
    """Handles AI-powered commit message generation."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o",
        temperature: float = 0.7,
        provider: Optional[AIProvider] = None,
    ) -> None:
        """
        Initialize the AI engine.

        Args:
            api_key: API key. If None, reads from environment variable based on provider.
            model: Model to use for generation (default: gpt-4o for OpenAI, gemini-1.5-flash for Gemini).
            temperature: Temperature for generation (0.0 to 1.0).
            provider: AI provider to use ("openai" or "gemini"). If None, auto-detects from environment.
        """
        # Auto-detect provider if not specified
        if provider is None:
            provider = self._detect_provider()

        self.provider = provider
        self.temperature = temperature

        # Initialize based on provider
        if self.provider == "openai":
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
            if not self.api_key:
                raise ValueError(
                    "OpenAI API key not found. Please set OPENAI_API_KEY environment variable."
                )
            self.client = OpenAI(api_key=self.api_key)
            self.model = model

        elif self.provider == "gemini":
            self.api_key = api_key or os.getenv("GEMINI_API_KEY")
            if not self.api_key:
                raise ValueError(
                    "Gemini API key not found. Please set GEMINI_API_KEY environment variable."
                )
            genai.configure(api_key=self.api_key)
            # Use gemini-1.5-flash as default if gpt model name is provided
            if model.startswith("gpt"):
                self.model = "gemini-1.5-flash"
            else:
                self.model = model
            self.client = genai.GenerativeModel(self.model)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def _detect_provider(self) -> AIProvider:
        """
        Auto-detect which AI provider to use based on available API keys.

        Priority:
        1. AI_PROVIDER environment variable
        2. OPENAI_API_KEY if available
        3. GEMINI_API_KEY if available
        4. Default to openai

        Returns:
            AIProvider: The detected provider.
        """
        env_provider = os.getenv("AI_PROVIDER", "").lower()
        if env_provider in ["openai", "gemini"]:
            return env_provider  # type: ignore

        # Check for available API keys
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        elif os.getenv("GEMINI_API_KEY"):
            return "gemini"

        # Default to openai
        return "openai"

    def generate_commit_message(
        self,
        commits: List[GitCommit],
        custom_instructions: Optional[str] = None,
    ) -> str:
        """
        Generate a commit message based on the provided commits.

        Args:
            commits: List of GitCommit objects to analyze.
            custom_instructions: Optional custom instructions for message generation.

        Returns:
            str: Generated commit message.
        """
        if not commits:
            raise ValueError("No commits provided for message generation")

        # Create commit summary
        commits_summary = get_commits_summary(commits)

        # Build prompt
        system_prompt = self._build_system_prompt(custom_instructions)
        user_prompt = self._build_user_prompt(commits_summary, len(commits))

        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=self.temperature,
                    max_tokens=500,
                )
                message = response.choices[0].message.content

            elif self.provider == "gemini":
                # Gemini uses a single prompt combining system and user
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                response = self.client.generate_content(
                    full_prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=self.temperature,
                        max_output_tokens=500,
                    ),
                )
                message = response.text

            if not message:
                raise ValueError("Empty response from AI")

            return message.strip()

        except Exception as e:
            raise RuntimeError(f"Failed to generate commit message: {str(e)}")

    def _build_system_prompt(self, custom_instructions: Optional[str] = None) -> str:
        """Build the system prompt for the AI."""
        base_prompt = """You are an expert at writing clear, concise, and informative git commit messages.
Your task is to analyze the provided commit history and generate a single, well-crafted commit message
that summarizes all the changes.

Follow these guidelines:
1. Use conventional commit format (feat:, fix:, refactor:, docs:, etc.)
2. Keep the first line under 72 characters
3. Provide a clear, actionable summary
4. If needed, add a detailed body explaining the changes
5. Focus on WHAT changed and WHY, not HOW
6. Use present tense ("add feature" not "added feature")
"""

        if custom_instructions:
            base_prompt += f"\n\nAdditional instructions:\n{custom_instructions}"

        return base_prompt

    def _build_user_prompt(self, commits_summary: str, num_commits: int) -> str:
        """Build the user prompt with commit information."""
        return f"""Please analyze the following {num_commits} commit(s) and generate a single,
comprehensive commit message that best represents all the changes:

{commits_summary}

Generate a commit message that follows best practices and accurately summarizes these changes."""

    def group_commits_by_context(
        self, commits: List[GitCommit]
    ) -> List[CommitGroup]:
        """
        Group commits by their context/purpose using AI.

        Args:
            commits: List of GitCommit objects to group.

        Returns:
            List[CommitGroup]: List of commit groups with similar context.
        """
        if not commits:
            return []

        if len(commits) == 1:
            # Single commit doesn't need grouping
            return [
                CommitGroup(
                    commits=commits,
                    category="single",
                    description="Single commit",
                    suggested_message=commits[0].message,
                )
            ]

        # Warning for large number of commits
        if len(commits) > 50:
            print(f"\n⚠ Warning: You have {len(commits)} commits. This may take a while and use more API tokens.")
            print("Consider using --base to specify a more recent branch point.\n")

        # Create commit summary
        commits_summary = get_commits_summary(commits)

        # Build prompt for grouping
        system_prompt = """You are an expert at analyzing git commit histories and grouping related commits together.
Your task is to analyze a list of commits and group them by their context, purpose, or feature area.

Guidelines for grouping:
1. Group commits that work on the same feature or bug fix
2. Group commits with similar purposes (e.g., all refactoring, all documentation)
3. Keep groups focused and coherent
4. Each group should have 1-5 commits ideally
5. Use conventional commit categories: feat, fix, refactor, docs, test, chore, style, perf

Return your analysis as a JSON array where each group has:
- "category": the conventional commit type (feat/fix/refactor/etc)
- "description": brief description of what this group accomplishes
- "commit_indices": array of commit indices (0-based) that belong to this group
- "suggested_message": a suggested commit message for this group (following conventional commits format)"""

        user_prompt = f"""Analyze these {len(commits)} commits and group them by context:

{commits_summary}

Return a JSON object with a "groups" array. Each group must include all fields: category, description, commit_indices, and suggested_message.
Example format:
{{
  "groups": [
    {{
      "category": "feat",
      "description": "Add user authentication",
      "commit_indices": [0, 1, 2],
      "suggested_message": "feat: implement user authentication system\\n\\nAdd login/logout functionality with JWT tokens\\nImplement password hashing and validation\\nAdd user session management"
    }},
    {{
      "category": "fix",
      "description": "Fix database connection issues",
      "commit_indices": [3, 4],
      "suggested_message": "fix: resolve database connection pool exhaustion\\n\\nIncrease connection pool size\\nAdd connection timeout handling"
    }}
  ]
}}"""

        try:
            # Adjust max_tokens based on number of commits
            max_tokens = min(4000, 2000 + len(commits) * 10)

            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.3,  # Lower temperature for more consistent grouping
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content

            elif self.provider == "gemini":
                # Gemini uses a single prompt combining system and user
                full_prompt = f"{system_prompt}\n\n{user_prompt}"
                response = self.client.generate_content(
                    full_prompt,
                    generation_config=genai.types.GenerationConfig(
                        temperature=0.3,
                        max_output_tokens=max_tokens,
                        response_mime_type="application/json",
                    ),
                )
                content = response.text

            if not content:
                raise ValueError("Empty response from AI")

            # Parse JSON response
            result = json.loads(content)

            # Handle both array and object with 'groups' key
            if isinstance(result, dict) and "groups" in result:
                groups_data = result["groups"]
            elif isinstance(result, list):
                groups_data = result
            else:
                # Debug: print the actual response
                print(f"\n⚠ Debug: Unexpected AI response format")
                print(f"Response keys: {result.keys() if isinstance(result, dict) else 'not a dict'}")
                print(f"Response type: {type(result)}")
                raise ValueError(
                    f"Unexpected response format from AI. Expected 'groups' key in response, "
                    f"but got: {list(result.keys()) if isinstance(result, dict) else type(result)}"
                )

            # Validate groups_data is a list
            if not isinstance(groups_data, list):
                raise ValueError(f"groups_data should be a list, got {type(groups_data)}")

            # Create CommitGroup objects
            commit_groups = []
            for i, group_data in enumerate(groups_data):
                try:
                    # Validate required fields
                    if not all(k in group_data for k in ["category", "description", "commit_indices", "suggested_message"]):
                        print(f"⚠ Warning: Group {i} missing required fields, skipping")
                        continue

                    # Validate commit indices
                    if not isinstance(group_data["commit_indices"], list):
                        print(f"⚠ Warning: Group {i} has invalid commit_indices, skipping")
                        continue

                    # Filter out invalid indices
                    valid_indices = [idx for idx in group_data["commit_indices"]
                                   if isinstance(idx, int) and 0 <= idx < len(commits)]

                    if not valid_indices:
                        print(f"⚠ Warning: Group {i} has no valid commit indices, skipping")
                        continue

                    group_commits = [commits[idx] for idx in valid_indices]

                    commit_group = CommitGroup(
                        commits=group_commits,
                        category=group_data["category"],
                        description=group_data["description"],
                        suggested_message=group_data["suggested_message"],
                    )
                    commit_groups.append(commit_group)
                except Exception as e:
                    print(f"⚠ Warning: Failed to process group {i}: {str(e)}")
                    continue

            # Validate that all commits are assigned to a group
            assigned_indices = set()
            for group_data in groups_data:
                if "commit_indices" in group_data and isinstance(group_data["commit_indices"], list):
                    assigned_indices.update(
                        idx for idx in group_data["commit_indices"]
                        if isinstance(idx, int) and 0 <= idx < len(commits)
                    )

            if len(assigned_indices) != len(commits):
                # Some commits were not assigned, create a fallback group
                unassigned = [
                    i for i in range(len(commits)) if i not in assigned_indices
                ]
                if unassigned:
                    print(f"\n⚠ Note: {len(unassigned)} commits were not grouped by AI, adding to miscellaneous group")
                    commit_groups.append(
                        CommitGroup(
                            commits=[commits[i] for i in unassigned],
                            category="chore",
                            description="Miscellaneous changes",
                            suggested_message="chore: miscellaneous updates",
                        )
                    )

            if not commit_groups:
                raise ValueError("No valid commit groups were created. AI response may be malformed.")

            return commit_groups

        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse AI response as JSON: {str(e)}\n\nResponse content: {content[:500] if content else 'empty'}")
        except KeyError as e:
            raise RuntimeError(f"AI response missing required field: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"Failed to group commits: {str(e)}")


# Module-level convenience function
_default_engine: Optional[AIEngine] = None


def generate_commit_message(
    commits: List[GitCommit],
    custom_instructions: Optional[str] = None,
    model: str = "gpt-4o",
) -> str:
    """
    Generate a commit message using the AI engine.

    This is a convenience function that uses a module-level default engine.

    Args:
        commits: List of GitCommit objects to analyze.
        custom_instructions: Optional custom instructions for message generation.
        model: OpenAI model to use (default: gpt-4o).

    Returns:
        str: Generated commit message.
    """
    global _default_engine

    # Initialize default engine if needed
    if _default_engine is None:
        try:
            _default_engine = AIEngine(model=model)
        except ValueError as e:
            # Re-raise with more helpful message
            raise ValueError(
                f"{str(e)}\n\nPlease create a .env file with your OpenAI API key:\n"
                "OPENAI_API_KEY=your_api_key_here"
            )

    return _default_engine.generate_commit_message(commits, custom_instructions)


def set_default_model(model: str) -> None:
    """
    Set the default model for the AI engine.

    Args:
        model: Name of the OpenAI model to use.
    """
    global _default_engine
    _default_engine = None  # Force re-initialization with new model


def group_commits_by_context(
    commits: List[GitCommit], model: str = "gpt-4o"
) -> List[CommitGroup]:
    """
    Group commits by their context/purpose using AI.

    This is a convenience function that uses a module-level default engine.

    Args:
        commits: List of GitCommit objects to group.
        model: OpenAI model to use (default: gpt-4o).

    Returns:
        List[CommitGroup]: List of commit groups with similar context.
    """
    global _default_engine

    # Initialize default engine if needed
    if _default_engine is None:
        try:
            _default_engine = AIEngine(model=model)
        except ValueError as e:
            raise ValueError(
                f"{str(e)}\n\nPlease create a .env file with your OpenAI API key:\n"
                "OPENAI_API_KEY=your_api_key_here"
            )

    return _default_engine.group_commits_by_context(commits)
