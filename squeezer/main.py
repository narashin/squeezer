"""Main entry point for the Squeezer CLI application."""

import typer
from typing import Optional
from pathlib import Path

from squeezer.output import print_info, print_success, print_error, print_warning, print_panel
from squeezer.git_utils import (
    get_current_branch,
    get_commits_to_squash,
    squash_commits,
    squash_commit_groups,
    check_repo_status,
)
from squeezer.interactive import (
    select_commits_interactive,
    confirm_action,
    edit_commit_message,
    review_commit_groups,
)
from squeezer.ai_engine import generate_commit_message, group_commits_by_context

app = typer.Typer(
    name="squeezer",
    help="Git commit squash helper with AI-powered commit message generation",
    add_completion=False,
)


@app.command(name="squash")
def squash_command(
    base_branch: Optional[str] = typer.Option(
        None,
        "--base",
        "-b",
        help="Base branch to compare against (default: main or master)",
    ),
    auto: bool = typer.Option(
        False,
        "--auto",
        "-a",
        help="Automatically generate commit message without confirmation",
    ),
    repo_path: Optional[Path] = typer.Option(
        None,
        "--path",
        "-p",
        help="Path to the git repository (default: current directory)",
    ),
    group: bool = typer.Option(
        True,
        "--group/--no-group",
        help="Group commits by context (default: enabled)",
    ),
) -> None:
    """
    Squash commits on the current branch with AI-powered grouping and commit messages.

    By default, AI analyzes your commits and groups them by context, then squashes
    each group separately. Use --no-group to squash all commits into one.
    """
    try:
        print_info("Starting squeezer...")

        # Check repository status
        repo_status = check_repo_status(repo_path)
        skip_dirty_check = False  # Track if user approved continuing with uncommitted changes
        if repo_status["is_dirty"] or repo_status["has_untracked"]:
            print_warning("You have uncommitted changes.")
            if not confirm_action("Do you want to continue anyway?", default=False):
                print_info("Aborted.")
                raise typer.Exit(0)
            skip_dirty_check = True  # User approved, skip future checks

        # Get current branch
        current_branch = get_current_branch(repo_path)
        print_info(f"Current branch: {current_branch}")

        # Get commits to squash
        commits = get_commits_to_squash(base_branch, repo_path)

        if not commits:
            print_info("No commits to squash.")
            raise typer.Exit(0)

        if len(commits) == 1:
            print_warning("Only 1 commit found. Need at least 2 commits to squash.")
            raise typer.Exit(0)

        print_info(f"Found {len(commits)} commits to squash")

        # Choose workflow based on group flag
        if group:
            # AI-powered grouping workflow
            print_info("Analyzing commits and grouping by context...")
            commit_groups = group_commits_by_context(commits)

            print_success(f"AI grouped commits into {len(commit_groups)} group(s)")

            # Review and confirm groups (unless auto mode)
            if not auto:
                approved_groups = review_commit_groups(commit_groups)
                if not approved_groups:
                    print_error("Grouping cancelled.")
                    raise typer.Exit(1)
            else:
                approved_groups = commit_groups

            # Confirm before proceeding
            total_groups = len(approved_groups)
            total_commits = sum(len(g.commits) for g in approved_groups)
            print_warning(
                f"\nThis will squash {total_commits} commits into {total_groups} commit(s)."
            )

            if not auto and not confirm_action(
                "Do you want to proceed with the squash?", default=True
            ):
                print_info("Squash cancelled.")
                raise typer.Exit(0)

            # Perform grouped squash
            print_info("Performing grouped squash operation...")
            result_shas = squash_commit_groups(approved_groups, repo_path, skip_dirty_check, commits)

            print_success(
                f"\n✓ Successfully squashed {total_commits} commits into {len(result_shas)} commit(s)!"
            )

            # Show summary of created commits
            for i, group in enumerate(approved_groups):
                print_info(f"\nGroup {i + 1} [{group.category}]:")
                print_info(f"  {group.suggested_message.split(chr(10))[0]}")

        else:
            # Traditional single-squash workflow
            # Interactive commit selection
            if not auto:
                selected_commits = select_commits_interactive(commits)
                if not selected_commits:
                    print_error("No commits selected.")
                    raise typer.Exit(1)

                if len(selected_commits) == 1:
                    print_warning("Only 1 commit selected. Need at least 2 commits to squash.")
                    raise typer.Exit(0)
            else:
                selected_commits = commits

            # Generate AI commit message
            print_info("Generating commit message with AI...")
            commit_message = generate_commit_message(selected_commits)

            print_success("Commit message generated successfully!")
            print_panel(commit_message, title="Proposed Commit Message", style="green")

            # Allow user to edit the message or confirm
            if not auto:
                final_message = edit_commit_message(commit_message)
                if not final_message:
                    print_error("Squash cancelled.")
                    raise typer.Exit(1)
            else:
                final_message = commit_message

            # Confirm squash operation
            print_warning(
                f"\nThis will squash {len(selected_commits)} commits into 1 commit."
            )
            if not auto and not confirm_action(
                "Do you want to proceed with the squash?", default=True
            ):
                print_info("Squash cancelled.")
                raise typer.Exit(0)

            # Perform squash
            print_info("Performing squash operation...")
            squash_commits(selected_commits, final_message, base_branch, repo_path, skip_dirty_check)

            print_success(f"\n✓ Successfully squashed {len(selected_commits)} commits!")
            print_info(f"New commit message:\n{final_message}")

    except KeyboardInterrupt:
        print_error("\n\nOperation cancelled by user.")
        raise typer.Exit(1)
    except Exception as e:
        print_error(f"Error: {str(e)}")
        raise typer.Exit(1)


@app.command()
def version() -> None:
    """Show the version of squeezer."""
    from squeezer import __version__
    print_info(f"squeezer version {__version__}")


@app.command()
def config() -> None:
    """Show or edit configuration."""
    print_info("Configuration management not yet implemented")
    # TODO: Implement configuration management


@app.callback(invoke_without_command=True)
def main_callback(
    ctx: typer.Context,
    base_branch: Optional[str] = typer.Option(
        None,
        "--base",
        "-b",
        help="Base branch to compare against (default: main or master)",
    ),
    auto: bool = typer.Option(
        False,
        "--auto",
        "-a",
        help="Automatically generate commit message without confirmation",
    ),
    repo_path: Optional[Path] = typer.Option(
        None,
        "--path",
        "-p",
        help="Path to the git repository (default: current directory)",
    ),
    group: bool = typer.Option(
        True,
        "--group/--no-group",
        help="Group commits by context (default: enabled)",
    ),
) -> None:
    """
    Git commit squash helper with AI-powered commit message generation.

    Run 'sqz' to squash commits with AI grouping, or use subcommands like 'sqz version'.
    """
    # If a subcommand was invoked, don't run the default squash
    if ctx.invoked_subcommand is not None:
        return

    # Otherwise, run squash with the provided options
    ctx.invoke(
        squash_command,
        base_branch=base_branch,
        auto=auto,
        repo_path=repo_path,
        group=group,
    )


def main() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
