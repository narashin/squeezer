"""Interactive UI components using InquirerPy."""

from typing import List, Optional
from InquirerPy import inquirer
from InquirerPy.base.control import Choice
from InquirerPy.separator import Separator

from squeezer.git_utils import GitCommit
from squeezer.output import print_info, print_error, print_panel, print_success


def select_commits_interactive(commits: List[GitCommit]) -> List[GitCommit]:
    """
    Display an interactive UI to select commits for squashing.

    Args:
        commits: List of available GitCommit objects.

    Returns:
        List[GitCommit]: List of selected commits.
    """
    if not commits:
        print_error("No commits available to select")
        return []

    print_info(f"\nSelect commits to squash ({len(commits)} available):")

    # Create choices for the checkbox prompt
    choices = []
    for commit in commits:
        # Truncate message if too long
        message = commit.message.split("\n")[0]  # Take first line only
        if len(message) > 60:
            message = message[:57] + "..."

        choice_label = f"[{commit.short_sha}] {message}"
        choices.append(
            Choice(
                value=commit,
                name=choice_label,
                enabled=True,  # All selected by default
            )
        )

    try:
        selected = inquirer.checkbox(
            message="Select commits (Space to toggle, Enter to confirm):",
            choices=choices,
            default=commits,  # All commits selected by default
            border=True,
            instruction="(Use arrow keys to move, Space to select/deselect)",
        ).execute()

        if not selected:
            print_info("No commits selected")
            return []

        print_info(f"\n{len(selected)} commit(s) selected")
        return selected

    except KeyboardInterrupt:
        print_error("\nSelection cancelled")
        return []


def confirm_action(message: str, default: bool = False) -> bool:
    """
    Prompt user for yes/no confirmation.

    Args:
        message: The confirmation message to display.
        default: Default value if user just presses Enter.

    Returns:
        bool: True if user confirms, False otherwise.
    """
    try:
        result = inquirer.confirm(
            message=message,
            default=default,
        ).execute()
        return result
    except KeyboardInterrupt:
        print_error("\nCancelled")
        return False


def select_base_branch(branches: List[str], default: Optional[str] = None) -> str:
    """
    Interactive selection of base branch.

    Args:
        branches: List of available branch names.
        default: Default branch to select.

    Returns:
        str: Selected branch name.
    """
    if not branches:
        raise ValueError("No branches available")

    try:
        selected = inquirer.select(
            message="Select base branch:",
            choices=branches,
            default=default or branches[0],
            border=True,
        ).execute()
        return selected
    except KeyboardInterrupt:
        print_error("\nSelection cancelled")
        raise


def edit_commit_message(initial_message: str) -> Optional[str]:
    """
    Allow user to edit the generated commit message.

    Args:
        initial_message: The initial commit message to edit.

    Returns:
        str: Edited commit message, or None if cancelled.
    """
    try:
        choice = inquirer.select(
            message="What would you like to do with this commit message?",
            choices=[
                Choice(value="accept", name="✓ Accept and proceed with squash"),
                Choice(value="edit", name="✎ Edit the message"),
                Separator(),
                Choice(value="cancel", name="✗ Cancel squash operation"),
            ],
            default="accept",
        ).execute()

        if choice == "accept":
            return initial_message
        elif choice == "edit":
            edited = inquirer.text(
                message="Edit commit message (press Enter when done):",
                default=initial_message,
                multiline=True,
            ).execute()
            return edited if edited else initial_message
        else:  # cancel
            return None

    except KeyboardInterrupt:
        print_error("\nCancelled")
        return None


def show_commit_details(commit: GitCommit) -> None:
    """
    Display detailed information about a commit.

    Args:
        commit: The GitCommit to display.
    """
    print(f"\nCommit: {commit.short_sha}")
    print(f"Author: {commit.author}")
    print(f"Date: {commit.date}")
    print(f"\nMessage:\n{commit.message}")
    print()


def select_from_list(
    message: str,
    choices: List[str],
    default: Optional[str] = None,
) -> str:
    """
    Generic list selection.

    Args:
        message: Prompt message.
        choices: List of string choices.
        default: Default selection.

    Returns:
        str: Selected choice.
    """
    try:
        selected = inquirer.select(
            message=message,
            choices=choices,
            default=default or choices[0] if choices else None,
            border=True,
        ).execute()
        return selected
    except KeyboardInterrupt:
        print_error("\nSelection cancelled")
        raise


