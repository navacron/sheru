"""The default permission mode, "guarded": allow ordinary work, ask before what is hard to undo.

The strict mode in permissions.py allows only what clearly just reads, and asks about the rest.
On a real task that is most commands, so people learn to press `a` without reading. Guarded
turns it around: a command runs unless some part of it is on a list below, because it deletes,
installs, reaches the network, needs more privileges, changes the system, or touches files
outside the project or ones that hold secrets. Pi, by comparison, asks about nothing.

Like the strict mode, this is a guardrail, not a sandbox: `python script.py` can do anything
the script says. It catches what a model does by mistake, not what a hostile one hides.
"""

import json
import shlex
from pathlib import Path

PROTECTED = (".git", ".sheru")  # writing here can make code run later
SEPARATORS = {"\n", ";", "&", "&&", "|", "||", "(", ")", "|&"}
REDIRECTS = {">", ">>", "<", ">&", "<&", "&>", "&>>", "<<", "<<<", "<>", ">|"}

PRIVILEGED = {"sudo", "su", "doas", "pkexec"}
DESTRUCTIVE = {"rm", "rmdir", "unlink", "shred", "srm", "dd", "truncate", "fdisk", "diskutil"}
DESTRUCTIVE |= {"chmod", "chown", "chgrp", "kill", "pkill", "killall"}
NETWORK = {"curl", "wget", "ssh", "scp", "sftp", "rsync", "nc", "ncat", "telnet", "ftp"}
SYSTEM = {"shutdown", "reboot", "halt", "launchctl", "systemctl", "crontab", "osascript"}
SYSTEM |= {"security", "scutil", "networksetup", "defaults", "csrutil", "nvram"}
# Package managers of the whole system: any use asks, except these, which only look.
SYSTEM_PACKAGES = {"brew", "apt", "apt-get", "yum", "dnf", "pacman", "zypper", "apk", "port"}
SYSTEM_PACKAGES |= {"snap", "flatpak", "pipx", "conda", "mamba", "micromamba"}
LOOKS = {"list", "info", "search", "show", "--version", "-v", "help", "doctor", "outdated"}
# Project package managers: these subcommands install, remove or upgrade.
INSTALLS = {
    "pip": {"install", "uninstall", "download"},
    "uv": {"add", "remove"},  # and uv pip install, uv tool install: see UV_NESTED
    "npm": {"install", "i", "ci", "add", "uninstall", "remove", "rm", "update", "link", "exec"},
    "pnpm": {"install", "i", "add", "remove", "rm", "update", "up", "link", "dlx"},
    "yarn": {"install", "add", "remove", "upgrade", "link", "dlx"},
    "bun": {"install", "i", "add", "remove", "rm", "update", "link", "x"},
    "cargo": {"install", "uninstall", "add", "remove"},
    "go": {"install", "get"},
    "gem": {"install", "uninstall", "update"},
    "poetry": {"add", "remove", "install", "update", "self"},
    "composer": {"require", "remove", "install", "update"},
}
INSTALLS["pip3"] = INSTALLS["pip"]
UV_NESTED = {"pip", "tool", "python", "self"}  # uv pip install, uv tool uninstall, ...
CHANGES = {"install", "uninstall", "sync", "upgrade", "update", "remove"}
DOWNLOAD_AND_RUN = {"npx", "pnpx", "bunx", "uvx"}
# git subcommands that can lose work or publish it.
GIT_RISKY = {"push", "clean", "rebase", "filter-branch", "filter-repo", "reflog", "update-ref"}
GIT_RISKY |= {"rm", "restore", "config", "gc", "prune", "submodule", "worktree", "remote"}
# Programs that run the command after them, which is then checked instead.
WRAPPERS = {"env", "nohup", "time", "nice", "command", "exec", "stdbuf", "caffeinate"}
SHELLS = {"sh", "bash", "zsh", "dash", "fish"}
# Programs that write to the paths they are given.
WRITES_PATHS = {"cp", "mv", "ln", "touch", "mkdir", "tee", "install", "patch", "ditto"}
LAST_ONLY = {"cp", "ln", "install", "ditto"}  # these write only to their last argument
IN_PLACE = {"sed", "perl"}  # these write only with -i
LOCAL_HOSTS = ("localhost", "127.0.0.1", "0.0.0.0", "[::1]")

