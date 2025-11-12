"""Git utility functions for interacting with git repositories."""

from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional

import git

if TYPE_CHECKING:
    from squeezer.commit_group import CommitGroup


class GitCommit:
    """Represents a git commit with relevant information."""

    def __init__(
        self,
        sha: str,
        message: str,
        author: str,
        date: str,
        short_sha: Optional[str] = None,
    ) -> None:
        self.sha = sha
        self.short_sha = short_sha or sha[:7]
        self.message = message
        self.author = author
        self.date = date

    def __repr__(self) -> str:
        return f"GitCommit(sha={self.short_sha}, message={self.message[:50]}...)"

    def to_dict(self) -> Dict[str, str]:
        """Convert commit to dictionary representation."""
        return {
            "sha": self.sha,
            "short_sha": self.short_sha,
            "message": self.message,
            "author": self.author,
            "date": self.date,
        }


def get_repo(repo_path: Optional[Path] = None) -> git.Repo:
    """
    Get a git.Repo object for the specified path.

    Args:
        repo_path: Path to the git repository. If None, uses current directory.

    Returns:
        git.Repo: The repository object.

    Raises:
        git.InvalidGitRepositoryError: If the path is not a git repository.
    """
    path = str(repo_path) if repo_path else "."
    return git.Repo(path, search_parent_directories=True)


def get_current_branch(repo_path: Optional[Path] = None) -> str:
    """
    Get the name of the current branch.

    Args:
        repo_path: Path to the git repository.

    Returns:
        str: Name of the current branch.
    """
    repo = get_repo(repo_path)
    return repo.active_branch.name


def get_base_branch(repo_path: Optional[Path] = None) -> str:
    """
    Detect the base branch (main or master).

    Args:
        repo_path: Path to the git repository.

    Returns:
        str: Name of the base branch (main or master).

    Raises:
        ValueError: If neither main nor master branch exists.
    """
    repo = get_repo(repo_path)
    branches = [ref.name for ref in repo.references]

    if "main" in branches:
        return "main"
    elif "master" in branches:
        return "master"
    elif "origin/main" in branches:
        return "origin/main"
    elif "origin/master" in branches:
        return "origin/master"
    else:
        raise ValueError("Could not detect base branch (main or master)")


def get_commits_to_squash(
    base_branch: Optional[str] = None,
    repo_path: Optional[Path] = None,
) -> List[GitCommit]:
    """
    Get list of commits between current branch and base branch.

    Args:
        base_branch: Name of the base branch to compare against.
                     If None, auto-detects main or master.
        repo_path: Path to the git repository.

    Returns:
        List[GitCommit]: List of commits on the current branch.
    """
    repo = get_repo(repo_path)

    if base_branch is None:
        base_branch = get_base_branch(repo_path)

    current_branch = get_current_branch(repo_path)

    if current_branch == base_branch:
        # If we're on the base branch, return empty list
        return []

    # Get commits that are on current branch but not on base branch
    try:
        commits_iter = repo.iter_commits(f"{base_branch}..{current_branch}")
    except git.GitCommandError as e:
        raise ValueError(f"Failed to get commits: {str(e)}")

    commits = []
    for commit in commits_iter:
        git_commit = GitCommit(
            sha=commit.hexsha,
            short_sha=commit.hexsha[:7],
            message=commit.message.strip(),
            author=commit.author.name,
            date=commit.committed_datetime.strftime("%Y-%m-%d %H:%M:%S"),
        )
        commits.append(git_commit)

    # Reverse to show oldest first
    commits.reverse()

    return commits


def get_commit_diff(
    commit_sha: str,
    repo_path: Optional[Path] = None,
) -> str:
    """
    Get the diff for a specific commit.

    Args:
        commit_sha: SHA of the commit.
        repo_path: Path to the git repository.

    Returns:
        str: The diff of the commit.
    """
    repo = get_repo(repo_path)
    commit = repo.commit(commit_sha)

    # Get diff against parent
    if commit.parents:
        parent = commit.parents[0]
        diff = repo.git.diff(parent.hexsha, commit.hexsha)
    else:
        # First commit has no parent
        diff = repo.git.show(commit.hexsha)

    return diff


