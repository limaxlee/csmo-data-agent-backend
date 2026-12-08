# Writes image tags into the data agent's settings files
# (deploy/argocd/environments/<environment>/data-agent.yaml).
#
# Used by the GitHub Actions workflows "Publish" (in each of the four repos)
# and "Copy production to stage" (in the backend repo). They run the copy of
# this file that is on branch master of the backend repo.
# Guide: docs/data-agent-github-actions-2026-12-07.md
#
#   python3 set_image_tag.py show <file>
#   python3 set_image_tag.py set  <file> <program> <tag>
#   python3 set_image_tag.py copy <from file> <to file> <programs> [--allow-older]
#
# <program> is the name of a block in the file: backend, frontend, mongodbMcp
# or milvusMcp. <programs> is "all", or several of them with commas between.
# "copy" gives the second file the tags of the first one.
#
# Only the  tag: "..."  line of a block is changed. Every other line, and
# every comment, stays as it is. Needs nothing but Python 3.6 or newer.

import io
import os
import re
import sys

PROGRAMS = ["backend", "frontend", "mongodbMcp", "milvusMcp"]

TAG_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")
DATED_TAG_PATTERN = re.compile(r"^(\d{4}\.\d{2}\.\d{2})-")
TAG_LINE_PATTERN = re.compile(r"""^(\s+)tag:[ \t]*(?:"([^"]*)"|'([^']*)'|([^\s#]*))(.*)$""")


class TagError(Exception):
    pass


def read_lines(path):
    # newline="" keeps the line endings of the file exactly as they are.
    with io.open(path, "r", encoding="utf-8", newline="") as file:
        return file.read().splitlines(True)


def write_lines(path, lines):
    with io.open(path, "w", encoding="utf-8", newline="") as file:
        file.write("".join(lines))


def find_tag_line(lines, program, path):
    """Returns the index of the tag line directly below `<program>:`."""
    start = None
    for index, line in enumerate(lines):
        if re.match(r"^" + re.escape(program) + r":\s*(#.*)?$", line.rstrip("\r\n")):
            start = index
            break
    if start is None:
        raise TagError(f"{path}: there is no block '{program}:'")

    child_indent = None
    for index in range(start + 1, len(lines)):
        text = lines[index].rstrip("\r\n")
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        if not text.startswith((" ", "\t")):
            break  # the next block starts here
        indent = len(text) - len(text.lstrip())
        if child_indent is None:
            child_indent = indent
        if indent == child_indent and TAG_LINE_PATTERN.match(text):
            return index
    raise TagError(f"{path}: the block '{program}:' has no line 'tag:'")


def get_tag(lines, program, path):
    match = TAG_LINE_PATTERN.match(lines[find_tag_line(lines, program, path)].rstrip("\r\n"))
    return next((group for group in match.groups()[1:4] if group is not None), "")


def set_tag(lines, program, tag, path):
    """Changes the tag of one program. Returns the tag that was there before."""
    if not TAG_PATTERN.match(tag):
        raise TagError(f"'{tag}' is not a valid image tag")
    index = find_tag_line(lines, program, path)
    text = lines[index].rstrip("\r\n")
    ending = lines[index][len(text):]
    match = TAG_LINE_PATTERN.match(text)
    old_tag = next((group for group in match.groups()[1:4] if group is not None), "")
    lines[index] = f'{match.group(1)}tag: "{tag}"{match.group(5)}{ending}'
    return old_tag


def is_older(tag, other_tag):
    """True when both tags start with a date and the date of `tag` is the earlier one."""
    date = DATED_TAG_PATTERN.match(tag)
    other_date = DATED_TAG_PATTERN.match(other_tag)
    if not date or not other_date:
        return False
    return date.group(1) < other_date.group(1)


def parse_programs(text):
    if text.strip() == "all":
        return list(PROGRAMS)
    programs = [name.strip() for name in text.split(",") if name.strip()]
    unknown = [name for name in programs if name not in PROGRAMS]
    if unknown or not programs:
        raise TagError(f"'{text}' is not 'all' and not a list of: {', '.join(PROGRAMS)}")
    return programs


def show(path):
    lines = read_lines(path)
    for program in PROGRAMS:
        print(f"{program:<11} {get_tag(lines, program, path) or '(empty)'}")


def set_one(path, program, tag):
    if program not in PROGRAMS:
        raise TagError(f"'{program}' is not one of: {', '.join(PROGRAMS)}")
    lines = read_lines(path)
    old_tag = set_tag(lines, program, tag, path)
    if old_tag == tag:
        print(f"{program:<11} already {tag}")
        return
    write_lines(path, lines)
    print(f"{program:<11} {old_tag or '(empty)'} -> {tag}")


def place_of(path):
    """The name of the folder the file is in: "production" or "stage"."""
    return os.path.basename(os.path.dirname(os.path.abspath(path))) or path


def copy(source_path, target_path, programs_text, allow_older):
    """Gives the target file the tags that the source file has."""
    programs = parse_programs(programs_text)
    source = place_of(source_path)
    target = place_of(target_path)
    source_lines = read_lines(source_path)
    target_lines = read_lines(target_path)

    # Look at everything first, so that either all programs change or none.
    changes = []
    problems = []
    for program in programs:
        source_tag = get_tag(source_lines, program, source_path)
        target_tag = get_tag(target_lines, program, target_path)
        if not source_tag:
            problems.append(f"{program}: {source} has no tag")
        elif is_older(source_tag, target_tag) and not allow_older:
            problems.append(
                f"{program}: {source} has {source_tag}, which is older than the {target_tag} of {target}"
            )
        changes.append((program, target_tag, source_tag))
    if problems:
        raise TagError(
            "Nothing was changed.\n  " + "\n  ".join(problems)
            + "\nIf an older version is what you want, tick 'Allow going back to an older version'."
        )

    for program, target_tag, source_tag in changes:
        if target_tag == source_tag:
            print(f"{program:<11} unchanged ({source_tag})")
            continue
        set_tag(target_lines, program, source_tag, target_path)
        print(f"{program:<11} {target_tag or '(empty)'} -> {source_tag}")
    write_lines(target_path, target_lines)


def main(arguments):
    try:
        if len(arguments) == 2 and arguments[0] == "show":
            show(arguments[1])
        elif len(arguments) == 4 and arguments[0] == "set":
            set_one(arguments[1], arguments[2], arguments[3])
        elif len(arguments) in (4, 5) and arguments[0] == "copy":
            if len(arguments) == 5 and arguments[4] != "--allow-older":
                raise TagError(f"unknown option '{arguments[4]}'")
            copy(arguments[1], arguments[2], arguments[3], len(arguments) == 5)
        else:
            raise TagError(
                "usage: set_image_tag.py show <file> | set <file> <program> <tag> | "
                "copy <from file> <to file> <programs> [--allow-older]"
            )
    except (TagError, IOError) as error:
        print(f"set_image_tag.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