HOME = Path.home()
# Where credentials live. Reading them would let a model send them somewhere.
SECRET_FOLDERS = (".ssh", ".aws", ".gnupg", ".kube", ".docker", ".config/sheru", ".config/gh")
SECRET_FOLDERS += (".config/gcloud", ".azure", ".password-store")
SECRET_FILES = (".netrc", ".npmrc", ".pypirc", ".git-credentials", ".pgpass")
ENV_EXAMPLES = (".example", ".sample", ".template", ".dist")


def inside(cwd: Path, path: str) -> bool:
    if path.startswith("~"):
        return False
    return (cwd / path).resolve().is_relative_to(cwd.resolve())


def is_secret(cwd: Path, path: str) -> bool:
    """Whether a path is a credentials file: in ~/.ssh and the like, or a .env file."""
    target = (cwd / Path(path).expanduser()).resolve()
    name = target.name
    if name == ".env" or (name.startswith(".env.") and not name.endswith(ENV_EXAMPLES)):
        return True
    if name.endswith((".pem", ".key", ".p12")) or name.startswith("id_rsa"):
        return True
    home = HOME.resolve()
    if target.is_relative_to(home):
        relative = target.relative_to(home).as_posix()
        if relative in SECRET_FILES:
            return True
        if any(relative == f or relative.startswith(f + "/") for f in SECRET_FOLDERS):
            return True
    return False


def check_read(cwd: Path, path: str) -> tuple[str, str]:
    if is_secret(cwd, path):
        return "ask", "the file may hold secrets"
    return "allow", ""


def check_write(cwd: Path, path: str) -> tuple[str, str]:
    if not inside(cwd, path):
        return "ask", "it is outside the project folder"
    relative = (cwd / path).resolve().relative_to(cwd.resolve())
    if relative.parts and relative.parts[0] in PROTECTED:
        return "ask", f"files in {relative.parts[0]}/ can make code run later"
    return "allow", ""


def split(command: str) -> list[list[str]] | str:
    """Each simple command's words, with redirections kept as ("<op>", target) pairs at the end
    of the words they follow. Or, as a string, why the command cannot be checked."""
    if "$(" in command or "`" in command or "<(" in command or ">(" in command:
        return "it runs a command inside another, which Sheru cannot check"
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
        lexer.whitespace = " \t\r"
        lexer.whitespace_split = True
        words = list(lexer)
    except ValueError:
        return "it could not be parsed"
    parts: list[list[str]] = [[]]
    for word in words:
        if word in SEPARATORS:
            parts.append([])
        else:
            parts[-1].append(word)
    return [part for part in parts if part]


def check_command(cwd: Path, command: str, depth: int = 0) -> tuple[str, str]:
    """Allow a command unless some part of it is risky. Returns the decision and the reason."""
    parts = split(command)
    if isinstance(parts, str):
        return "ask", parts
    for part in parts:
        reason = risk(cwd, part, depth)
        if reason:
            return "ask", reason
    return "allow", ""


def risk(cwd: Path, words: list[str], depth: int = 0) -> str:
    """Why one simple command needs asking, or "" if it does not."""
    words, reason = _redirections(cwd, words)
    if reason:
        return reason
    while words and ("=" in words[0] and not words[0].startswith("=")):
        words = words[1:]  # FOO=1 make
    if not words:
        return ""
    name, rest = Path(words[0]).name, words[1:]
    if name in WRAPPERS:
        return risk(cwd, _after_options(rest, name), depth)
    if name == "timeout":
        return risk(cwd, _after_options(rest, name)[1:], depth)  # timeout 60 pytest
    if name == "xargs":
        return risk(cwd, _after_options(rest, name), depth)
    if name in SHELLS and "-c" in rest:
        script = rest[rest.index("-c") + 1 : rest.index("-c") + 2]
        if depth > 2 or not script:
            return "it runs a shell command Sheru cannot check"
        return check_command(cwd, script[0], depth + 1)[1]
    if name == "eval":
        return "it runs text as a command, which Sheru cannot check"
    if name in PRIVILEGED:
        return "it runs with more privileges"
    if name in DESTRUCTIVE:
        return (
            "it can delete files or stop programs"
            if name not in ("chmod", "chown")
            else ("it changes who can use files")
        )
    if name.startswith("mkfs"):
        return "it can erase a disk"
    if name in SYSTEM:
        return "it changes the system"
    if name in NETWORK:
        urls = (
            _targets(name, rest) if name in ("curl", "wget") else [w for w in rest if w[:1] != "-"]
        )
        if name in ("curl", "wget") and urls and all(_local(u) for u in urls):
            return ""
        return "it reaches the network and could send data"
    if name in SYSTEM_PACKAGES:
        return "" if rest and rest[0] in LOOKS else "it installs or changes system packages"
    if name in DOWNLOAD_AND_RUN:
        return "it downloads a package and runs it"
    sub = _subcommand(name, rest)
    if name.startswith("python") and rest[:2] == ["-m", "pip"]:
        name, sub = "pip", _subcommand("pip", rest[2:])
    if name in INSTALLS and sub in INSTALLS[name]:
        return "it installs or removes packages"
    if (
        name == "uv"
        and sub in UV_NESTED
        and _subcommand(name, rest[rest.index(sub) + 1 :]) in CHANGES
    ):
        return "it installs or removes packages"
    if name == "git":
        return _git(cwd, rest)
    if name == "find":
        if "-delete" in rest:
            return "it can delete files"
        for flag in ("-exec", "-execdir", "-ok", "-okdir"):
            if flag in rest:
                inner = rest[rest.index(flag) + 1 :]
                inner = inner[: inner.index("+")] if "+" in inner else inner
                return risk(cwd, inner, depth)
        return ""
    for word in rest:
        value = word.partition("=")[2] if word.startswith("-") else word
        if not value or value.startswith(("http://", "https://")):
            continue
        if is_secret(cwd, value):
            return "it reads a file that may hold secrets"
        writes = name in WRITES_PATHS or (
            name in IN_PLACE and any(w.startswith("-i") for w in rest)
        )
        if writes and (name not in LAST_ONLY or word is rest[-1]):
            decision, why = check_write(cwd, value)
            if decision == "ask":
                return why
    return ""


