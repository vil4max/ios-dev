#!/usr/bin/env python3
"""The local records behind /ios-dev:improve. Run it inside the project.

  records.py counts   counts from feedback.md, the test runs, the last run's steps and its
                      transcript: fixed words and numbers, never a line of any of them
  records.py save     checks <output>/improvements-draft.md for names, paths and code, and
                      adds it at the top of <output>/improvements.md; exit 1 lists what to
                      reword and saves nothing

Reads sdd-run's own record readers, so both agree on the format. Standard library only.
"""

import collections
import importlib.machinery
import importlib.util
import os
import re
import sys
import time

sys.dont_write_bytecode = True
PLUGIN = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
_loader = importlib.machinery.SourceFileLoader("sdd_run", os.path.join(PLUGIN, "bin", "sdd-run"))
sdd = importlib.util.module_from_spec(importlib.util.spec_from_loader("sdd_run", _loader))
_loader.exec_module(sdd)

TOOLS = ("Agent", "AskUserQuestion", "Bash", "BashOutput", "Edit", "EnterPlanMode", "ExitPlanMode",
         "Glob", "Grep", "Monitor", "Read", "Skill", "Task", "TaskOutput", "ToolSearch", "WebFetch",
         "WebSearch", "Write")


def read(path):
    try:
        with open(path, errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def tally(counter):
    return ", ".join("%s %d" % pair for pair in counter.most_common()) or "none"


def feedback_counts(out):
    entries = re.split(r"^(?=## )", read(os.path.join(out, "feedback.md")), flags=re.M)[1:]
    found = collections.Counter()
    for entry in entries:
        block = re.search(r"^Unplanned.*?(?=^Log)", entry, re.M | re.S)
        lines = re.findall(r"^- (?!not checked)(.+): \d+ at \S+$", block.group(0) if block else "", re.M)
        found.update(set(lines))
    yield "feedback entries: %d, of them stopped: %d" % (
        len(entries), sum("run stopped" in entry.split("\n", 1)[0] for entry in entries))
    for text, count in found.most_common():
        yield "  unplanned in %d of %d: %s" % (count, len(entries), text)


def run_counts(out):
    kinds = {}
    for record in sdd.run_records(out):
        name = record.get("kind") if record.get("kind") in ("full", "focused", "ui") else "other"
        word = sdd.EXIT_WORDS.get(record.get("status"), "red")
        kinds.setdefault((name, word), []).append(int(record.get("seconds") or 0))
    for (name, word), seconds in sorted(kinds.items()):
        yield "test runs kept, %s %s: %d, %ds" % (name, word, len(seconds), sum(seconds))


def step_counts(out):
    steps = {}
    for step in sdd.transcript_entries(os.path.join(out, "run", sdd.TIMELINE)) or []:
        if isinstance(step.get("seconds"), (int, float)):
            steps.setdefault("%s %s" % (step.get("step"), step.get("result")), []).append(step["seconds"])
    for name, seconds in steps.items():
        yield "last run, %s: %d, %ds" % (name, len(seconds), sum(seconds))


def thread_counts(label, entries):
    """One thread's API messages, tool calls and the size of what the tools returned."""
    names, calls, sizes, messages = {}, collections.Counter(), collections.Counter(), set()
    for entry in entries:
        if entry.get("type") == "assistant" and isinstance(entry.get("message"), dict):
            messages.add(entry["message"].get("id"))
        for item in sdd.content_items(entry):
            if item.get("type") == "tool_use" and item.get("id") not in names:
                name = item.get("name")
                names[item.get("id")] = name = name if name in TOOLS else (
                    "mcp" if str(name).startswith("mcp__") else "other")
                calls[name] += 1
            elif item.get("type") == "tool_result":
                sizes[names.get(item.get("tool_use_id"), "other")] += len(str(item.get("content") or ""))
    yield "transcript, %s: messages %d; calls: %s; result characters: %s" % (
        label, len(messages), tally(calls), tally(sizes))


def transcript_counts(out):
    """The last closed run's window: from its start to feedback.md's last write."""
    directory = os.path.join(out, "run")
    note = sdd.read_json(os.path.join(directory, "transcript.json")) or {}
    data = sdd.read_transcripts(directory, {"started": note.get("started")})
    if data is None:
        yield "transcript: no data"
        return
    end = time.time()
    if not sdd.run_active(directory) and os.path.exists(os.path.join(out, "feedback.md")):
        end = os.path.getmtime(os.path.join(out, "feedback.md"))
    if sdd.last_session_only(directory, data, note["started"]):
        yield "transcript: last session only"

    def window(entries):
        return [entry for stamp, entry in sdd.in_window(entries, note["started"]) if stamp <= end]

    yield from thread_counts("main", window(data["entries"]))
    kinds = {}
    for agent in data["agents"]:
        kinds.setdefault(agent["kind"], []).extend(window(agent["entries"]))
    for kind, entries in sorted(kinds.items()):
        if entries:
            yield from thread_counts(kind, entries)


def counts(out):
    if sdd.run_active(os.path.join(out, "run")):
        print("a run is active: its numbers are not final")
    for part in (feedback_counts, run_counts, step_counts, transcript_counts):
        try:
            for line in part(out):
                print(line)
        except Exception:  # noqa: BLE001 - the transcript format is internal to Claude Code
            print("%s: no data" % part.__name__.replace("_counts", ""))


# ---- the check before a text leaves
#
# Rule: a word that looks like a name (a capital inside a sentence, a capital or an
# underscore inside the word) passes only when the plugin's own files use it; every word of
# the project's own names (repository, remote, branch, features, schemes, bundles, people)
# is refused. Reason: the text is copied out of a company, and a list of forbidden names
# cannot know them all, while the plugin's own vocabulary is known. Accepted cost: some
# innocent sentences need rewording, and a name that is also a plugin word, or an unknown
# one that opens a sentence, is left to the reader.
PLUGIN_FILES = ("feedback.md", "improvements.md", "plan.md", "spec.md", "decisions.md", "retro.md",
                "rework.md", "test-edits.md", "run.json", "gate.json", "green.json", "timeline.jsonl",
                "transcript.json", "baseline.log", "focused.log", "tests.log")
WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
HUMP = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")


def plugin_text():
    texts, names = [], set(PLUGIN_FILES)
    for root, _, files in os.walk(PLUGIN):
        if os.sep + "evals" in root:
            continue
        for name in files:
            # The source repository's registry holds names that never ship.
            if name != "COMPONENTS.md" and not name.endswith(".pyc"):
                names.add(name)
                texts.append(read(os.path.join(root, name)))
    return "\n".join(texts), names


def project_words(top, out):
    """The words of the project's own names, lower case."""
    sources = [os.path.basename(top), os.path.basename(os.path.expanduser("~"))]
    for args in (["remote", "-v"], ["branch", "--format=%(refname:short)"], ["config", "user.name"],
                 ["config", "user.email"], ["log", "-n", "500", "--format=%an %ae"]):
        sources.append(sdd.git(args, top) or "")
    specs = os.path.join(out, "specs")
    sources += os.listdir(specs) if os.path.isdir(specs) else []
    for record in sdd.run_records(out):
        sources += [str(record.get("scheme") or "")] + [str(name) for name in record.get("bundles") or []]
    words = set()
    for token in re.findall(r"[A-Za-z0-9]+", " ".join(sources)):
        words.update([token.lower()] + [part.lower() for part in HUMP.findall(token)])
    # Every word of two letters or more: short keys (a bank's three letters, a ticket prefix)
    # name a project as well as long ones; plain English is taken out by the plugin's own words.
    return {word for word in words if len(word) > 1 and not word.isdigit()}


def problems(text, top, out):
    """What in TEXT may name the project, its code or its people."""
    own, files = plugin_text()
    vocabulary = set(WORD.findall(own))
    lower = {word.lower() for word in vocabulary}
    names = project_words(top, out) - lower
    found = []
    if "```" in text:
        found.append("a code block")
    if len(re.findall(r"^### P\d", text, re.M)) > 3:
        found.append("more than three proposals")
    if re.search(r"[^\W\d_A-Za-z]", text):
        found.append("a letter outside English: write it in plain English")
    for token in re.findall(r"\S*[@/\\]\S*", text):
        token = token.strip("`'\"*_.,;:()[]")
        if not (re.fullmatch(r"/ios-dev:[a-z-]+|\d+/\d+|<output>/((run|verify)/)?[a-z.-]+", token)
                or re.fullmatch(r"[A-Za-z][\w./-]*", token) and ".." not in token
                and os.path.exists(os.path.join(PLUGIN, token))):
            found.append("a path or an address: " + token)
    for token in re.findall(r"[\w+-]+\.[A-Za-z][A-Za-z0-9]{0,11}\b", text):
        if token not in files and token not in own:
            found.append("a file name or a member: " + token)
    for token in re.findall(r"\b(?!(?:AC|UTF|SHA|ISO)-)[A-Z][A-Z0-9]+-\d+\b", text):
        found.append("a ticket: " + token)
    # A ticket in lower or mixed case, unless the plugin's own files use that token.
    for token in re.findall(r"\b(?!(?:ac|utf|sha|iso)-)[a-z]{2,10}-\d+\b", text, re.I):
        if token.lower() not in own.lower():
            found.append("a ticket: " + token)
    for token in re.findall(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b", text):
        found.append("a commit: " + token)
    for match in WORD.finditer(text):
        word = match.group(0)
        starts = re.search(r"(^|\n|[.:!?|]\s|[-*#]\s|\d\.\s)[\s*`\"'(]*$", text[:match.start()])
        if {word.lower(), *(part.lower() for part in HUMP.findall(word))} & names:
            found.append("a word of the project's own names: " + word)
        elif word not in vocabulary and (
                re.search(r"[a-z0-9][A-Z]|_", word)
                or word[0].isupper() and not starts and word.lower() not in lower):
            found.append("reads as a name: " + word)
    return list(dict.fromkeys(found))


HEAD = ("# ios-dev improvements\n\nProposals for the plugin's maintainer, newest first. Neutral "
        "text only: no code, names or paths.\n\n")


def save(top, out):
    draft, path = os.path.join(out, "improvements-draft.md"), os.path.join(out, "improvements.md")
    text = read(draft).strip()
    if not text:
        sys.exit("records: write the text to %s first" % draft)
    found = problems(text, top, out)
    if found:
        sys.exit("records: not saved; reword these, then run save again:\n- " + "\n- ".join(found))
    old = read(path)
    old = old[len(HEAD):] if old.startswith(HEAD) else old
    with open(path, "w") as handle:
        handle.write("%s## %s\n\n%s\n%s" % (HEAD, time.strftime("%Y-%m-%d"), text, "\n" + old if old else ""))
    os.remove(draft)
    print("saved at the top of " + path)


def main():
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    top = sdd.git(["rev-parse", "--show-toplevel"], os.getcwd())
    out = sdd.output_dir(top) if top else None
    if command not in ("counts", "save"):
        sys.exit(__doc__)
    if not out:
        sys.exit("records: run it inside the project's git repository")
    if command == "counts":
        counts(out)
    else:
        save(top, out)


if __name__ == "__main__":
    main()
