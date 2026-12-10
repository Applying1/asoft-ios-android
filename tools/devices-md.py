#!/usr/bin/env python3
"""Writes DEVICES.md from devices.json (both at the repository's root).

devices.json is what the app reads; DEVICES.md is the same list in words, one folding list per guest.
Edit devices.json, then run this:

    python tools/devices-md.py            writes DEVICES.md
    python tools/devices-md.py --check    exit 1 when DEVICES.md is not what devices.json gives
    python tools/devices-md.py --stdout   prints it
"""
import json
import os
import sys

# guest key in devices.json, title, whether the guest uses the GPU (a GPU column), one line under the title
GUESTS = [
    ("ios27", "iOS 27 (native, experimental)", True,
     "Runs on the phone's own kernel interfaces, not in QEMU: a Snapdragon phone with an Adreno GPU."),
    ("ios26", "iOS 26", True, "Needs a GPU that passes the app's GPU check."),
    ("watch", "watchOS", True, "The same GPU check as iOS 26."),
    ("ios16", "iOS 16", False, "Does not use the GPU, so a row is about the chip alone."),
]
ALL = [g[0] for g in GUESTS]


def root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ").strip()


def sentence(note):
    note = note.strip()
    if not note:
        return ""
    note = note[0].upper() + note[1:]
    return note if note[-1] in ".!?" else note + "."


def gpu_name(gpu):
    # "Turnip Adreno (TM) 830" and "Adreno (TM) 830" are the same GPU on two drivers: the list shows the GPU
    name = gpu[len("Turnip "):] if gpu.lower().startswith("turnip ") else gpu
    return name.replace(" (TM)", "")


def count(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def render(data):
    rows = data["devices"]
    out = []
    out.append("# Tested phones")
    out.append("")
    out.append("The phones people have run a guest on, with what they saw. One list per guest: open the one you want.")
    out.append("A row is about a chip (SoC), so it also speaks for other phones with the same chip.")
    out.append("")
    for key, title, uses_gpu, about in GUESTS:
        mine = [r for r in rows if r["state"] == "works" and (not r.get("os") or key in r["os"])]
        out.append("<details>")
        out.append("<summary><b>%s</b>: %s</summary>" % (title, count(len(mine), "chip", "chips")))
        out.append("")
        out.append(about)
        out.append("")
        if not mine:
            out.append("No report yet.")
        elif uses_gpu:
            out.append("| Phone | SoC | GPU | What the reports say |")
            out.append("| --- | --- | --- | --- |")
            for r in mine:
                out.append("| %s | %s | %s | %s |" % (cell(r["phone"]), cell(r["soc"]), cell(gpu_name(r["gpu"])),
                                                     cell(sentence(r["note"]))))
        else:
            out.append("| Phone | SoC | What the reports say |")
            out.append("| --- | --- | --- |")
            for r in mine:
                out.append("| %s | %s | %s |" % (cell(r["phone"]), cell(r["soc"]), cell(sentence(r["note"]))))
        out.append("")
        out.append("</details>")
        out.append("")
    fails = [r for r in rows if r["state"] == "fails"]
    if fails:
        titles = dict((g[0], g[1].split(" (")[0]) for g in GUESTS)
        out.append("<details>")
        out.append("<summary><b>Not supported yet</b>: %s</summary>" % count(len(fails), "GPU family", "GPU families"))
        out.append("")
        out.append("A row without a SoC is a GPU family and covers every phone whose GPU name contains it.")
        out.append("")
        out.append("| GPU | SoC | Guests | Why |")
        out.append("| --- | --- | --- | --- |")
        for r in fails:
            guests = ", ".join(titles[k] for k in (r.get("os") or ALL))
            out.append("| %s | %s | %s | %s |" % (cell(r["gpu"]) or "any", cell(r["soc"]) or "any", guests,
                                                 cell(sentence(r["note"]))))
        out.append("")
        out.append("</details>")
        out.append("")
    out.append("## How a phone gets onto the list")
    out.append("")
    out.append("After a guest has run on a phone for at least ten minutes and the phone's chip is not on that guest's list as")
    out.append("working, the app offers a \"works\" report: a prefilled GitHub issue that you read and submit yourself. The")
    out.append("issue is added here and then closed. A phone of a family listed as not supported that does run still gets")
    out.append("the offer, and its report corrects the row.")
    out.append("")
    out.append("The app reads `devices.json` (same folder as this file). This page is written from it by")
    out.append("`tools/devices-md.py`: change the JSON, not this page.")
    return "\n".join(out) + "\n"


def main(argv):
    flags = [a for a in argv if a.startswith("--")]
    if len(flags) != len(argv) or len(flags) > 1 or (flags and flags[0] not in ("--check", "--stdout")):
        sys.stderr.write(__doc__)
        return 2
    with open(os.path.join(root(), "devices.json"), "rb") as f:
        text = render(json.loads(f.read().decode("utf-8")))
    target = os.path.join(root(), "DEVICES.md")
    if flags == ["--stdout"]:
        sys.stdout.write(text)
        return 0
    if flags == ["--check"]:
        with open(target, "rb") as f:
            same = f.read().decode("utf-8") == text
        if not same:
            sys.stderr.write("DEVICES.md is not what devices.json gives: run python tools/devices-md.py\n")
        return 0 if same else 1
    with open(target, "wb") as f:
        f.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