def _redirections(cwd: Path, words: list[str]) -> tuple[list[str], str]:
    kept: list[str] = []
    index = 0
    while index < len(words):
        word = words[index]
        if word in REDIRECTS:
            target = words[index + 1] if index + 1 < len(words) else ""
            index += 2
            if word in ("<<", "<<<") or target.isdigit() or target in ("-", "/dev/null"):
                continue  # here-documents, 2>&1, and discarding output
            if word.startswith("<") and "<>" not in word:
                if is_secret(cwd, target):
                    return [], "it reads a file that may hold secrets"
                continue
            decision, why = check_write(cwd, target)
            if decision == "ask":
                return [], why
            continue
        if word.isdigit() and index + 1 < len(words) and words[index + 1] in REDIRECTS:
            index += 1  # the 2 of 2>
            continue
        kept.append(word)
        index += 1
    return kept, ""


def _after_options(words: list[str], name: str) -> list[str]:
    """The command a wrapper runs: what follows its options and FOO=1 settings."""
    index = 0
    while index < len(words) and (words[index].startswith("-") or "=" in words[index]):
        if name == "xargs" and words[index] in ("-I", "-n", "-P", "-L", "-d", "-E", "-s"):
            index += 1  # an option with a value
        index += 1
    return words[index:]


def _subcommand(name: str, rest: list[str]) -> str:
    return next((w for w in rest if not w.startswith("-")), "")


# Options whose next word is a value, not an address, such as curl -w "%{http_code}".
VALUE_OPTIONS = {
    "curl": {"-o", "-w", "-H", "-d", "-X", "-u", "-A", "-e", "-b", "-c", "-F", "-T", "-m",
             "--output", "--write-out", "--header", "--data", "--request", "--user",
             "--user-agent", "--referer", "--cookie", "--form", "--max-time",
             "--connect-timeout", "--retry"},
    "wget": {"-O", "-o", "-P", "-U", "-e", "--output-document", "--output-file",
             "--directory-prefix", "--user-agent", "--header"},
}  # fmt: skip


def _targets(name: str, rest: list[str]) -> list[str]:
    """The addresses a curl or wget command names: its words that are not options or their
    values. A value that holds :// is counted anyway, so a misread option can only ask more."""
    targets, index = [], 0
    while index < len(rest):
        word = rest[index]
        if word in VALUE_OPTIONS[name]:
            value = rest[index + 1] if index + 1 < len(rest) else ""
            if "://" in value:
                targets.append(value)
            index += 2
            continue
        if not word.startswith("-"):
            targets.append(word)
        index += 1
    return targets


def _local(url: str) -> bool:
    host = url.split("://", 1)[-1].split("/", 1)[0].rsplit("@", 1)[-1]
    return host.startswith(LOCAL_HOSTS)


