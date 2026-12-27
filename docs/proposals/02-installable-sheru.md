# Proposal 02: an installable Sheru

**Status:** proposed and reviewed on 2026-12-27. **Phase 1, installing from git, approved and built** on branch `feat/distribution`: see [Decisions](#decisions). Release wheels and PyPI are later phases, not yet approved. Nothing is published until the maintainer approves each public step: a tag, a GitHub release, a PyPI upload.

## The goal

Today Sheru runs from a clone: `git clone`, then `uv run sheru`, or `uv tool install --editable` for a `sheru` command. A user should instead be able to install it with one command, without a clone, without Python already installed and without administrator rights, and then run `sheru` in any folder:

```bash
curl -fsSL https://raw.githubusercontent.com/navacron/sheru/main/install.sh | bash
sheru            # the first time, it asks for a model
```

People who already use uv should be able to use it directly, once the packages are on PyPI:

```bash
uv tool install sheru-cli          # the command is still called sheru
uv tool upgrade sheru-cli
uv tool uninstall sheru-cli
uvx --from sheru-cli sheru --help
```

The chapters and the four-package workspace stay as they are. Learning from source keeps working exactly as now.

## How installing a Python program works

This part is for readers learning from the repository. Each step of the plan below follows from these facts.

**A wheel is the installable form of a package.** `uv build` turns each package folder into a `.whl` file: a zip of the code plus a `METADATA` file listing its name, version and dependencies. Sheru's four wheels are *pure Python* (`py3-none-any`): there is no compiled code, so the same four files work on macOS, Linux and Windows alike. A program with C extensions would need one wheel per platform.

**A workspace is a development arrangement, not something users get.** In this repository, `pyproject.toml` at the root says the four packages live side by side, and `[tool.uv.sources]` tells uv that `sheru-ai` means "the folder next door", not a package from PyPI. A wheel carries none of that: `sheru-cli`'s `METADATA` just says `Requires-Dist: sheru-ai`. Installed anywhere else, the installer looks for `sheru-ai` on PyPI. So the four wheels must be published together, or handed to the installer together.

**Unpinned dependencies between your own packages are a trap.** `Requires-Dist: sheru-ai`, with no version, accepts any `sheru-ai`. After version 0.2.0 exists, installing `sheru-cli 0.1.0` could pull `sheru-ai 0.2.0`, which it was never tested with. Releases pin them: `sheru-ai==0.1.0`.

**Entry points make the command.** `[project.scripts] sheru = "sheru_cli.main:main"` in `sheru-cli` tells the installer to write a small `sheru` program that calls that function. That is why the command is `sheru` whatever the package is called.

**`uv tool install` gives each program its own environment.** It makes a private virtual environment (for example `~/.local/share/uv/tools/sheru-cli`), installs the packages there with a Python that uv manages, and puts only the `sheru` command on your PATH (`~/.local/bin`). Nothing touches the system Python, and Sheru's dependencies cannot clash with other programs'. Uninstalling deletes that one folder. Sheru's settings, keys and sessions live under `~/.config/sheru` and `~/.local/share/sheru`, outside the tool's environment, so upgrades and reinstalls keep them.

**A checksum proves a download is intact, not that it is honest.** The installer compares each wheel's SHA-256 with a published list. That catches a truncated or corrupted download. It does not catch an attacker who can change both the wheels and the list, for example with the maintainer's GitHub account. For that, releases need protection at the source: immutable releases, signed attestations, and Trusted Publishing to PyPI, which lets a GitHub workflow upload without any stored password or token.

**`curl … | bash` runs whatever the server sends.** It is convenient and common, but it means trusting the script and the account it comes from. The README should also show the careful way: download the script, read it, then run it.

## Review of the plan

The plan below is the maintainer's, checked against the repository on 2026-12-27 with uv 0.14.0. These are the corrections and the things it gets right.

**Checked and true:**

- The four packages build: `uv build --all-packages` writes four wheels and four source archives, with no warnings.
- The wheels install outside the checkout. With all four given to `uv tool install --python 3.12 --with … sheru_cli-….whl`, `sheru --version` printed `sheru 0.1.0` from an unrelated folder, and the packages were imported from the tool's environment, not the repository.
- The wheels hold only code. No package has data files outside Python modules.
- The internal dependencies are unpinned (`Requires-Dist: sheru-ai`), as the plan warns.
- uv records where each wheel came from. Installed from a temporary folder, the tool's receipt names those temporary paths, so `uv tool upgrade` would fail once they are deleted. The plan is right that upgrades must re-run the installer.
- On PyPI, `sheru-cli`, `sheru-ai`, `sheru-agent` and `sheru-coding` were all free. **`sheru` is taken by an unrelated project,** so the docs must never say `uvx sheru` or `uv tool install sheru`: that would install someone else's code. `uvx --from sheru-cli sheru` is correct.

**Corrections:**

1. **Installing from git does work.** The plan says not to assume `uv tool install git+https://…` works. Tried with uv 0.14.0: `uv tool install "git+file:///…/sheru#subdirectory=packages/sheru-cli"` installed and ran. uv reads the workspace in the cloned repository and resolves the three sibling packages from it. So a tagged git install is a real route:

   ```bash
   uv tool install "git+https://github.com/navacron/sheru@v0.1.0#subdirectory=packages/sheru-cli"
   ```

   It needs no release assets, but it needs `git` on the user's machine. A fresh Mac does not have it without the Xcode command line tools, so the release wheels stay the main route, and the git route is documented for people who have git.
2. **No per-platform builds.** The wheels are pure Python, so the release builds them once. The macOS and Linux runners in CI test that Sheru *runs* on each system (shells, process groups, terminals); they do not build different files.
3. **`sheru --version` already exists.** What is missing is a test that the tag, all four package versions and `sheru --version` agree.
4. **No workflows exist yet.** There is no `.github/` folder, so CI and release are new files, not changes.
5. **Claim the PyPI names early.** Until the four names are registered (a pending Trusted Publisher reserves nothing; the first upload does), someone else could take one. Once `sheru-cli` is on PyPI depending on `sheru-ai`, whoever owns `sheru-ai` on PyPI controls part of every install. Publish all four in the same release, or not at all.
6. **Install from release URLs, not temporary files.** Giving uv the wheels' release URLs instead of downloaded copies keeps the receipt valid, and checksums can still be checked: download, verify, then install from the verified file and re-install with `--force` to upgrade. Either works; the plan should pick one and test it.
7. **The repository is already public.** The raw `install.sh` URL works as soon as the file is on `main`. Everything in the history is public too, including commits from before Sheru that are unrelated to it. That is worth settling before the install command is shared widely.
8. **Phase it.** Sections 5 and 6 together are a large first step: an installer with a mock release server and failure tests for each case. A smaller first release is enough to start: CI on pull requests, a release workflow that builds and tests the wheels and attaches them with `SHA256SUMS`, and an installer tested against a local folder of wheels. PyPI, Homebrew and Windows follow.
9. **No personal names in public files.** The plan's checklist is addressed to the maintainer by name. In the repository it says "the maintainer".

## Decisions

Made with the maintainer on 2026-12-27, after the review.

- **The package users install stays `sheru-cli`.** It matches the four layers the repository teaches, users type it only to install, upgrade and uninstall, and the name is free on PyPI. `sheru` on PyPI is an unrelated project, so the docs never say `pip install sheru` or `uvx sheru`.
- **Phase 1 installs from git; PyPI is not needed for it.** `install.sh` installs uv if it is missing, then runs `uv tool install "sheru-cli @ git+https://github.com/navacron/sheru@TAG#subdirectory=packages/sheru-cli"`, where TAG is the newest version tag, or `main` until the first tag exists. Git checks the content it downloads, so there are no release files or checksums to manage yet. The cost is that users need `git`. `uv tool upgrade sheru-cli` follows the branch for a branch install, checked with a new commit; a tag install stays on its tag until the installer is run again.
- **Built in phase 1:** `install.sh`; [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), which runs lint and the offline tests with Python 3.12 and 3.14, then ShellCheck and a real install of the commit under test: on Ubuntu for pull requests, and on Ubuntu and macOS after a merge to `main`, because macOS runners queued so long on the first pull request that GitHub cancelled them unstarted; [`tests/test_install.py`](../../tests/test_install.py); and the README's install section.
- **Checked on macOS with Bash 3.2:** a first install; installing again; refusing a `sheru` that another program installed; refusing native Windows with advice to use WSL; a version that does not exist; a repository that cannot be reached; a clean home folder with no uv, where uv was installed first; and uninstalling, which kept the settings. ShellCheck is clean.
- **Later phases:** GitHub releases with wheels and `SHA256SUMS`, then PyPI with Trusted Publishing, as planned below. When PyPI comes, all four names are uploaded in the same release, and the internal dependencies are pinned.

## The plan

### Scope

- **First:** CI; release wheels with checksums on GitHub Releases; `install.sh` for macOS (Apple Silicon) and Linux (x86_64), and Windows through WSL; upgrade and uninstall instructions; clean-environment tests.
- **Then:** PyPI, after the maintainer verifies the names and sets up Trusted Publishing.
- **Later:** Intel macOS and Linux ARM64 tests; a Homebrew tap if useful; native Windows after compatibility work.
- **Never:** bundling model weights, replacing the Python workspace, changing the system Python, needing `sudo`, or setting up anyone's model keys.

### Packaging

- Keep Hatchling and the workspace. Do not add a fifth package to work around it.
- One version for all four packages. Release metadata pins the internal dependencies to it (`sheru-ai==0.1.0`), and a test checks that the tag, the manifests, the wheels' metadata and `sheru --version` agree.
- Give each package a summary, license, project URL and, where it has one, README.
- Build with `uv build --all-packages`; check that each wheel holds only its package, and install the four wheels in a clean environment outside the checkout before releasing them.

### GitHub releases

For each version, the release workflow attaches the four wheels, their source archives, `SHA256SUMS` generated from those exact files, and release notes with the install command. It never replaces a file in a published release: a fix is a new patch version.

### `install.sh`

At the repository root, readable, using only `bash`, `curl`, `uname` and a SHA-256 tool (`shasum -a 256` on macOS, `sha256sum` on Linux). It runs under macOS's own Bash 3.2.

1. Check the system: macOS, Linux or WSL; anything else stops with a clear message.
2. Find uv, or install it with Astral's official installer, pinned to a tested version, and use it from this same process without relying on a new shell.
3. Find the release: the latest stable one from the GitHub API, or `SHERU_VERSION=v0.1.0`. Missing releases, rate limits and network errors each get a clear message.
4. Download the four wheels and `SHA256SUMS` from that one release into a temporary folder, removed on exit, and verify them.
5. Install with `uv tool install --python 3.12`, all four wheels given explicitly, so no lookalike package from an index can be chosen.
6. Run the installed `sheru --version`, and say what to do next: `sheru` (which sets up a model the first time) and `sheru doctor`. If `~/.local/bin` is not on PATH, say to run `uv tool update-shell` and open a new terminal. The installer never edits shell startup files itself.

It never uses `sudo`, downloads models, asks for keys, changes project files or calls a model. Run again, it upgrades or reinstalls. If a `sheru` command already exists that this installer did not make, it stops and says so rather than replacing it. Uninstalling is `uv tool uninstall sheru-cli`, which keeps settings, keys and sessions; removing those is a separate, deliberate step.

### Continuous integration

`.github/workflows/ci.yml`, on pull requests and pushes to `main`:

- macOS and Ubuntu, Python 3.12 and 3.14.
- `uv sync --locked`, ruff, and the offline tests.
- Build the four wheels, install them in a temporary tool folder, and run `sheru --version`, `sheru --help` and `sheru -p` against the scripted model the tests already use, from a folder outside the repository.
- `bash -n` and ShellCheck on `install.sh`, and the installer run against a local folder of wheels, including a bad checksum and a missing file.
- No secrets and no model calls in any job.

### Release workflow

`.github/workflows/release.yml`, on a version tag such as `v0.1.0`, with a manual dry run that builds without publishing:

1. Check out the tag, and check that it matches every package version.
2. Run the offline tests, build the wheels, and test those exact files on macOS and Linux.
3. Write `SHA256SUMS` and create the GitHub release. Only this job may write to the repository's contents.
4. Publish to PyPI only from a separate job in a protected `pypi` environment, with Trusted Publishing, after the maintainer approves it. Only that job gets an OIDC token.

Actions are pinned to reviewed commits. No tokens are stored in the repository.

### PyPI

Publish all four, so `uv tool install sheru-cli` brings the other three. Use Trusted Publishing with a GitHub environment named `pypi`. Try TestPyPI first if useful, but do not tell users to mix package indexes. The README shows the PyPI command only after an install from PyPI has been tested.

### Windows and Homebrew, later

Native Windows needs work first: the `bash` tool, process groups and signals, paths, file permissions, the terminal and the clipboard ([architecture](../specs/01-architecture.md) leaves it out of version 1). Until then, Windows users run the same installer inside WSL 2. A Homebrew tap would be a separate repository, and the docs claim `brew install` only once a formula is published.

### README

The main "Install" section becomes the one-command install, with pinned-version and read-first variants, a support table (macOS, Linux and WSL as tested; native Windows not yet), upgrade, uninstall and troubleshooting. "Learn from source" keeps the clone, `uv run` and chapter instructions. The README describes only what has been tested.

## What only the maintainer can do

These steps use the maintainer's accounts. They are not delegated.

**The first GitHub release**

- [ ] Review the branch's changes and CI results; check that no secrets or logs are committed.
- [ ] In the repository's settings, check that Actions is enabled, and that workflow permissions stay read-only by default.
- [ ] Choose the first version (0.1.0), merge, and only when ready to publish:

  ```bash
  git switch main && git pull --ff-only
  git tag -a v0.1.0 -m "Sheru v0.1.0"
  git push origin v0.1.0
  ```

  Never move or reuse a tag that has been published.
- [ ] Watch the release workflow, check the release and its checksums, and try the installer in a fresh account or virtual machine, including upgrade and uninstall, before sharing it.

**PyPI, once**

- [ ] Create a PyPI account with two-factor authentication.
- [ ] Create a `pypi` environment in the repository's settings, limited to version tags.
- [ ] On PyPI, add a pending Trusted Publisher for each of the four names: owner `navacron`, repository `sheru`, workflow `release.yml`, environment `pypi`.
- [ ] Approve the publishing job, check the four PyPI pages, and test `uv tool install sheru-cli` in a clean environment. Then add it to the README.

No PyPI password, token or recovery code is ever shared with an assistant, and none is needed: Trusted Publishing uses none.

## Done means

- The developer workflow and the offline tests still pass.
- Four wheels at one version, installed and run outside the checkout, from any folder.
- The installer tested on macOS and Linux, including repeat install, upgrade, uninstall that keeps settings, a bad checksum and a missing release; WSL described as tested or not, accurately.
- The release workflow ready, with publishing gated on approval.
- Documentation that claims only what has been tested.
- A report of what is left to the maintainer, what was not tested, and the exact commands to publish.
