"""Read commit trees and simulate a default merge with a disposable object store."""
from __future__ import annotations
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from .paths import analyze, classify


class GitError(Exception):
    def __init__(self, en, pt=None):
        super().__init__(en)
        self.pt = pt or en


class Conflict(GitError):
    pass


def git(folder, *args, merging=False, data=None):
    # Avoid inheriting GIT_DIR, config overrides, templates and alternate object stores.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ATTR_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    if args[0] == "commit-tree":  # only the throwaway demo
        for role in ("AUTHOR", "COMMITTER"):
            env["GIT_" + role + "_NAME"] = "MergeCase demo"
            env["GIT_" + role + "_EMAIL"] = "demo@example.invalid"
            env["GIT_" + role + "_DATE"] = "2000-01-01T00:00:00+0000"
    p = subprocess.run(["git", "--no-pager", *args], cwd=folder, env=env,
                       input=b"" if data is None else data, capture_output=True, timeout=120)
    if merging and p.returncode == 1:
        raise Conflict(
            "Git found a merge conflict. Resolve it before checking the merged paths.",
            "O Git encontrou um conflito no merge. Resolva o conflito antes de verificar os nomes.",
        )
    if p.returncode:
        reason = p.stderr.decode("utf-8", "replace").strip()[:700]
        detail = repr(reason)[1:-1]
        if "not a git repository" in reason.lower() and args[0] == "rev-parse":
            raise GitError(
                "No Git repository here. Run inside one or pass --repo PATH.",
                "Não encontrei um repositório Git aqui. Entre na pasta dele ou use --repo PASTA.",
            )
        if args[0] == "rev-parse" and "--verify" in args:
            ref = repr(args[-1].removesuffix("^{commit}"))
            if "Needed a single revision" in reason:
                raise GitError(
                    f"Git could not resolve {ref}. Check the spelling and available branches with git branch -a.",
                    f"O Git não encontrou {ref}. Confira a grafia e veja as branches com git branch -a.",
                )
        raise GitError(f"git {args[0]} exited with code {p.returncode}. {detail}",
                       f"git {args[0]} terminou com o código {p.returncode}. {detail}")
    return p.stdout


def oid(data):
    name = data.strip()
    if not re.fullmatch(rb"[0-9a-f]{40}(?:[0-9a-f]{24})?", name):
        raise GitError("Git did not return a single object ID. Check your Git version.",
                       "O Git não retornou um único ID de objeto. Confira a versão do Git.")
    return name.decode("ascii")


def resolve(repo, rev):
    if not rev or rev.startswith("-"):
        raise GitError("Enter a commit, tag or branch name.", "Informe um commit, uma tag ou uma branch.")
    return oid(git(repo, "rev-parse", "--verify", "--end-of-options", rev + "^{commit}"))


def check_tree(repo, revision):
    raw = git(repo, "ls-tree", "-rz", "--name-only", "--full-tree", revision)
    return analyze(name for name in raw.split(b"\0") if name)


def scan(repo: Path, rev: str):
    commit = resolve(repo, rev)
    return {"mode": "scan", "commit": commit, "findings": classify(check_tree(repo, commit))}


def preview(repo: Path, target: str, topic: str):
    a, b = resolve(repo, target), resolve(repo, topic)
    if git(repo, "rev-parse", "--is-shallow-repository").strip() != b"false":
        raise GitError("This clone has limited history. Use scan HEAD or run preview in a full clone.",
                       "Este clone tem histórico parcial. Use scan HEAD ou rode preview em um clone completo.")
    fmt = git(repo, "rev-parse", "--show-object-format").strip().decode("ascii")
    store = git(repo, "rev-parse", "--path-format=absolute", "--git-path", "objects").removesuffix(b"\n")
    if b"\n" in store or b"\r" in store or store.startswith(b'"'):
        raise GitError("Use a repository path without line breaks or a leading double quote.",
                       "Use um caminho sem quebras de linha ou aspas duplas no início.")
    with TemporaryDirectory(prefix="mergecase-") as tmp:
        git(tmp, "init", "--quiet", "--bare", "--template=", "--object-format=" + fmt)
        alt = Path(tmp) / "objects" / "info" / "alternates"
        alt.parent.mkdir(exist_ok=True)
        alt.write_bytes(store + b"\n")
        tree = oid(git(tmp, "merge-tree", "--write-tree", a, b, merging=True))
        current = check_tree(tmp, tree)
        rows = classify(current, check_tree(tmp, a), check_tree(tmp, b))
    return {"mode": "preview", "target": a, "topic": b, "tree": tree, "findings": rows}


def demo():
    """Three genuine commits, written in a temporary bare repository only."""
    with TemporaryDirectory(prefix="mergecase-example-") as tmp:
        git(tmp, "init", "--quiet", "--bare", "--template=")
        blob = git(tmp, "hash-object", "-w", "--stdin", data=b"demo\n").strip()
        empty = oid(git(tmp, "mktree"))
        base = oid(git(tmp, "commit-tree", empty, "-m", "Base"))

        def commit(name):
            entry = b"100644 blob " + blob + b"\t" + name + b"\0"
            tree = oid(git(tmp, "mktree", "-z", data=entry))
            return oid(git(tmp, "commit-tree", tree, "-p", base, "-m", "Add file"))

        return preview(Path(tmp), commit(b"Guide.md"), commit(b"guide.md"))