def _git(cwd: Path, rest: list[str]) -> str:
    index = 0
    while index < len(rest) and rest[index].startswith("-"):
        option = rest[index]
        if option == "-c" or option.startswith("--exec-path"):
            return "it changes git's settings for this command"  # -c core.pager=... runs code
        if option in ("-C", "--git-dir", "--work-tree"):
            target = rest[index + 1] if index + 1 < len(rest) else ""
            if not inside(cwd, target):
                return "it works on a repository outside the project"
            index += 1
        index += 1
    sub, args = (rest[index], rest[index + 1 :]) if index < len(rest) else ("", [])
    if sub in GIT_RISKY:
        if sub in ("remote", "worktree", "submodule", "config") and (
            not args or args[0] in ("list", "-v", "show", "get", "--get", "--list", "-l")
        ):
            return ""
        if sub == "reflog" and (not args or args[0] == "show"):
            return ""
        return f"git {sub} can lose work, publish it, or change settings"
    if sub == "reset" and any(a in args for a in ("--hard", "--merge", "--keep")):
        return "git reset --hard throws away changes"
    if sub in ("checkout", "switch") and any(a in args for a in ("--", ".", "-f", "--force")):
        return f"git {sub} can throw away changes"
    if sub == "branch" and any(a in args for a in ("-D", "-d", "--delete", "-M", "-f")):
        return "git branch can delete a branch"
    if sub == "tag" and any(a in args for a in ("-d", "--delete", "-f")):
        return "git tag can delete a tag"
    if sub == "stash" and args[:1] and args[0] in ("drop", "clear"):
        return "git stash can throw away saved changes"
    if sub == "commit" and "--amend" in args:
        return "git commit --amend rewrites the last commit"
    return ""


def mcp_decision(args: dict) -> tuple[str, str, str]:
    """Finding and describing tools only reads the server's list. Calling one may change
    anything, whatever the server says about it, so it asks unless the user allowed it."""
    where = f"{args.get('server') or ''}/{args.get('tool') or ''}"
    if args.get("action") != "call":
        return "allow", "", f"mcp {args.get('action')} {args.get('query') or where}"
    shown = json.dumps(args.get("arguments") or {})[:200]
    reason = f"it runs {args.get('tool')} on the {args.get('server')} MCP server"
    return "ask", reason, f"mcp {where} {shown}"


def decide(
    cwd: Path, call_name: str, args: dict, readable: tuple[Path, ...] = ()
) -> tuple[str, str]:
    """The guarded decision for one tool call, and why it asks."""
    match call_name:
        case "read":
            target = (cwd / Path(args["path"]).expanduser()).resolve()
            if any(target.is_relative_to(folder.resolve()) for folder in readable):
                return "allow", ""
            return check_read(cwd, args["path"])
        case "write" | "edit":
            return check_write(cwd, args["path"])
        case "bash":
            return check_command(cwd, args["command"])
        case "advisor" | "task" | "todo":  # a task's steps are checked by the child's own rules
            return "allow", ""
        case "mcp":
            decision, reason, _ = mcp_decision(args)
            return decision, reason
    return "ask", "it is not a built-in tool"


def asked_parts(cwd: Path, command: str) -> list[tuple[list[str], bool, list[str]]] | None:
    """For "always": each part of a command that asks, as its words without redirections,
    whether those words ask by themselves, and its redirections that ask, as "> file" for a
    write and "< file" for a read. None if the command cannot be split."""
    parts = split(command)
    if isinstance(parts, str):
        return None
    asked = []
    for part in parts:
        if not risk(cwd, part):
            continue
        words, targets, index = [], [], 0
        while index < len(part):
            word = part[index]
            if word.isdigit() and index + 1 < len(part) and part[index + 1] in REDIRECTS:
                index += 1  # the 2 of 2>
                continue
            if word in REDIRECTS:
                target = part[index + 1] if index + 1 < len(part) else ""
                if _redirections(cwd, [word, target])[1]:
                    targets.append(
                        ("<" if word.startswith("<") and "<>" not in word else ">") + target
                    )
                index += 2
                continue
            words.append(word)
            index += 1
        asked.append((words, bool(words and risk(cwd, words)), targets))
    return asked


def risky_parts(cwd: Path, command: str) -> list[list[str]] | None:
    """The parts of a command that need asking, without their redirections, or None if the
    command cannot be split, so that "always" remembers only what was asked about."""
    parts = split(command)
    if isinstance(parts, str):
        return None
    return [_redirections(cwd, part)[0] for part in parts if risk(cwd, part)]