def review_commit_groups(commit_groups: List["CommitGroup"]) -> List["CommitGroup"]:
    """
    Display commit groups and allow user to review, select, and modify them.

    Args:
        commit_groups: List of CommitGroup objects from AI grouping.

    Returns:
        List[CommitGroup]: Selected and approved commit groups, or empty list if cancelled.
    """
    from squeezer.ai_engine import CommitGroup

    if not commit_groups:
        print_error("No commit groups to review")
        return []

    print_info(f"\nAI grouped your commits into {len(commit_groups)} group(s):\n")

    # Display each group
    for i, group in enumerate(commit_groups, 1):
        commits_summary = ", ".join([c.short_sha for c in group.commits])
        group_info = f"**Group {i}: {group.category}**\n"
        group_info += f"Description: {group.description}\n"
        group_info += f"Commits: {commits_summary} ({len(group.commits)} commits)\n\n"
        group_info += f"Suggested message:\n{group.suggested_message}"

        print_panel(group_info, title=f"Group {i}", style="cyan")

    # Ask user what they want to do
    try:
        choice = inquirer.select(
            message="What would you like to do?",
            choices=[
                Choice(value="accept_all", name="✓ Accept all groups and proceed"),
                Choice(value="select_groups", name="☑ Select which groups to squash"),
                Choice(
                    value="edit_messages",
                    name="✎ Edit commit messages for groups",
                ),
                Separator(),
                Choice(value="cancel", name="✗ Cancel and exit"),
            ],
            default="accept_all",
        ).execute()

        if choice == "cancel":
            return []

        selected_groups = commit_groups

        if choice == "select_groups":
            # Allow user to select which groups to squash
            selected_groups = select_groups_interactive(commit_groups)
            if not selected_groups:
                print_error("No groups selected")
                return []

        if choice == "edit_messages" or (choice == "select_groups" and selected_groups):
            # Ask if user wants to edit messages after selection
            if choice == "select_groups":
                edit_choice = inquirer.confirm(
                    message="Do you want to edit commit messages for selected groups?",
                    default=False,
                ).execute()
                if not edit_choice:
                    print_success(f"\n✓ {len(selected_groups)} group(s) selected")
                    return selected_groups

            # Allow editing each group's commit message
            for i, group in enumerate(selected_groups, 1):
                # Find original group number
                orig_num = commit_groups.index(group) + 1
                print_info(f"\nEditing Group {orig_num}: {group.category}")
                print_info(f"Current message:\n{group.suggested_message}\n")

                edited = inquirer.text(
                    message=f"Edit commit message for Group {orig_num} (or press Enter to keep):",
                    default=group.suggested_message,
                    multiline=True,
                ).execute()

                if edited and edited.strip():
                    group.suggested_message = edited.strip()

        print_success(f"\n✓ {len(selected_groups)} group(s) confirmed")
        return selected_groups

    except KeyboardInterrupt:
        print_error("\nReview cancelled")
        return []


def select_groups_interactive(commit_groups: List["CommitGroup"]) -> List["CommitGroup"]:
    """
    Display an interactive UI to select which commit groups to squash.

    Args:
        commit_groups: List of available CommitGroup objects.

    Returns:
        List[CommitGroup]: List of selected commit groups.
    """
    from squeezer.ai_engine import CommitGroup

    if not commit_groups:
        print_error("No commit groups available to select")
        return []

    print_info(f"\nSelect groups to squash ({len(commit_groups)} available):")

    # Create choices for the checkbox prompt
    choices = []
    for i, group in enumerate(commit_groups, 1):
        # Create a concise label for each group
        commits_summary = ", ".join([c.short_sha for c in group.commits[:3]])
        if len(group.commits) > 3:
            commits_summary += f" ... (+{len(group.commits) - 3} more)"

        choice_label = f"Group {i} [{group.category}]: {group.description} ({len(group.commits)} commits)"

        choices.append(
            Choice(
                value=group,
                name=choice_label,
                enabled=True,  # All selected by default
            )
        )

    try:
        selected = inquirer.checkbox(
            message="Select groups (Space to toggle, Enter to confirm):",
            choices=choices,
            default=commit_groups,  # All groups selected by default
            border=True,
            instruction="(Use arrow keys to move, Space to select/deselect)",
        ).execute()

        if not selected:
            print_info("No groups selected")
            return []

        print_info(f"\n{len(selected)} group(s) selected")
        return selected

    except KeyboardInterrupt:
        print_error("\nSelection cancelled")
        return []