def get_commits_summary(commits: List[GitCommit]) -> str:
    """
    Generate a summary of commits for AI processing.

    Args:
        commits: List of GitCommit objects.

    Returns:
        str: Formatted summary of commits.
    """
    summary_parts = []

    for commit in commits:
        summary_parts.append(f"Commit: {commit.short_sha}")
        summary_parts.append(f"Author: {commit.author}")
        summary_parts.append(f"Date: {commit.date}")
        summary_parts.append(f"Message: {commit.message}")
        summary_parts.append("")

    return "\n".join(summary_parts)


def squash_commits(
    commits: List[GitCommit],
    commit_message: str,
    base_branch: Optional[str] = None,
    repo_path: Optional[Path] = None,
    skip_dirty_check: bool = False,
) -> bool:
    """
    Squash multiple commits into a single commit with a new message.

    This function uses interactive rebase to squash commits.

    Args:
        commits: List of GitCommit objects to squash.
        commit_message: New commit message for the squashed commit.
        base_branch: Base branch to compare against. If None, auto-detects.
        repo_path: Path to the git repository.
        skip_dirty_check: Skip uncommitted changes check (default: False).

    Returns:
        bool: True if squash was successful, False otherwise.

    Raises:
        ValueError: If there are uncommitted changes or other issues.
    """
    repo = get_repo(repo_path)

    # Check for uncommitted changes (unless explicitly skipped)
    if not skip_dirty_check and repo.is_dirty(untracked_files=True):
        raise ValueError(
            "You have uncommitted changes. Please commit or stash them before squashing."
        )

    if not commits:
        raise ValueError("No commits to squash")

    if len(commits) == 1:
        raise ValueError("Need at least 2 commits to squash")

    if base_branch is None:
        base_branch = get_base_branch(repo_path)

    try:
        # Get the oldest commit's parent (the base commit)
        oldest_commit_sha = commits[0].sha
        oldest_commit = repo.commit(oldest_commit_sha)

        # Perform soft reset to the parent of the oldest commit
        if oldest_commit.parents:
            parent_sha = oldest_commit.parents[0].hexsha
            repo.git.reset("--soft", parent_sha)
        else:
            # If there's no parent, reset to an empty tree
            repo.git.reset("--soft", "--root")

        # Create new commit with the squashed changes
        repo.index.commit(commit_message)

        return True

    except git.GitCommandError as e:
        raise RuntimeError(f"Failed to squash commits: {str(e)}")


def check_repo_status(repo_path: Optional[Path] = None) -> Dict[str, bool]:
    """
    Check the status of the git repository.

    Args:
        repo_path: Path to the git repository.

    Returns:
        Dict[str, bool]: Dictionary with status information:
            - is_dirty: Whether there are uncommitted changes
            - has_untracked: Whether there are untracked files
    """
    repo = get_repo(repo_path)

    return {
        "is_dirty": repo.is_dirty(untracked_files=False),
        "has_untracked": len(repo.untracked_files) > 0,
    }


