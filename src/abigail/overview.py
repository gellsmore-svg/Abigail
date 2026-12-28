"""What a mind is about at present, for the person who keeps it."""

from __future__ import annotations

from . import agenda, refs, retention, tasks
from .attention import lately

UNSETTLED = ("question", "dissonance", "reopening")


def now(mind, limit: int = 6) -> dict:
    """What it understands, attends to, undertakes and suggests, why, and what changed lately. It changes nothing."""
    _, engine = mind.open()
    found = {
        "understood_lately": [_memory(mind, row) for row in lately(mind, limit)],
        "unsettled": [_memory(mind, row) for row in lately(mind, limit, UNSETTLED)],
        "undertaking": [], "suggested": [], "undertaken_by_others": [], "to_reconsider": [], "finished_lately": [], "looking_into": [],
    }
    changes, more = [], {}
    for change in reversed(engine.store.changes(max(0, engine.store.revision() - 60))):
        for kind, key, revision in change["refs"]:
            if kind == "source" and key.endswith("-record") and revision > 1:
                body = retention._body(engine, "host", engine_ref(mind, key, revision))
                what = "withdrew" if body.get("withdrawn") else "corrected" if body.get("corrects") or body.get("by_hand") else "added to"
                changes.append({"at": body["retained_at"], "what": f"{what}: {body['statement']}",
                                "ref": refs.of(mind, "memory", key.removesuffix("-record"), revision)})
    if tasks.begun(mind) and tasks.root(mind):
        work = tasks.open_tasks(mind)
        work.catch_up()
        with work.still():
            for task in sorted(work.held["tasks"], key=lambda key: work.held["tasks"][key]["updated_at"], reverse=True):
                standing, whose = work.standing(task), [rel["target"] for rel in work._active("undertaken_by", task)]
                place = ("to_reconsider" if standing == "to reconsider" else "finished_lately" if standing in tasks.CLOSED
                         else "undertaking" if tasks.ME in whose else "undertaken_by_others" if whose else "suggested")
                if len(found[place]) < limit:
                    found[place].append(work.describe(task))
                else:
                    more[place] = more.get(place, 0) + 1
            changes += [{"at": event["at"], "what": f"{event['kind'].replace('_', ' ')}: {work.held['tasks'][event['task_id']]['statement']}",
                         "because": event["reason"], "ref": refs.of(mind, "task", event["task_id"], service="jethro")}
                        for event in work.held["events"][-60:] if event.get("task_id") and event["kind"] in SHOWN]
    if agenda.received(mind):
        listed = agenda.Agenda(mind)
        found["looking_into"] = [{"question": listed.items[item]["statement"], "state": listed.view(item, row or {})["state"],
                                  "ref": refs.of(mind, "question", item)} for item, row in listed._decided().items()
                                 if listed.view(item, row or {})["state"] in ("taken up", "reopened")][:limit]
        waiting = len(listed.items) - len(listed._decided())
        found["waiting_questions"] = waiting
    found["changed_lately"] = sorted(changes, key=lambda row: row["at"][:19], reverse=True)[:limit]
    if more:
        found["not_shown"] = more
    return found


SHOWN = {"commitment_undertaken": 1, "commitment_released": 1, "relationship_retired": 1, "outcome_realised": 1, "outcome_confirmed": 1,
         "process_run_recorded": 1, "reconsideration_pertinent": 1, "condition_met": 1, "statement_revised": 1}


def engine_ref(mind, key, revision):
    """An exact reference to a stored source, as Tirzah's engine names it."""
    return mind.open()[0].Ref("source", key, revision)


def _memory(mind, row) -> dict:
    who = "Abigail" if row["attribution"] == "self" else row["attribution"] or "unnamed speaker"
    return {"says": row["statement"], "kind": row["kind"], "from": who, "at": row["retained_at"],
            "ref": refs.of(mind, "memory", row["key"], row["revision"])}


HEADINGS = (("understood_lately", "Understood lately"), ("unsettled", "Not settled"), ("looking_into", "Looking into"),
            ("undertaking", "Abigail is undertaking"), ("to_reconsider", "Worth another look"),
            ("suggested", "Suggested, and not agreed by anyone"), ("undertaken_by_others", "Undertaken by others"),
            ("finished_lately", "Finished, declined or set aside"), ("changed_lately", "Changed lately"))


def written(found: dict) -> str:
    """The same for a person to read."""
    lines = []
    for name, heading in HEADINGS:
        if found[name]:
            lines += ["", heading]
        for row in found[name]:
            if "task" in row:
                lines += task_lines(row)
            elif "says" in row:
                lines.append(f"  {row['says']}  [{row['kind']}, {row['from']}, {row['at'][:10]}; {short(row['ref'])}]")
            elif "question" in row:
                lines.append(f"  {row['question']}  [{row['state']}; {short(row['ref'])}]")
            else:
                lines.append(f"  {row['at'][:16].replace('T', ' ')}  {row['what']}" + (f" ({row['because']})" if "because" in row else ""))
        if left := found.get("not_shown", {}).get(name):
            lines.append(f"  {left} more. 'abigail tasks {'finished' if name == 'finished_lately' else 'open'}' lists them all.")
    if found.get("waiting_questions"):
        lines += ["", f"{found['waiting_questions']} questions wait on the agenda, undecided. 'abigail agenda' lists them."]
    return "\n".join(lines).strip() or "This mind holds nothing yet."


def short(ref: str) -> str:
    """The part of a reference that a person types."""
    named = refs.parse(ref)
    return named.id + (f"@{named.revision}" if named.revision else "")


def task_lines(row: dict) -> list[str]:
    """One task, with what a person would ask about it."""
    who = "; ".join(f"{part} {', '.join(row[part])}" for part in ("undertaken by", "suggested to") if part in row)
    lines = [f"  {row['what']}  [{row['standing']}{'; ' + who if who else ''}; {row['task']}]"]
    for name, label in (("why", "Why"), ("serves", "Serves"), ("enough_when", "Enough when"), ("reconsider_because", "Look again because"),
                        ("enough_for", "Enough so far for"), ("worded_before", "Worded before as"),
                        ("awaits", "Waiting to know"), ("constraints", "Keeping to"), ("found", "Found")):
        if row.get(name):
            lines.append(f"      {label}: {'; '.join(row[name])}")
    if row.get("waits_for"):
        lines.append("      Waits for: " + "; ".join(item["what"] for item in row["waits_for"]))
    for ground in row["rests_on"]:
        if "says" in ground:
            stands = "" if ground["stands"] == "as it was" else f" ({ground['stands']})"
            lines.append(f"      Rests on: {ground['says'] or 'a memory that was withdrawn'}{stands}  [{short(ground['ref'])}]")
            if "now" in ground:
                lines.append(f"        and now: {ground['now']['says']}  [{short(ground['now']['ref'])}]")
        else:
            lines.append(f"      Rests on: {ground['ref']}" + (f"  ({ground['checked']}: {ground['note']})" if "note" in ground else ""))
    return lines
