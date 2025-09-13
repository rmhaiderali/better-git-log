import os
import sys
import locale
import pygit2
import readchar
import subprocess
from rich.markup import escape
from rich.console import Console
from datetime import datetime, timezone, timedelta

console = Console(highlight=False, soft_wrap=True)

if os.getenv("LOCALE_FORMAT", "1") == "1":
    locale.setlocale(locale.LC_TIME, "")

locale_time = os.getenv("LOCALE_TIME", "1") == "1"


def date_time_string(epoch, offset):
    dt = datetime.fromtimestamp(epoch, timezone(timedelta(minutes=offset)))
    return dt.astimezone().strftime("%c %z") if locale_time else dt.strftime("%c %z")


def main():
    target = os.getenv("DIR", ".")
    arg1 = sys.argv[1] if len(sys.argv) > 1 else None

    try:
        if target != ".":
            os.chdir(target)
    except Exception as e:
        console.print(f"[red]Error:[/red] {escape(e.strerror)}: {escape(e.filename)}")
        return

    discovered_repo = pygit2.discover_repository(".")

    if not discovered_repo:
        console.print(
            f"[red]Error:[/red] No git repository found at {escape(os.getcwd())} or any parent directory."
        )
        return

    repo = pygit2.Repository(discovered_repo)

    commit = None
    try:
        commit = repo.head.peel()
    except Exception as e:
        console.print(f"[red]Error:[/red] {escape(str(e))}")
        return

    try:
        min_hash_len = len(
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], text=True
            ).strip()
        )
    except Exception as e:
        console.print(f"[red]Error:[/red] Unable to run git command. Is git installed?")
        return

    name = None
    email = None

    try:
        name = subprocess.check_output(
            ["git", "config", "user.name"], text=True
        ).strip()
    except Exception as e:
        pass
    try:
        email = subprocess.check_output(
            ["git", "config", "user.email"], text=True
        ).strip()
    except Exception as e:
        pass

    def show_commit(c):
        message = c.message.strip().splitlines()

        lines = []
        lines.append((escape(f"[{str(c.id)[:min_hash_len]}]"), escape(message[0])))

        author_name = (
            f"[yellow]{escape(c.author.name)}[/yellow]"
            if c.author.name == name
            else escape(c.author.name)
        )
        author_email = (
            f"[yellow]{escape(c.author.email)}[/yellow]"
            if c.author.email == email
            else escape(c.author.email)
        )
        committer_name = (
            f"[yellow]{escape(c.committer.name)}[/yellow]"
            if c.committer.name == name
            else escape(c.committer.name)
        )
        committer_email = (
            f"[yellow]{escape(c.committer.email)}[/yellow]"
            if c.committer.email == email
            else escape(c.committer.email)
        )
        lines.append(("[green]Author:[/green]", f"{author_name} <{author_email}>"))
        lines.append(
            (
                "[green]Author Date:[/green]",
                escape(date_time_string(c.author.time, c.author.offset)),
            )
        )
        if c.author.name != c.committer.name or c.author.email != c.committer.email:
            lines.append(
                ("[red]Committer:[/red]", f"{committer_name} <{committer_email}>")
            )
        if c.author.time != c.committer.time or c.author.offset != c.committer.offset:
            lines.append(
                (
                    "[red]Committer Date:[/red]",
                    escape(date_time_string(c.committer.time, c.committer.offset)),
                )
            )

        max_key_len = max(15, min_hash_len + 2)

        for key, value in commit.message_trailers.items():
            lines.append((f"[blue]{escape(key)}:[/blue]", escape(value)))
            max_key_len = max(max_key_len, len(key) + 1)

        for key, value in lines:
            spaces = " " * (max_key_len - console.measure(key).maximum)
            console.print(f"{key}{spaces} {value}")

        print()

    print()
    show_commit(commit)

    try:
        while True:
            key = readchar.key.DOWN if arg1 == "all" else readchar.readkey()

            if key in (readchar.key.DOWN, readchar.key.SPACE, readchar.key.ENTER):
                parents = commit.parent_ids
                if parents:
                    commit = repo[parents[0]]
                    show_commit(commit)
                else:
                    break

            elif key == readchar.key.ESC:
                break

    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
