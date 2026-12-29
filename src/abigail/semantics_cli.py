"""A person's own look at the web of meaning, at what changed in it, and at Abigail's thinking."""

from __future__ import annotations

import json
from pathlib import Path

from . import pool, self_description, unattended, worker
from .cognition import Cognition
from .graph import Graph


def commands(actions) -> None:
    group = actions.add_parser("semantics", help="Look at what things mean to this mind, how they are related, and what changed.")
    group.add_argument("what", nargs="?", default="catalogue", choices=("catalogue", "look", "find", "changes", "measures", "capabilities", "sample", "recount", "literacy", "export"))
    group.add_argument("words", nargs="*", help="For look, a key. For find, words. For export, a file.")
    group.add_argument("--history", action="store_true", help="With look: how it came to be what it is.")
    group.add_argument("--follow", action="store_true", help="With look: what a change to it bears on.")
    group.add_argument("--as-of", help="With look: as it stood at that time.")
    group.add_argument("--since", help="With changes: a time, or the number of a change.")
    group.add_argument("--until")
    group.add_argument("--json", action="store_true")
    think = actions.add_parser("think", help="Give Abigail one session for her own thinking now, or see what there is to think about.")
    think.add_argument("--about", help="The key of an undertaking, a question or something that does not fit.")
    think.add_argument("--host", choices=tuple(unattended.CALLED))
    think.add_argument("--list", action="store_true", help="Only show what there is. No model is used.")
    think.add_argument("--json", action="store_true")
    waiting = actions.add_parser("waiting", help="See what waits for Abigail, whatever sort of work it is, in the order in which she would take it up, and why.")
    waiting.add_argument("--limit", type=int, default=20)
    waiting.add_argument("--json", action="store_true")


SORTS = {"read": "to read", "work": "her own task", "think": "to think through"}


def _waits(found: dict) -> str:
    lines = [line for row in found["waiting"] for line in (
        f"- {row['what'][:160]}   [{SORTS[row['sort']]}; {row['name']}]", f"    {row['because']} Since {row['waiting_since'][:16].replace('T', ' ')}" + (f". {row['put_after_later_ones']} that came later went ahead" if "put_after_later_ones" in row else "") + ".")]
    lines += [found["not_shown"]] if "not_shown" in found else []
    lines += ["Not taken up by herself, since that is turned off: what is marked " + " or ".join(f"'{SORTS[sort]}'" for sort in found["only_when_asked"]) + ". 'abigail exchange automatic' sets it."] if "only_when_asked" in found else []
    lines += [f"Not taken up again until Abigail has decided about it, or something new comes from outside: {row['what'][:160]}   [{row['name']}]. What she changed herself brought it back {row['times']} times in a row." for row in found.get("coming_round", [])]
    lines += [f"Looked at, and still in question: {row['what'][:160]}   [{row['name']}]. It comes back when something new bears on it." for row in found.get("looked_at_and_not_settled", [])]
    lines += [f"To be judged again, since what it rests on has changed: {row['first']} before {row['then']}. {row['because']}" for row in found["look_again"]]
    lines += [f"Not followed, since something later says otherwise: {row['first']} before {row['then']}. {row['because']}" for row in found["contradictions"]]
    return "\n".join(lines) or "Nothing waits."


def export(mind) -> dict:
    """Everything that the graph and the thinking hold, for inspection. It is a copy to read, and nothing is read back from it."""
    from .attention import lately
    from .graph import SCOPE
    from .scrutiny import Examinations

    graph, thinking = Graph(mind), Cognition(mind)
    store = graph.engine.store
    with store.reading():
        things = [graph.latest("entity", key) for key in store.keys("entity", SCOPE)]
        rows = [store.entry("relationship", key, store.count("relationship", key)) for key in store.keys("relationship", SCOPE)]
        return {"kind": "semantic inspection", "note": "The records as they stand. A copy to read. Its length says nothing about the mind: 'measures' does.", "description": self_description.SelfDescription(mind).measures(),
                "things": [{**graph.named(ref), **{name: value for name, value in graph.entry(ref)["attributes"].items() if name != "name"}} for ref in things],
                "relationships": [{**graph.told(row), "history": graph.history(graph.tz.Ref(*row["ref"]))} for row in rows], "undertakings": [thinking.find(row["id"]) for row in thinking.listing()],
                "examinations": [Examinations(mind).show(row["examination"]) for row in Examinations(mind).listing()],
                "memories": [{name: row.get(name) for name in ("key", "revision", "statement", "kind", "attribution", "context", "quote", "grounds", "relates", "retained_at")} for row in lately(mind, 100_000)]}


def told(found: dict) -> str:
    """For a person to read in a terminal."""
    if "literacy" in found:
        return found["literacy"]
    if "catalogue" in found:
        return "\n".join([line for row in found["catalogue"] for line in (f"{row['is']}   {row['key']}   {row['directly_related']} directly related", f"    {row['description']}")] + ["", found["note"]])
    if "measures" in found:
        lines = [f"{found['mind']}, after change {found['at']['change']}"]
        for row in found["measures"]:
            lines += [f"{row['count']:>7}  {row['unit']}", f"         {row['means']}"]
            lines += [f"         {name.replace('_', ' ')}: {', '.join(f'{key} {number}' for key, number in value.items()) if isinstance(value, dict) else value}"
                      for name, value in row.items() if name not in ("unit", "count", "means", "counted_in") and value]
        return "\n".join([*lines, "", found["not_measured"]])
    if "counts" in found:
        return _changed(found)
    if "in_the_graph" in found:
        return "\n".join([f"{row['is']}   [{row['sort']}] {row['key']}" for row in [*found["in_the_graph"], *found["memories"]]] or ["Nothing shares words with that."])
    if "relationships" in found and "is" in found:
        return _one(found)
    return json.dumps(found, indent=2, ensure_ascii=False)


