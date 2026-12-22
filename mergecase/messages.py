"""Human-readable explanations for the checks. Rule codes are stable."""
from __future__ import annotations

import unicodedata


# English first, then Brazilian Portuguese. Keep the action close to the cause.
HINTS = {
    "DEVICE": (
        "Windows reserves this name even with an extension. Change the part before the first dot.",
        "O Windows reserva esse nome mesmo com extensão. Mude a parte antes do primeiro ponto.",
    ),
    "CHAR": (
        "Windows rejects a character in this name. Replace it with a dash or an underscore.",
        "O Windows não aceita um dos caracteres desse nome. Troque-o por um hífen ou sublinhado.",
    ),
    "TAIL": (
        "Windows may drop the last dot or space. Remove it from the name.",
        "O Windows pode ignorar o ponto ou espaço no fim do nome. Remova esse caractere.",
    ),
    "ENCODING": (
        "This name contains invalid UTF-8. Rename it on a system that can read the original bytes.",
        "O nome contém bytes inválidos em UTF-8. Renomeie o item em um sistema que consiga ler o nome original.",
    ),
    "FILE_ALIAS": (
        "Some disks treat these names as the same file. Give each file a distinct name.",
        "Alguns sistemas tratam esses nomes como o mesmo arquivo. Dê um nome distinto a cada um.",
    ),
    "DIR_ALIAS": (
        "These folders may appear as one. Use the same spelling throughout or give them distinct names.",
        "Essas pastas podem virar uma só. Padronize a grafia ou escolha nomes distintos para separá-las.",
    ),
    "FILE_DIR": (
        "A file and a folder may share the same path on disk. Rename one of them.",
        "Um arquivo e uma pasta podem ocupar o mesmo caminho no disco. Renomeie um deles.",
    ),
}

ORIGINS = {
    "combined": ("Only in the merge", "Só no merge"),
    "target": ("Already in the target branch", "Já existia na branch de destino"),
    "topic": ("From the incoming branch", "Veio da branch que você quer incluir"),
    "both": ("Already in both branches", "Já existia nas duas branches"),
    "scan": ("In this commit", "Neste commit"),
}


def hint(code, names, pt=False):
    if code == "FILE_ALIAS":
        if len({unicodedata.normalize("NFC", p) for p in names}) == 1:
            return ("Os nomes usam formas diferentes do mesmo texto em Unicode. Mude um dos nomes."
                    if pt else "The names encode the same text in different Unicode forms. Rename one file.")
        if len({p.lower() for p in names}) == 1:
            return ("Esses nomes só diferem nas maiúsculas e minúsculas. Renomeie um dos arquivos."
                    if pt else "These names match on a case-insensitive disk. Rename one file.")
    return HINTS[code][pt]


def summary(count, blocking, pt=False):
    if count == 0:
        return "Nenhum problema de nome encontrado." if pt else "No path issues found."
    if pt:
        found = "1 problema" if count == 1 else f"{count} problemas"
        if not blocking:
            return f"Nenhum problema novo. O destino já tinha {found}."
        if blocking == count:
            return f"A verificação falhou com {found}."
        return (f"A verificação falhou com {count} problemas. " +
                ("Só um é novo." if blocking == 1 else f"{blocking} são novos."))
    found = "1 issue" if count == 1 else f"{count} issues"
    if not blocking:
        return f"{found} already in the target. No new issues."
    if blocking == count:
        return f"Check failed with {found}."
    return f"Check failed. {blocking} of {count} issues " + ("is new." if blocking == 1 else "are new.")


def display(report, pt=False, example=False):
    if report["mode"] == "preview":
        print("O Git simulou o merge sem conflitos." if pt else "Git simulated a clean merge.")
    for item in report["findings"]:
        origin = ORIGINS[item["origin"]][pt]
        print(f'\n{origin}  [{item["code"]}]')
        for entry in item["paths"]:
            name = entry["path"] + ("/" if entry["kind"] == "dir" else "")
            # Escape control characters. Show distinct encodings even for identical glyphs.
            shown = ascii(name) if len(item["paths"]) > 1 else repr(name)
            print(f"  {shown}")
        if example and item["code"] == "FILE_ALIAS":
            print("  Se o sistema não distingue 'G' de 'g', esses nomes coincidem."
                  if pt else "  If the file system treats 'G' and 'g' alike, these names collide.")
            print("  Uma saída é renomear 'guide.md' para 'Setup.md'."
                  if pt else "  Try renaming 'guide.md' to 'Setup.md'.")
        else:
            print("  " + item["hint"])
    if report["findings"]:
        print()
    if example and report["blocking"] == 1:
        print("O exemplo termina com código 1 porque encontrou a colisão."
              if pt else "The demo exits with code 1 because it found the collision.")
    else:
        print(summary(len(report["findings"]), report["blocking"], pt))
