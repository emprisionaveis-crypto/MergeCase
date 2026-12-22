from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import __version__
from .gitops import Conflict, GitError, demo, preview, scan
from .messages import display, hint


def parse_args(argv):
    # Read --lang before formatting help, on either side of the subcommand.
    language = argparse.ArgumentParser(prog="mergecase", add_help=False, allow_abbrev=False)
    language.add_argument("--lang", default="en", choices=("en", "pt-BR", "pt"))
    selected, _ = language.parse_known_args(argv)
    pt = selected.lang != "en"

    def tr(en, br):
        return br if pt else en

    class Parser(argparse.ArgumentParser):
        def format_help(self):
            output = super().format_help()
            return output.replace("usage: ", "Uso: ", 1) if pt else output

    def parser_options(description, example):
        return dict(
            add_help=False, allow_abbrev=False, description=description,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=tr("Try it", "Exemplo") + "\n  " + example + (" --lang pt-BR" if pt else ""),
        )

    def common(p):
        p._optionals.title = tr("Options", "Opções")
        p._positionals.title = tr("Arguments", "Argumentos")
        p.add_argument("-h", "--help", action="help", help=tr("Show this help.", "Mostrar esta ajuda."))
        p.add_argument("--lang", choices=("en", "pt-BR", "pt"), default=argparse.SUPPRESS,
                       help=tr("Choose a language. Default is en.", "Escolher o idioma. O padrão é en."))

    description = tr("Find file and folder names that can collide after a Git merge.",
                     "Encontre nomes de arquivos e pastas que podem entrar em conflito após o merge.")
    parser = Parser(prog="mergecase", **parser_options(description, "mergecase demo"))
    common(parser)
    parser.add_argument("--version", action="version", version=__version__,
                        help=tr("Show the version.", "Mostrar a versão."))
    sub = parser.add_subparsers(dest="action", required=True, title=tr("Commands", "Comandos"))

    def command(name, title, example):
        p = sub.add_parser(name, help=title, **parser_options(title, example))
        common(p)
        p.add_argument("--json", action="store_true",
                       help=tr("Print the report as JSON.", "Exibir o relatório em JSON."))
        p.add_argument("--strict", action="store_true",
                       help=tr("Fail even for issues already in the target.",
                               "Falhar também se o problema já existir no destino."))
        if name != "demo":
            p.add_argument("--repo", type=Path, default=Path.cwd(), metavar=tr("PATH", "PASTA"),
                           help=tr("Use a local Git repository. Defaults to the current folder.",
                                   "Usar um repositório local. O padrão é a pasta atual."))
        return p

    one = command("scan", tr("Check the names in one commit.", "Verificar os nomes em um commit."),
                  "mergecase scan HEAD")
    one.add_argument("rev", nargs="?", default="HEAD", metavar=tr("REV", "REVISÃO"),
                     help=tr("Commit, tag or branch. Defaults to HEAD.", "Commit, tag ou branch. O padrão é HEAD."))
    two = command("preview", tr("Simulate a merge and show where each issue came from.",
                                "Simular o merge e mostrar de onde veio cada problema."),
                  "mergecase preview main HEAD")
    two.add_argument("target", metavar=tr("TARGET", "DESTINO"),
                     help=tr("Branch that would receive the changes.", "Branch que receberia as mudanças."))
    two.add_argument("topic", nargs="?", default="HEAD", metavar=tr("TOPIC", "ORIGEM"),
                     help=tr("Changes to bring in. Defaults to HEAD.", "Mudanças a incluir. O padrão é HEAD."))
    command("demo", tr("Try a collision in a temporary repository. Expect exit code 1.",
                       "Ver uma colisão em um repositório temporário. O código de saída esperado é 1."),
            "mergecase demo")
    return parser.parse_args(argv), pt


def main(argv=None):
    args, pt = parse_args(argv)
    try:
        if args.action == "scan":
            report = scan(args.repo, args.rev)
        elif args.action == "preview":
            report = preview(args.repo, args.target, args.topic)
        else:
            report = demo()
        for f in report["findings"]:
            f["blocking"] = args.strict or f["origin"] not in ("both", "target")
            if pt:
                f["hint"] = hint(f["code"], [e["path"] for e in f["paths"]], pt=True)
        report["blocking"] = sum(f["blocking"] for f in report["findings"])
        status = int(report["blocking"] > 0)
    except (GitError, OSError, UnicodeError, subprocess.TimeoutExpired) as err:
        status = 3 if isinstance(err, Conflict) else 2
        message = err.pt if pt and isinstance(err, GitError) else str(err)
        if isinstance(err, FileNotFoundError) and err.filename == "git":
            message = ("Instale o Git e confira se o terminal reconhece o comando git."
                       if pt else "Install Git and check that your terminal can run git.")
        if isinstance(err, subprocess.TimeoutExpired):
            message = ("O Git não respondeu em 120 segundos. A verificação ficou incompleta."
                       if pt else "Git took longer than 120 seconds. The check did not finish.")
        report = {"mode": args.action, "error": message}
    report.update(schema=1, exit=status)
    if args.json:
        print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    elif "error" in report:
        print("MergeCase", report["error"], sep="  ", file=sys.stderr)
    else:
        display(report, pt=pt, example=args.action == "demo")
    return status


if __name__ == "__main__":
    sys.exit(main())
