#!/usr/bin/env python3
"""Checks that need no Godot: scripts, scenes, resource paths, data and story.

    python3 tools/check_project.py

Exit status 1 if anything is wrong. This is a safety net that catches common
mistakes early. It is not a GDScript compiler: the engine's own import and the
test suite in tests/ remain the real verification.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import godot_api as api  # noqa: E402
import simulate  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ERRORS: list[str] = []


def err(where: str, message: str) -> None:
    ERRORS.append(f"{where}: {message}")


def rel(path: str) -> str:
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def res_to_path(res: str) -> str:
    return os.path.join(ROOT, res[len("res://"):])


def files(pattern: str) -> list[str]:
    found = glob.glob(os.path.join(ROOT, pattern), recursive=True)
    return sorted(p for p in found if f"{os.sep}.godot{os.sep}" not in p)


def load_json(path: str):
    try:
        with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as problem:
        err(path, f"cannot read JSON: {problem}")
        return {}


# ==========================================================================
# GDScript
# ==========================================================================
TOKEN = re.compile(r'''
    (?P<comment>\#[^\n]*)
  | (?P<string>[&^]?(?:"""(?:.|\n)*?"""|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))
  | (?P<number>0x[0-9a-fA-F_]+|\d[\d_]*(?:\.\d+)?(?:e[+-]?\d+)?|\.\d+)
  | (?P<name>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<node>\$(?:"[^"\n]*"|[A-Za-z0-9_/]+))
  | (?P<op>:=|->|==|!=|<=|>=|\+=|-=|\*=|/=|\.\.|&&|\|\||\*\*|<<|>>|[-+*/%=<>!&|^~.,:;()\[\]{}@])
  | (?P<newline>\n)
  | (?P<space>[ \t\r\\]+)
  | (?P<other>.)
''', re.X)

OPENERS = {"(": ")", "[": "]", "{": "}"}


@dataclass
class Tok:
    kind: str
    text: str
    line: int


@dataclass
class Line:
    number: int
    indent: int
    tokens: list[Tok]


@dataclass
class Func:
    name: str
    minimum: int
    maximum: int
    static: bool
    returns: str
    params: list[tuple[str, str]]
    body: list[Line] = field(default_factory=list)
    line: int = 0


@dataclass
class Script:
    path: str
    extends: str = "RefCounted"
    consts: dict = field(default_factory=dict)      # name -> preload path or None
    vars: dict = field(default_factory=dict)        # name -> type text
    signals: dict = field(default_factory=dict)     # name -> argument count
    funcs: dict = field(default_factory=dict)       # name -> Func
    enums: dict = field(default_factory=dict)       # name -> members
    exports: set = field(default_factory=set)


def logical_lines(path: str) -> list[Line]:
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    raw = source.split("\n")
    lines: list[Line] = []
    current: list[Tok] = []
    stack: list[str] = []
    number = 1
    for match in TOKEN.finditer(source):
        kind = match.lastgroup
        text = match.group()
        if kind == "newline":
            if not stack and current:
                lines.append(_make_line(path, raw, current))
                current = []
            number += 1
            continue
        if kind in ("comment", "space"):
            continue
        if kind == "other":
            err(f"{rel(path)}:{number}", f"unexpected character {text!r}")
            continue
        if kind == "op" and text in OPENERS:
            stack.append(OPENERS[text])
        elif kind == "op" and text in OPENERS.values():
            if not stack or stack.pop() != text:
                err(f"{rel(path)}:{number}", f"unbalanced {text!r}")
        current.append(Tok(kind, text, number))
        number += text.count("\n")
    if current:
        lines.append(_make_line(path, raw, current))
    if stack:
        err(rel(path), f"file ends with unclosed bracket, expected {stack[-1]!r}")
    return lines


def _make_line(path: str, raw: list[str], tokens: list[Tok]) -> Line:
    first = raw[tokens[0].line - 1]
    lead = first[:len(first) - len(first.lstrip(" \t"))]
    if " " in lead:
        err(f"{rel(path)}:{tokens[0].line}", "indented with spaces instead of tabs")
    return Line(tokens[0].line, lead.count("\t"), tokens)


def split_commas(tokens: list[Tok]) -> list[list[Tok]]:
    parts: list[list[Tok]] = [[]]
    depth = 0
    for tok in tokens:
        if tok.text in OPENERS:
            depth += 1
        elif tok.text in OPENERS.values():
            depth -= 1
        if tok.text == "," and depth == 0:
            parts.append([])
        else:
            parts[-1].append(tok)
    return [p for p in parts if p]


def matching(tokens: list[Tok], start: int) -> int:
    depth = 0
    for index in range(start, len(tokens)):
        if tokens[index].text in OPENERS:
            depth += 1
        elif tokens[index].text in OPENERS.values():
            depth -= 1
            if depth == 0:
                return index
    return len(tokens) - 1


def string_value(tok: Tok) -> str:
    text = tok.text.lstrip("&^")
    return text[1:-1]


def parse_script(path: str) -> Script:
    script = Script(path)
    current: Func | None = None
    for line in logical_lines(path):
        tokens = line.tokens
        if line.indent > 0:
            if current is not None:
                current.body.append(line)
            else:
                err(f"{rel(path)}:{line.number}", "indented line outside any function")
            continue
        current = None
        i = 0
        exported = False
        while i < len(tokens) and tokens[i].text == "@":
            exported = exported or tokens[i + 1].text.startswith("export")
            i += 2
            if i < len(tokens) and tokens[i].text == "(":
                i = matching(tokens, i) + 1
        if i >= len(tokens):
            continue
        static = tokens[i].text == "static"
        if static:
            i += 1
        word = tokens[i].text
        rest = tokens[i + 1:]
        if word == "extends":
            script.extends = string_value(rest[0]) if rest[0].kind == "string" else rest[0].text
        elif word == "class_name":
            pass
        elif word == "const":
            name = rest[0].text
            target = None
            for j, tok in enumerate(rest):
                if tok.text == "preload" and j + 2 < len(rest) and rest[j + 2].kind == "string" and j <= 3:
                    target = string_value(rest[j + 2])
            _declare(script, path, line, name)
            script.consts[name] = target
        elif word == "var":
            name = rest[0].text
            _declare(script, path, line, name)
            script.vars[name] = _declared_type(script, rest)
            if exported:
                script.exports.add(name)
        elif word == "signal":
            name = rest[0].text
            count = 0
            if len(rest) > 1 and rest[1].text == "(":
                count = len(split_commas(rest[2:matching(rest, 1)]))
            _declare(script, path, line, name)
            script.signals[name] = count
        elif word == "enum":
            name = rest[0].text
            members = [p[0].text for p in split_commas(rest[2:matching(rest, 1)])]
            _declare(script, path, line, name)
            script.enums[name] = members
        elif word == "func":
            name = rest[0].text
            close = matching(rest, 1)
            params = []
            minimum = 0
            for part in split_commas(rest[2:close]):
                kind = part[2].text if len(part) > 2 and part[1].text == ":" else ""
                params.append((part[0].text, kind))
                if not any(t.text in ("=", ":=") for t in part):
                    minimum += 1
            returns = ""
            tail = close + 1
            if tail < len(rest) and rest[tail].text == "->":
                returns = rest[tail + 1].text
            current = Func(name, minimum, len(params), static, returns, params, line=line.number)
            _declare(script, path, line, name)
            script.funcs[name] = current
            # A body written on the same line as the header.
            for j in range(tail, len(rest)):
                if rest[j].text == ":" and j + 1 < len(rest):
                    current.body.append(Line(line.number, 1, rest[j + 1:]))
                    break
        else:
            err(f"{rel(path)}:{line.number}", f"unexpected top-level statement starting with {word!r}")
    return script


def _declare(script: Script, path: str, line: Line, name: str) -> None:
    for table in (script.consts, script.vars, script.signals, script.funcs, script.enums):
        if name in table:
            err(f"{rel(path)}:{line.number}", f"{name!r} is declared twice")


def _declared_type(script: Script, rest: list[Tok]) -> str:
    if len(rest) > 2 and rest[1].text == ":":
        return rest[2].text
    if len(rest) > 2 and rest[1].text == ":=":
        return _value_type(rest[2:])
    return ""


def _value_type(value: list[Tok]) -> str:
    if len(value) >= 3 and value[0].kind == "name" and value[1].text == "." and value[2].text == "new":
        return value[0].text
    return ""


class Project:
    def __init__(self) -> None:
        self.scripts: dict[str, Script] = {}
        for path in files("scripts/**/*.gd") + files("tests/**/*.gd"):
            self.scripts["res://" + rel(path)] = parse_script(path)
        self.autoloads: dict[str, str] = {}
        self.project_text = open(os.path.join(ROOT, "project.godot"), encoding="utf-8").read()
        for name, path in re.findall(r'^(\w+)="\*(res://[^"]+)"', self.project_text, re.M):
            self.autoloads[name] = path

    # -- inheritance ---------------------------------------------------------
    def chain(self, script: Script) -> tuple[list[Script], str]:
        found = [script]
        base = script.extends
        while base.startswith("res://"):
            parent = self.scripts.get(base)
            if parent is None:
                err(rel(script.path), f"extends missing script {base}")
                return found, "Object"
            found.append(parent)
            base = parent.extends
        return found, base

    def lookup(self, script: Script, name: str):
        """(kind, value, owner) of a member of `script`, or None."""
        chain, native = self.chain(script)
        for owner in chain:
            for kind, table in (("func", owner.funcs), ("var", owner.vars), ("const", owner.consts),
                                ("signal", owner.signals), ("enum", owner.enums)):
                if name in table:
                    return kind, table[name], owner
        if name in api.members(native):
            return "native", None, None
        return None


def check_members(project: Project) -> None:
    for script in project.scripts.values():
        chain, native = project.chain(script)
        if native not in api.CLASSES:
            err(rel(script.path), f"base class {native} is not in tools/godot_api.py")
            continue
        own = list(script.vars) + list(script.consts) + list(script.signals) + list(script.enums)
        for name in own:
            if name in api.members(native):
                err(rel(script.path), f"{name!r} is already a member of {native}")
            if any(name in p.vars or name in p.consts or name in p.signals for p in chain[1:]):
                err(rel(script.path), f"{name!r} is already declared in a parent script")
        for name, func in script.funcs.items():
            if name in api.members(native) and name not in api.VIRTUALS:
                err(f"{rel(script.path)}:{func.line}", f"func {name!r} overrides a native member of {native}")
            for parent in chain[1:]:
                if name in parent.funcs:
                    base = parent.funcs[name]
                    if (base.minimum, base.maximum) != (func.minimum, func.maximum):
                        err(f"{rel(script.path)}:{func.line}", f"override of {name!r} changes its parameters")


class Body:
    """Walks one function body: scopes, names, calls and member access."""

    def __init__(self, project: Project, script: Script, func: Func) -> None:
        self.project = project
        self.script = script
        self.func = func
        self.chain, self.native = project.chain(script)
        self.special = api.SPECIAL_TYPES.get(os.path.basename(script.path), {})

    def where(self, tok: Tok) -> str:
        return f"{rel(self.script.path)}:{tok.line}"

    # -- types -----------------------------------------------------------------
    def script_of_type(self, type_name: str, name: str) -> Script | None:
        for owner in self.chain:
            target = owner.consts.get(type_name)
            if target and target.endswith(".gd"):
                return self.project.scripts.get(target)
        if type_name in ("", "Node", "Node2D", "Area2D") and name in self.special:
            return self.project.scripts.get(self.special[name])
        return None

    def script_of_name(self, name: str, scopes: list) -> Script | None:
        for _, names in reversed(scopes):
            if name in names:
                return self.script_of_type(names[name], name)
        for owner in self.chain:
            if name in owner.vars:
                return self.script_of_type(owner.vars[name], name)
            target = owner.consts.get(name)
            if target and target.endswith(".gd"):
                return self.project.scripts.get(target)
        if name in self.project.autoloads:
            return self.project.scripts.get(self.project.autoloads[name])
        return self.script_of_type("", name)

    def known(self, name: str) -> bool:
        if name in api.KEYWORDS or name in api.GLOBALS or name in api.TYPES or name in api.CLASSES \
                or name in self.project.autoloads:
            return True
        if api.GLOBAL_CONSTANT.match(name):
            return True
        for owner in self.chain:
            if name in owner.vars or name in owner.consts or name in owner.signals \
                    or name in owner.funcs or name in owner.enums:
                return True
        return name in api.members(self.native)

    # -- walking ---------------------------------------------------------------
    def walk(self) -> None:
        scopes = [(0, {name: kind for name, kind in self.func.params})]
        pending = None
        for line in self.func.body:
            while len(scopes) > 1 and scopes[-1][0] > line.indent:
                scopes.pop()
            if pending and line.indent > pending[0]:
                scopes.append((line.indent, {pending[1]: pending[2]}))
            pending = None
            tokens = line.tokens
            temporary: dict[str, str] = {}
            declared = None
            for i, tok in enumerate(tokens):
                if tok.text == "var" and i + 1 < len(tokens):
                    name = tokens[i + 1].text
                    kind = _declared_type(self.script, tokens[i + 1:])
                    if kind == "" and i + 4 < len(tokens) and tokens[i + 2].text in (":=", "=") \
                            and tokens[i + 4].text == "preload":
                        kind = ""
                    if any(name in names for _, names in scopes):
                        err(self.where(tok), f"{name!r} is already declared in this function")
                    declared = (name, kind)
                elif tok.text == "for" and i + 1 < len(tokens):
                    name = tokens[i + 1].text
                    kind = tokens[i + 3].text if tokens[i + 2].text == ":" else ""
                    if any(name in names for _, names in scopes):
                        err(self.where(tok), f"loop variable {name!r} is already declared")
                    temporary[name] = kind
                    pending = (line.indent, name, kind)
                elif tok.text == "func" and i + 1 < len(tokens) and tokens[i + 1].text == "(":
                    close = matching(tokens, i + 1)
                    for part in split_commas(tokens[i + 2:close]):
                        temporary[part[0].text] = part[2].text if len(part) > 2 else ""
            visible = scopes + [(line.indent, temporary)]
            self.check_line(tokens, visible, declared[0] if declared else None)
            if declared:
                if scopes[-1][0] < line.indent:
                    scopes.append((line.indent, {}))
                scopes[-1][1][declared[0]] = declared[1]

    def check_line(self, tokens: list[Tok], scopes: list, declaring: str | None) -> None:
        for i, tok in enumerate(tokens):
            if tok.kind != "name":
                continue
            previous = tokens[i - 1].text if i else ""
            if previous in (".", "var", "for", "@"):
                continue
            name = tok.text
            local = any(name in names for _, names in scopes)
            if not local and not self.known(name):
                err(self.where(tok), f"unknown identifier {name!r}")
                continue
            after = tokens[i + 1].text if i + 1 < len(tokens) else ""
            if after == "(" and not local and previous != "func":
                self.check_bare_call(tokens, i)
            if after == ".":
                self.check_chain(tokens, i, scopes)
            elif after == "" or after != "(":
                pass

    def arguments(self, tokens: list[Tok], opening: int) -> list[list[Tok]]:
        close = matching(tokens, opening)
        return split_commas(tokens[opening + 1:close])

    def check_arity(self, tok: Tok, func: Func, count: int) -> None:
        if not func.minimum <= count <= func.maximum:
            wanted = str(func.minimum) if func.minimum == func.maximum else f"{func.minimum}-{func.maximum}"
            err(self.where(tok), f"{func.name}() takes {wanted} arguments, got {count}")

    def check_bare_call(self, tokens: list[Tok], i: int) -> None:
        name = tokens[i].text
        for owner in self.chain:
            if name in owner.funcs:
                self.check_arity(tokens[i], owner.funcs[name], len(self.arguments(tokens, i + 1)))
                return

    def check_chain(self, tokens: list[Tok], i: int, scopes: list) -> None:
        name = tokens[i].text
        if name == "self":
            target = self.script
        else:
            target = self.script_of_name(name, scopes)
        # signals of this script:  my_signal.emit(...)
        for owner in self.chain:
            if name in owner.signals:
                self.check_signal(tokens, i, owner, name)
                return
        j = i + 1
        while target is not None and j + 1 < len(tokens) and tokens[j].text == ".":
            member = tokens[j + 1]
            found = self.project.lookup(target, member.text)
            if found is None:
                if member.text != "new":
                    err(self.where(member), f"{rel(target.path)} has no member {member.text!r}")
                return
            kind, value, owner = found
            call = j + 2 < len(tokens) and tokens[j + 2].text == "("
            if kind == "func":
                if call:
                    arguments = len(self.arguments(tokens, j + 2))
                    self.check_arity(member, value, arguments)
                    after = matching(tokens, j + 2) + 1
                    target = self.script_from(owner, value.returns)
                    j = after
                    continue
                return
            if kind == "signal":
                self.check_signal(tokens, j + 1, owner, member.text)
                return
            if kind == "var":
                target = self.script_from(owner, value) or self.special_member(owner, member.text)
            elif kind == "const" and value and value.endswith(".gd"):
                target = self.project.scripts.get(value)
            else:
                return
            j += 2

    def script_from(self, owner: Script, type_name: str) -> Script | None:
        chain, _ = self.project.chain(owner)
        for script in chain:
            target = script.consts.get(type_name)
            if target and target.endswith(".gd"):
                return self.project.scripts.get(target)
        return None

    def special_member(self, owner: Script, name: str) -> Script | None:
        path = api.SPECIAL_TYPES.get(os.path.basename(owner.path), {}).get(name)
        return self.project.scripts.get(path) if path else None

    def check_signal(self, tokens: list[Tok], i: int, owner: Script, name: str) -> None:
        if i + 3 >= len(tokens) or tokens[i + 1].text != "." or tokens[i + 3].text != "(":
            return
        verb = tokens[i + 2].text
        count = owner.signals[name]
        arguments = self.arguments(tokens, i + 3)
        if verb == "emit" and len(arguments) != count:
            err(self.where(tokens[i]), f"signal {name} has {count} arguments, emit passes {len(arguments)}")
        if verb == "connect" and arguments:
            self.check_connection(arguments[0], count, name)

    def check_connection(self, callable_tokens: list[Tok], count: int, signal: str) -> None:
        tokens = callable_tokens
        first = tokens[0]
        if first.text == "func":
            close = matching(tokens, 1)
            given = len(split_commas(tokens[2:close]))
            if given != count:
                err(self.where(first), f"lambda for {signal} takes {given} arguments, signal sends {count}")
            return
        bound = 0
        names = []
        j = 0
        while j < len(tokens) and tokens[j].kind == "name":
            if tokens[j].text == "bind" and j + 1 < len(tokens) and tokens[j + 1].text == "(":
                bound = len(self.arguments(tokens, j + 1))
                break
            names.append(tokens[j].text)
            if j + 1 < len(tokens) and tokens[j + 1].text == ".":
                j += 2
            else:
                break
        func = None
        if len(names) == 1:
            for owner in self.chain:
                if names[0] in owner.funcs:
                    func = owner.funcs[names[0]]
                    break
        elif len(names) == 2:
            target = self.script_of_name(names[0], [])
            if target is not None:
                found = self.project.lookup(target, names[1])
                if found and found[0] == "func":
                    func = found[1]
        if func is not None and not func.minimum <= count + bound <= func.maximum:
            err(self.where(first), f"{func.name}() cannot receive signal {signal} ({count} + {bound} arguments)")


def check_blocks(project: Project) -> None:
    """Indentation must follow block openers, and typed functions must return."""
    for script in project.scripts.values():
        lines = logical_lines(script.path)
        previous = None
        for line in lines:
            where = f"{rel(script.path)}:{line.number}"
            if previous is not None:
                opens = previous.tokens[-1].text == ":"
                if opens and line.indent != previous.indent + 1:
                    err(where, "expected one extra level of indentation")
                if not opens and line.indent > previous.indent:
                    err(where, "unexpected indentation")
            previous = line
        for func in script.funcs.values():
            returns = [(line, tok, i) for line in func.body for i, tok in enumerate(line.tokens)
                       if tok.text == "return"]
            inline_lambda = any(t.text == "func" for line in func.body for t in line.tokens)
            for line, tok, i in returns:
                bare = i == len(line.tokens) - 1
                if func.returns == "void" and not bare and not inline_lambda:
                    err(f"{rel(script.path)}:{tok.line}", f"{func.name}() is void but returns a value")
                if func.returns not in ("", "void") and bare:
                    err(f"{rel(script.path)}:{tok.line}", f"{func.name}() must return a value")
            if func.returns not in ("", "void") and func.body:
                top = [line for line in func.body if line.indent == 1]
                if top and top[-1].tokens[0].text != "return":
                    err(f"{rel(script.path)}:{func.line}", f"{func.name}() may end without returning a value")


def check_scripts(project: Project) -> None:
    check_members(project)
    check_blocks(project)
    for script in project.scripts.values():
        for func in script.funcs.values():
            Body(project, script, func).walk()


# ==========================================================================
# Scenes and resources
# ==========================================================================
ATTR = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|ExtResource\("[^"]*"\)|\[[^\]]*\]|[^\s\]]+)')


def parse_scene(path: str):
    ext, sub, nodes = {}, set(), []
    current = None
    with open(path, encoding="utf-8") as handle:
        for number, text in enumerate(handle.read().split("\n"), 1):
            if text.startswith("["):
                kind = text[1:].split(" ", 1)[0].rstrip("]")
                attrs = {k: v.strip('"') for k, v in ATTR.findall(text)}
                current = None
                if kind == "ext_resource":
                    ext[attrs.get("id", "")] = (attrs.get("type", ""), attrs.get("path", ""))
                elif kind == "sub_resource":
                    sub.add(attrs.get("id", ""))
                elif kind == "node":
                    current = {"attrs": attrs, "props": {}, "line": number}
                    nodes.append(current)
            elif current is not None and " = " in text:
                key, value = text.split(" = ", 1)
                current["props"][key.strip()] = value
    return ext, sub, nodes


def scene_root_info(project: Project, res_path: str):
    ext, _, nodes = parse_scene(res_to_path(res_path))
    if not nodes:
        return "Node", None
    root = nodes[0]
    script = None
    match = re.search(r'ExtResource\("([^"]+)"\)', root["props"].get("script", ""))
    if match and match.group(1) in ext:
        script = project.scripts.get(ext[match.group(1)][1])
    return root["attrs"].get("type", "Node"), script


def check_scenes(project: Project) -> None:
    for path in files("scenes/**/*.tscn") + files("tests/**/*.tscn") + files("assets/**/*.tres"):
        name = rel(path)
        ext, sub, nodes = parse_scene(path)
        for kind, target in ext.values():
            if not os.path.exists(res_to_path(target)):
                err(name, f"missing resource {target}")
        text = open(path, encoding="utf-8").read()
        for ref in set(re.findall(r'ExtResource\("([^"]+)"\)', text)):
            if ref not in ext:
                err(name, f"ExtResource {ref} is not declared")
        for ref in set(re.findall(r'SubResource\("([^"]+)"\)', text)):
            if ref not in sub:
                err(name, f"SubResource {ref} is not declared")
        known = {"."}
        siblings: set[tuple[str, str]] = set()
        for index, node in enumerate(nodes):
            attrs, props = node["attrs"], node["props"]
            where = f"{name}:{node['line']}"
            parent = attrs.get("parent")
            node_name = attrs.get("name", "")
            if index:
                if parent not in known:
                    err(where, f"parent {parent!r} of {node_name!r} does not exist")
                known.add(node_name if parent == "." else f"{parent}/{node_name}")
                if (parent, node_name) in siblings:
                    err(where, f"two nodes named {node_name!r} under {parent!r}")
                siblings.add((parent, node_name))
            kind = attrs.get("type", "")
            script = None
            instance = re.search(r'ExtResource\("([^"]+)"\)', attrs.get("instance", ""))
            if instance and instance.group(1) in ext:
                kind, script = scene_root_info(project, ext[instance.group(1)][1])
            match = re.search(r'ExtResource\("([^"]+)"\)', props.get("script", ""))
            if match and match.group(1) in ext:
                script = project.scripts.get(ext[match.group(1)][1])
                if script is None:
                    err(where, f"script {ext[match.group(1)][1]} was not found")
            if script is not None:
                _, native = project.chain(script)
                if kind in api.CLASSES and native not in api.ancestors(kind):
                    err(where, f"script extends {native} but the node is a {kind}")
            if kind and kind not in api.CLASSES:
                err(where, f"node type {kind} is not in tools/godot_api.py")
                continue
            if not kind:
                continue
            for key in props:
                if key == "script" or key.startswith("metadata/") or "/" in key:
                    continue
                if script is not None and any(key in s.vars for s in project.chain(script)[0]):
                    continue
                if key not in api.members(kind):
                    err(where, f"{kind} has no property {key!r}")


def animations(res_path: str) -> set[str]:
    text = open(res_to_path(res_path), encoding="utf-8").read()
    return set(re.findall(r'"name": &"([^"]+)"', text))


def check_animations() -> None:
    wanted = {
        "elias": {"idle", "walk", "run", "crouch_idle", "crouch_walk", "interact", "open_door", "look", "read",
                  "taken"},
        "creature": {"idle", "walk", "chase", "search", "reach", "still"},
        "victor": {"idle", "walk"}, "jonah": {"idle"}, "child": {"idle"},
    }
    for who, names in wanted.items():
        path = f"res://assets/characters/{who}_frames.tres"
        if not os.path.exists(res_to_path(path)):
            err(path, "missing sprite frames")
            continue
        for missing in sorted(names - animations(path)):
            err(path, f"missing animation {missing!r}")


def check_paths() -> None:
    sources = files("scripts/**/*.gd") + files("tests/**/*.gd") + files("data/**/*.json") + [
        os.path.join(ROOT, "project.godot")]
    for path in sources:
        text = open(path, encoding="utf-8").read()
        for target in re.findall(r'res://[^"\'\)\]\s]*', text):
            if target in ("res://", "res://tests/"):
                continue
            if "%" in target:
                pattern = res_to_path(re.sub(r"%[sd]", "*", target))
                if not glob.glob(pattern):
                    err(rel(path), f"nothing matches {target}")
            elif not os.path.exists(res_to_path(target)):
                err(rel(path), f"missing file {target}")


# ==========================================================================
# Data: localisation, story, rooms, items, audio
# ==========================================================================
def check_story_translation(translated: dict, english: dict) -> None:
    """The translation must cover every text, with the same number of lines."""
    def texts(table: str, entry) -> dict:
        if table == "dialogue":
            return {"lines": len(entry)}
        wanted = {"documents": ("title", "date", "body"), "audio_logs": ("title", "date", "lines"),
                  "endings": ("paragraphs", "extra_drawings", "extra_fuel")}[table]
        return {key: len(entry[key]) if isinstance(entry[key], list) else 1 for key in wanted if key in entry}

    for table, entries in english.items():
        words = translated.get(table, {})
        for name in sorted(set(entries) ^ set(words)):
            err("story_fa.json", f"{table}/{name}: not in both languages")
        for name in set(entries) & set(words):
            if texts(table, entries[name]) != texts(table, words[name]):
                err("story_fa.json", f"{table}/{name}: does not match the English entry")


def check_data(project: Project) -> None:
    en = load_json("data/localization/en.json")
    fa = load_json("data/localization/fa.json")
    dialogue = load_json("data/dialogue/dialogue.json")
    documents = load_json("data/documents/documents.json")
    logs = load_json("data/documents/audio_logs.json")
    item_data = load_json("data/items/items.json")
    story = load_json("data/chapters/story.json")
    endings = load_json("data/chapters/endings.json")
    rooms = load_json("data/rooms.json")
    items = item_data.get("items", {})
    events = story.get("events", [])

    for key in sorted(set(en) - set(fa)):
        err("data/localization/fa.json", f"missing key {key}")
    for key in sorted(set(fa) - set(en)):
        err("data/localization/en.json", f"missing key {key}")
    for key in set(en) & set(fa):
        if re.findall(r"%[sd]", en[key]) != re.findall(r"%[sd]", fa[key]):
            err("data/localization", f"{key}: placeholders differ between languages")

    def key(name: str, where: str) -> None:
        if name not in en:
            err(where, f"missing localisation key {name}")

    def audio(folder: str, name: str, where: str) -> None:
        if not os.path.exists(os.path.join(ROOT, "assets", "audio", folder, name + ".ogg")):
            err(where, f"missing sound {folder}/{name}.ogg")

    def line_of_dialogue(name: str, where: str) -> None:
        if name not in dialogue:
            err(where, f"missing dialogue {name!r}")

    check_story_translation(load_json("data/localization/story_fa.json"),
                            {"dialogue": dialogue, "documents": documents, "audio_logs": logs, "endings": endings})

    speakers = set()
    for name, lines in dialogue.items():
        for line in lines:
            who, mood = line.get("s", ""), line.get("e", "neutral")
            speakers.add(who)
            if not line.get("t"):
                err("dialogue", f"{name}: empty line")
            portraits = [f"assets/characters/portraits/{who}_{m}.png" for m in (mood, "neutral", "still", "warm")]
            if not any(os.path.exists(os.path.join(ROOT, p)) for p in portraits):
                err("dialogue", f"{name}: no portrait for {who}")
    for name, log in logs.items():
        if not log.get("title") or not log.get("lines"):
            err("audio_logs", f"{name}: needs a title and lines")
        speakers.update(line.get("s", "") for line in log.get("lines", []))
    for who in sorted(speakers):
        key("SPK_" + who.upper(), "speakers")
        for n in (1, 2, 3):
            audio("voice", f"{who}_{n}", "speakers")
    for name, doc in documents.items():
        if doc.get("style") not in ("typed", "news", "handwritten"):
            err("documents", f"{name}: unknown style {doc.get('style')!r}")
        if not doc.get("title") or not doc.get("body"):
            err("documents", f"{name}: needs a title and a body")

    for name, item in items.items():
        if not os.path.exists(os.path.join(ROOT, "assets", "ui", "icons", item.get("icon", "") + ".png")):
            err("items", f"{name}: missing icon")
        key(item.get("key", ""), f"item {name}")
        key(item.get("key", "") + "_DESC", f"item {name}")
        number = item.get("drawing", 0)
        if number and not os.path.exists(os.path.join(ROOT, "assets", "ui", "drawings", f"drawing_{number}.png")):
            err("items", f"{name}: missing drawing {number}")
    for recipe in item_data.get("recipes", []):
        for part in ("a", "b", "result"):
            if recipe.get(part) not in items:
                err("items", f"recipe uses unknown item {recipe.get(part)!r}")
    for name in item_data.get("starting_items", []):
        if name not in items:
            err("items", f"unknown starting item {name}")
    for name in item_data.get("starting_documents", []):
        if name not in documents:
            err("items", f"unknown starting document {name}")

    puzzles = {"gate", "breaker", "timeline", "voices", "alcoves"}
    encounters = {"storage_hunt", "tunnel_chase", "restricted_patrol"}
    interact_ids = {entry["id"] for room in rooms.values() for entry in room["interactables"] + room["doors"]}
    zone_ids = {zone["id"] for room in rooms.values() for zone in room["zones"]}
    flags_set = {"ev_" + e["id"] for e in events}
    for room in rooms.values():
        for entry in room["interactables"]:
            if entry["type"] in ("pickup", "battery_pickup"):
                flags_set.add("picked_" + entry["id"])
            if entry["type"] == "puzzle_terminal":
                flags_set.add("seen_" + entry["puzzle_id"])
    for event in events:
        for step in event.get("do", []):
            if "flag" in step:
                flags_set.add(step["flag"])

    def condition(text: str, where: str) -> None:
        for option in text.split("|"):
            option = option.lstrip("!")
            kind, _, ref = option.partition(":")
            table = {"item": items, "flag": flags_set, "doc": documents}.get(kind)
            if table is None:
                err(where, f"unknown condition {option!r}")
            elif ref not in table:
                err(where, f"condition refers to unknown {kind} {ref!r}")

    for room_id, room in rooms.items():
        where = f"room {room_id}"
        key("ROOM_" + room_id.upper(), where)
        for entry in room["doors"] + room["interactables"]:
            here = f"{where}/{entry['id']}"
            for rule in entry.get("requires", []):
                text, _, line = rule.partition("=")
                condition(text, here)
                line_of_dialogue(line, here)
            for flag in entry.get("visible_if", []) + entry.get("hidden_if", []) + entry.get("disabled_if", []):
                if flag not in flags_set:
                    err(here, f"flag {flag!r} is never set")
            if entry.get("dialogue_key"):
                line_of_dialogue(entry["dialogue_key"], here)
            if entry.get("intro_key"):
                line_of_dialogue(entry["intro_key"], here)
            if "item_id" in entry and entry["item_id"] not in items:
                err(here, f"unknown item {entry['item_id']}")
            if "doc_id" in entry and entry["doc_id"] not in documents:
                err(here, f"unknown document {entry['doc_id']}")
            if "log_id" in entry and entry["log_id"] not in logs:
                err(here, f"unknown recording {entry['log_id']}")
            if "puzzle_id" in entry and entry["puzzle_id"] not in puzzles:
                err(here, f"unknown puzzle {entry['puzzle_id']}")
            if "confirm_key" in entry:
                key(entry["confirm_key"], here)
            if "target_room" in entry:
                target = rooms.get(entry["target_room"])
                if target is None:
                    err(here, f"door to unknown room {entry['target_room']}")
                elif entry["target_spawn"] not in target["spawns"]:
                    err(here, f"door to unknown spawn {entry['target_room']}/{entry['target_spawn']}")

    for path in files("scenes/environments/rooms/*.tscn"):
        text = open(path, encoding="utf-8").read()
        for flag in re.findall(r'^(?:flag|until_flag) = "(\w+)"', text, re.M):
            if flag not in flags_set:
                err(rel(path), f"flag {flag!r} is never set")

    chapters = set()
    for event in events:
        where = f"story event {event.get('id')}"
        kind, ref = event.get("on"), event.get("ref")
        table = {"room_entered": rooms, "interacted": interact_ids, "zone_entered": zone_ids, "item_added": items,
                 "document_closed": documents, "audio_finished": logs, "puzzle_solved": puzzles,
                 "encounter_finished": encounters}.get(kind)
        if table is None:
            err(where, f"unknown trigger {kind!r}")
        elif ref not in table:
            err(where, f"{kind} refers to unknown {ref!r}")
        needs = event.get("if", {})
        for flag in needs.get("flags", []) + needs.get("not_flags", []):
            if flag not in flags_set:
                err(where, f"flag {flag!r} is never set")
        for name in needs.get("items", []):
            if name not in items:
                err(where, f"unknown item {name!r}")
        for name in needs.get("documents", []):
            if name not in documents:
                err(where, f"unknown document {name!r}")
        for step in event.get("do", []):
            if len(step) != 1:
                err(where, f"a step needs exactly one key: {step}")
                continue
            verb, arg = next(iter(step.items()))
            if verb == "say":
                line_of_dialogue(arg, where)
            elif verb in ("objective", "toast"):
                key(arg, where)
                if arg == "TUT_MOVE":
                    key("TUT_MOVE_TOUCH", where)
            elif verb == "sfx":
                audio("sfx", arg, where)
            elif verb == "music":
                if arg:
                    audio("music", arg, where)
            elif verb == "lights":
                if arg not in ("out", "restore", "powered", "flicker"):
                    err(where, f"unknown light mode {arg!r}")
            elif verb == "encounter":
                if arg not in encounters:
                    err(where, f"unknown encounter {arg!r}")
            elif verb in ("give", "take"):
                if arg not in items:
                    err(where, f"unknown item {arg!r}")
            elif verb == "audio_log":
                if arg not in logs:
                    err(where, f"unknown recording {arg!r}")
            elif verb == "document":
                if arg not in documents:
                    err(where, f"unknown document {arg!r}")
            elif verb == "ending":
                if arg not in endings:
                    err(where, f"unknown ending {arg!r}")
            elif verb == "chapter":
                chapters.add(arg)
            elif verb == "npc":
                if not os.path.exists(os.path.join(ROOT, "assets", "characters", f"{arg}_frames.tres")):
                    err(where, f"unknown character {arg!r}")
            elif verb not in ("lock", "wait", "flag", "checkpoint", "glimpse", "ambush", "puzzle", "creature",
                              "flashback", "shake"):
                err(where, f"unknown step {verb!r}")
    for number in chapters:
        key(f"CH_{number}", "chapters")

    for ending_id, ending in endings.items():
        where = f"ending {ending_id}"
        key(ending.get("title_key", ""), where)
        line_of_dialogue(ending.get("scene", ""), where)
        audio("music", ending.get("music", ""), where)
        if not os.path.exists(os.path.join(ROOT, "assets", "ui", ending.get("art", "") + ".png")):
            err(where, "missing picture")

    # sounds and strings named in code
    prefixes = {name.split("_")[0] for name in en}
    for path in files("scripts/**/*.gd"):
        text = open(path, encoding="utf-8").read()
        where = rel(path)
        for name in re.findall(r'AudioDirector\.(?:sfx|ui)\("(\w+)"', text):
            audio("sfx", name, where)
        for first, second in re.findall(r'AudioDirector\.ui\("(\w+)" if \w+ else "(\w+)"\)', text):
            audio("sfx", first, where)
            audio("sfx", second, where)
        for name in re.findall(r'AudioDirector\.effect_loop\("(\w+)"', text):
            audio("sfx", name, where)
        for name in re.findall(r'(?:AudioDirector\.play_music|wanted := stream)\("(\w+)"\)', text):
            audio("music", name, where)
        for name in re.findall(r'@export var (?:open_sound|locked_sound) := "(\w+)"', text):
            audio("sfx", name, where)
        for literal in re.findall(r'"([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)"', text):
            if literal.split("_")[0] in prefixes:
                key(literal, where)
    for room_path in files("scenes/environments/rooms/*.tscn"):
        text = open(room_path, encoding="utf-8").read()
        for name in re.findall(r'^ambience = "(\w+)"', text, re.M):
            audio("ambience", name, rel(room_path))
        for name in re.findall(r'^music = "(\w+)"', text, re.M):
            audio("music", name, rel(room_path))
        for name in re.findall(r'^floor_kind = "(\w+)"', text, re.M):
            for n in (1, 2, 3, 4):
                audio("sfx", f"step_{name}_{n}", rel(room_path))
    for n in (1, 2, 3):
        audio("sfx", f"creature_step_{n}", "creature")
    for n in range(1, 8):
        key(f"CNT_{n}", "encounter count")

    logic = open(os.path.join(ROOT, "scripts", "puzzles", "puzzle_logic.gd"), encoding="utf-8").read()
    for name in re.findall(r'"(\w+)"', re.search(r"TIMELINE_ORDER := \[(.*?)\]", logic).group(1)):
        key("TL_" + name.upper(), "timeline")
    for name in re.findall(r'"(\w+)"', re.search(r"BREAKER_ORDER := \[(.*?)\]", logic).group(1)):
        key("SW_" + name.upper(), "breaker")
    for name in ("window", "door", "sun"):
        key("ALC_" + name.upper(), "alcoves")
    for n in (1, 2, 3):
        key(f"VOICE_A{n}", "intercom")
        key(f"VOICE_B{n}", "intercom")


def main() -> int:
    project = Project()
    for name, path in project.autoloads.items():
        if path not in project.scripts:
            err("project.godot", f"autoload {name} points to missing {path}")
    check_scripts(project)
    check_scenes(project)
    check_animations()
    check_paths()
    check_data(project)
    for problem in simulate.run():
        err("playthrough", problem)
    if ERRORS:
        print("\n".join(ERRORS))
        print(f"\n{len(ERRORS)} problem(s) found")
        return 1
    print(f"OK: {len(project.scripts)} scripts, {len(files('scenes/**/*.tscn'))} scenes, data and story checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