def squash_commit_groups(
    commit_groups: List["CommitGroup"],
    repo_path: Optional[Path] = None,
    skip_dirty_check: bool = False,
    all_commits: Optional[List[GitCommit]] = None,
) -> List[str]:
    """
    Squash selected groups of commits while preserving non-selected commits.

    This function squashes only the commits in the selected groups,
    leaving other commits untouched.

    Args:
        commit_groups: List of CommitGroup objects to squash.
        repo_path: Path to the git repository.
        skip_dirty_check: Skip uncommitted changes check (default: False).
        all_commits: All commits from the branch (for context).

    Returns:
        List[str]: List of resulting commit SHAs after squashing.

    Raises:
        ValueError: If there are uncommitted changes or other issues.
        RuntimeError: If squashing fails.
    """

    repo = get_repo(repo_path)

    # Check for uncommitted changes (unless explicitly skipped)
    if not skip_dirty_check and repo.is_dirty(untracked_files=True):
        raise ValueError(
            "You have uncommitted changes. Please commit or stash them before squashing."
        )

    if not commit_groups:
        raise ValueError("No commit groups to squash")

    # If only one group and it has all commits, use simple squash
    if (
        len(commit_groups) == 1
        and all_commits
        and len(commit_groups[0].commits) == len(all_commits)
    ):
        group = commit_groups[0]
        if len(group.commits) > 1:
            # Simple case: squash all commits into one
            oldest_commit = repo.commit(group.commits[0].sha)
            if oldest_commit.parents:
                parent_sha = oldest_commit.parents[0].hexsha
                repo.git.reset("--soft", parent_sha)
                new_commit = repo.index.commit(group.suggested_message)
                return [new_commit.hexsha]
            else:
                repo.git.reset("--soft", "--root")
                new_commit = repo.index.commit(group.suggested_message)
                return [new_commit.hexsha]
        return [group.commits[0].sha]

    # Complex case: selective squashing
    # Build a map of which commits to squash
    commits_to_squash = {}  # sha -> group
    for group in commit_groups:
        for commit in group.commits:
            commits_to_squash[commit.sha] = group

    if not all_commits:
        raise ValueError("all_commits parameter is required for selective squashing")

    # We need to rebuild the entire commit history
    result_shas = []

    try:
        # Find the base (parent of the oldest commit in all_commits)
        oldest_commit = repo.commit(all_commits[0].sha)
        if oldest_commit.parents:
            base_sha = oldest_commit.parents[0].hexsha
            # Use hard reset to clean working directory and index
            repo.git.reset("--hard", base_sha)
        else:
            # Use hard reset to clean working directory and index
            repo.git.reset("--hard", "--root")

        # Process commits in order, grouping consecutive commits that should be squashed together
        i = 0
        while i < len(all_commits):
            current_commit = all_commits[i]

            # Check if this commit is in a group to squash
            if current_commit.sha in commits_to_squash:
                group = commits_to_squash[current_commit.sha]

                # Find all consecutive commits in this group
                group_commit_shas = {c.sha for c in group.commits}
                group_commits_to_apply = []

                while i < len(all_commits) and all_commits[i].sha in group_commit_shas:
                    group_commits_to_apply.append(all_commits[i])
                    i += 1

                # Apply all changes from these commits and create one squashed commit
                has_changes = False
                for commit in group_commits_to_apply:
                    # Cherry-pick the changes
                    try:
                        repo.git.cherry_pick(commit.sha, "--no-commit")
                        has_changes = True
                    except git.GitCommandError as e:
                        error_msg = str(e).lower()
                        # Handle empty cherry-pick
                        if "nothing to commit" in error_msg or "is now empty" in error_msg:
                            # Skip this empty commit
                            try:
                                repo.git.cherry_pick("--skip")
                            except git.GitCommandError:
                                # If skip fails, try to abort and continue
                                try:
                                    repo.git.cherry_pick("--abort")
                                except git.GitCommandError:
                                    pass
                            continue
                        else:
                            raise

                # Create the squashed commit only if there are changes
                if has_changes:
                    try:
                        # Check if there are actually staged changes
                        if repo.index.diff("HEAD") or repo.index.diff(None):
                            new_commit = repo.index.commit(group.suggested_message)
                            result_shas.append(new_commit.hexsha)
                    except git.GitCommandError as e:
                        # If commit fails, skip
                        if "nothing to commit" in str(e).lower():
                            pass  # Skip empty commit
                        else:
                            raise
            else:
                # This commit is not in any selected group, preserve it as-is
                try:
                    repo.git.cherry_pick(current_commit.sha)
                    result_shas.append(repo.head.commit.hexsha)
                except git.GitCommandError as e:
                    error_msg = str(e).lower()
                    if "nothing to commit" in error_msg or "is now empty" in error_msg:
                        # Empty commit, skip it
                        try:
                            repo.git.cherry_pick("--skip")
                        except git.GitCommandError:
                            try:
                                repo.git.cherry_pick("--abort")
                            except git.GitCommandError:
                                pass
                    else:
                        raise
                i += 1

        return result_shas

    except git.GitCommandError as e:
        raise RuntimeError(f"Failed to squash commit groups: {str(e)}")