def _means(row: dict, indent: str) -> list[str]:
    return [line for account in row["means"] for line in (f"{indent}{account['label']}   ({account['standing']}, as {account['as_understood_by']} understands it" + (f"; in {account['in_context']}" if "in_context" in account else "") + ")", f"{indent}    {account['meaning']}")]


def _one(found: dict) -> str:
    lines = [f"{found['is']}", f"  {found['key']}   {found['sort']}" + ("" if found["current"] else ", and no longer as it stands now")]
    lines += [f"  {name.replace('_', ' ')}: {found[name]}" for name in ("description", "aliases", "because", "kind", "from", "context") if isinstance(found.get(name), str)]
    if "means" in found:
        lines += _means(found, "  ")
    for row in found["relationships"]:
        lines += [f"- {row['from']['is'][:90]}  →  {row['to']['is'][:90]}   {row['relationship']}", *_means(row, "    ")]
        if "changed_since" in row:
            lines.append(f"    Said of {', '.join(row['changed_since'])}, which has changed since.")
    if "history" in found:
        lines += ["History, newest first", *(f"  {json.dumps(row, ensure_ascii=False)}" for row in found["history"])]
    if "a_change_bears_on" in found:
        lines += ["A change to it may bear on", *(f"  {row['is'][:100]}   ({'; then '.join(row['way'])})" for row in found["a_change_bears_on"]["items"])]
        lines += [] if found["a_change_bears_on"]["complete"] else ["  and more, which was not followed"]
    return "\n".join(lines)


def _changed(found: dict) -> str:
    lines = [f"From change {found['from_change']} to change {found['to_change']}: " + (", ".join(f"{number} {name.replace('_', ' ')}" for name, number in found["counts"].items() if number) or "nothing changed")]
    for name in ("memories_added", "things_added"):
        lines += [f"+ {row.get('says') or row.get('is')}   {row['key']}" for row in found.get(name, [])]
    for name in ("memories_changed", "things_changed", "terms"):
        for row in found.get(name, []):
            lines.append(f"~ {row.get('says') or row.get('is')}   {row['key']}")
            if isinstance(row.get("changes"), dict):
                lines += [f"    {part}: {one['before']!r}  →  {one['after']!r}" for part, one in row["changes"].items()]
    lines += [f"- withdrawn: {row['key']}" for row in found.get("memories_withdrawn", [])]
    for row in found.get("relationships_added", []):
        lines += [f"+ {row['from']['is'][:80]}  →  {row['to']['is'][:80]}   {row['relationship']}", *_means(row, "    ")]
    for row in found.get("relationships_changed", []):
        lines.append(f"~ {row['between'][0][:80]}  →  {row['between'][1][:80]}   {row['relationship']}")
        for step in row["steps"]:
            lines.append(f"    {step['did']}, because: {step['because']}")
            lines += [f"      now also: {one['label']}: {one['meaning']}" for one in step["added"]] + [f"      {part}: {one['before']!r}  →  {one['after']!r}" for change in step["changed"] for part, one in change["changes"].items()]
    lines += [f"Work: {row['what'][:100]}: {row['happened']}. {row['because']}" for row in found.get("work", [])]
    if found["may_bear_on"]:
        lines += ["What this may bear on"] + [f"  {row['is'][:110]}   {row['key']}" for row in found["may_bear_on"]] + ([] if found["may_bear_on_is_complete"] else ["  and more, which was not followed"])
    return "\n".join(lines)


def execute(mind, args) -> None:
    if args.action == "waiting":
        found = pool.look(mind, max(1, args.limit))
        print(json.dumps(found, indent=2, ensure_ascii=False) if args.json else _waits(found))
        return
    if args.action == "think":
        found = Cognition(mind).find() if args.list else worker.think(mind, args.about, args.host)
        if args.json or args.list and args.json:
            print(json.dumps(found, indent=2, ensure_ascii=False))
        elif args.list:
            print("\n".join(f"- {row['matter']}\n    {row['process'].replace('_', ' ')}, {row['do']}{' ' + row['undertaking'] if 'undertaking' in row else ''}: {row['because']}" for row in found["to_go_on_with"]) or "There is nothing to think about at present.")
        else:
            print(found.get("matter", ""), found.get("trouble") or found.get("said") or found.get("why") or found.get("status"), sep="\n")
        return
    words = " ".join(args.words)
    if args.what == "export":
        if not words:
            raise ValueError("Name the file to write.")
        target = Path(words).expanduser()
        if target.exists():
            raise ValueError(f"{target} already exists.")
        target.write_text(json.dumps(export(mind), indent=1, ensure_ascii=False), encoding="utf-8")
        target.chmod(0o600)
        print(f"Wrote {target}. It holds what this mind understands, unencrypted.")
        return
    if args.what in ("catalogue", "look", "find"):
        if args.what != "catalogue" and not words:
            raise ValueError("Say what to look for." if args.what == "find" else "Give a key.")
        found = Graph(mind).look(words if args.what == "look" else None, words if args.what == "find" else None, history=args.history, follow=args.follow, as_of=args.as_of)
    else:
        found = self_description.SelfDescription(mind).describe(args.what, args.since, args.until)
    print(json.dumps(found, indent=2, ensure_ascii=False) if args.json else told(found))
