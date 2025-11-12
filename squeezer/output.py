"""Output formatting using Rich library."""

from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.markdown import Markdown

# Global console instance
console = Console()


def print_info(message: str, **kwargs) -> None:
    """
    Print an informational message.

    Args:
        message: The message to print.
        **kwargs: Additional arguments to pass to console.print().
    """
    console.print(f"[cyan]ℹ[/cyan] {message}", **kwargs)


def print_success(message: str, **kwargs) -> None:
    """
    Print a success message.

    Args:
        message: The message to print.
        **kwargs: Additional arguments to pass to console.print().
    """
    console.print(f"[green]✓[/green] {message}", **kwargs)


def print_error(message: str, **kwargs) -> None:
    """
    Print an error message.

    Args:
        message: The message to print.
        **kwargs: Additional arguments to pass to console.print().
    """
    console.print(f"[red]✗[/red] {message}", **kwargs)


def print_warning(message: str, **kwargs) -> None:
    """
    Print a warning message.

    Args:
        message: The message to print.
        **kwargs: Additional arguments to pass to console.print().
    """
    console.print(f"[yellow]⚠[/yellow] {message}", **kwargs)


def print_panel(
    message: str,
    title: Optional[str] = None,
    style: str = "cyan",
    **kwargs,
) -> None:
    """
    Print a message inside a panel.

    Args:
        message: The message to display in the panel.
        title: Optional title for the panel.
        style: Style for the panel border.
        **kwargs: Additional arguments to pass to Panel().
    """
    panel = Panel(message, title=title, border_style=style, **kwargs)
    console.print(panel)


def print_table(
    headers: list[str],
    rows: list[list[str]],
    title: Optional[str] = None,
) -> None:
    """
    Print a formatted table.

    Args:
        headers: List of column headers.
        rows: List of rows, where each row is a list of cell values.
        title: Optional title for the table.
    """
    table = Table(title=title, show_header=True, header_style="bold cyan")

    for header in headers:
        table.add_column(header)

    for row in rows:
        table.add_row(*row)

    console.print(table)


def print_code(
    code: str,
    language: str = "python",
    theme: str = "monokai",
    line_numbers: bool = True,
) -> None:
    """
    Print syntax-highlighted code.

    Args:
        code: The code to print.
        language: Programming language for syntax highlighting.
        theme: Color theme for syntax highlighting.
        line_numbers: Whether to show line numbers.
    """
    syntax = Syntax(code, language, theme=theme, line_numbers=line_numbers)
    console.print(syntax)


def print_markdown(markdown_text: str) -> None:
    """
    Print formatted markdown text.

    Args:
        markdown_text: Markdown text to render.
    """
    md = Markdown(markdown_text)
    console.print(md)


def print_separator(char: str = "─", length: Optional[int] = None) -> None:
    """
    Print a separator line.

    Args:
        char: Character to use for the separator.
        length: Length of the separator. If None, uses console width.
    """
    if length is None:
        length = console.width

    console.print(char * length, style="dim")


def print_header(text: str, style: str = "bold cyan") -> None:
    """
    Print a header with separators.

    Args:
        text: Header text.
        style: Style for the header text.
    """
    print_separator()
    console.print(f"\n{text}\n", style=style)
    print_separator()


def clear_screen() -> None:
    """Clear the console screen."""
    console.clear()


def print_rule(title: Optional[str] = None, style: str = "cyan") -> None:
    """
    Print a horizontal rule with optional title.

    Args:
        title: Optional title for the rule.
        style: Style for the rule.
    """
    console.rule(title, style=style)


# Convenience aliases
info = print_info
success = print_success
error = print_error
warning = print_warning
panel = print_panel
table = print_table
code = print_code
markdown = print_markdown
separator = print_separator
header = print_header
rule = print_rule
