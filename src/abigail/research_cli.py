"""Explicit research commands. Jobs run only when the operator invokes them."""

import json
from pathlib import Path

from .research_boundary import (
    HARD_LIMITS,
    live_transport,
    system_resolver,
)
from .research_fixture import Catalog, main_planner, reconsider_planner, resolver, stopping_planner
from .research_store import Notebook
from .research_work import (
    GrokInterpreter,
    GrokPlanner,
    GrokSearch,
    grok_json,
    reconsider_pending,
    run,
    synthesize,
)


def commands(actions):
    opened = actions.add_parser("rq-open")
    opened.add_argument("--brief", type=Path, required=True)
    seed = actions.add_parser("rq-seed")
    seed.add_argument("job")
    seed.add_argument("--url", required=True)
    seed.add_argument("--purpose", required=True)
    seed.add_argument("--stance", choices=("preferred", "monitored", "contrasting"), required=True)
    actions.add_parser("rq-inspect").add_argument("job")
    answer = actions.add_parser("rq-answer")
    answer.add_argument("job")
    answer.add_argument("--revision", type=int)
    actions.add_parser("rq-run").add_argument("job")
    actions.add_parser("rq-resume").add_argument("job")
    correct = actions.add_parser("rq-correct")
    correct.add_argument("job")
    correct.add_argument("--document", required=True)
    correct.add_argument("--text-file", type=Path, required=True)
    correct.add_argument("--label", required=True)
    actions.add_parser("rq-reopen").add_argument("job")
    actions.add_parser("rq-reconsider").add_argument("job")
    synthesis = actions.add_parser("rq-synthesize")
    synthesis.add_argument("job")
    synthesis.add_argument("--retries", type=int, choices=(0, 1), default=1)


def _planner(notebook, job):
    question = notebook.public_brief(job)["question"]
    if question.startswith("Which states that are not parties"):
        return stopping_planner
    if notebook.job(job)["corrections"]:
        return reconsider_planner
    return main_planner


def execute(mind, args):
    action = args.action.removeprefix("rq-")
    notebook = Notebook(mind)
    if action == "open":
        brief = json.loads(args.brief.read_text(encoding="utf-8"))
        brief.setdefault("label", "fixture")
        return {"job": notebook.open_brief(brief, HARD_LIMITS)}
    if action == "seed":
        return {"url": notebook.seed(args.job, args.url, args.purpose, args.stance)}
    if action == "inspect":
        record = notebook.job(args.job)
        return {
            "id": record["id"],
            "status": record["status"],
            "seeds": record["seeds"],
            "queries": record["queries"],
            "discovered": record["discovered"],
            "documents": record["documents"],
            "claims": record["claims"],
            "positions": record["positions"],
            "reopening": record["reopening"],
            "position_standing": record.get("position_standing", "none"),
            "outcome": record.get("outcome"),
            "spent": record["spent"],
            "checks": record["checks"],
        }
    if action == "correct":
        text = args.text_file.read_text(encoding="utf-8")
        return notebook.correct(args.job, args.document, text, args.label)
    if action == "reopen":
        return {"work": notebook.reopen(args.job)}
    if action == "reconsider":
        return reconsider_pending(notebook, args.job)
    if action == "synthesize":
        return synthesize(
            notebook,
            args.job,
            lambda prompt, schema: grok_json(prompt, schema, lambda: False),
            retries=args.retries,
        )
    if action == "answer":
        return notebook.answers(args.job, args.revision)
    catalog = Catalog()
    label = notebook.job(args.job)["label"]
    if label == "fixture":
        planner = _planner(notebook, args.job)
        search, interpret, transport, origin, names = (
            catalog.search,
            catalog.interpret,
            catalog.transport,
            catalog.origin,
            resolver,
        )
    else:
        planner, search, interpret = GrokPlanner(), GrokSearch(), GrokInterpreter()
        transport = live_transport(HARD_LIMITS["timeout_seconds"], system_resolver, HARD_LIMITS["fetch_bytes"])
        origin, names = None, system_resolver
    return run(
        notebook,
        args.job,
        planner,
        search,
        interpret,
        transport=transport,
        resolver=names,
        origin_of=origin,
    )
