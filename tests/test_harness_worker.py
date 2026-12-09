from abigail_fixture import scenarios

from abigail.harness import HarnessTurns
from abigail.model_reasoner import ModelUnavailable
from abigail.quiet_worker import PendingWork, run_once


def test_turn_dedupes_and_checks_actual_scoped_grounds(tz, tmp_path):
    world = scenarios.build(tz, tmp_path / "turn.json", x1="withheld")
    scenarios.seed(world, ["a1", "a2", "a3"])
    adapter = HarnessTurns()
    mind = world.mind()
    gateway = world.gateway(["a1", "a2", "a3", "x1"])

    class Adversarial:
        name = "deterministic-adversary"

        def reflect(self, material):
            assert adapter.run("turn-1", mind, gateway, self, "Inspect release") is None
            assert all(item["handle"] != "doc:x1" for item in material["unread"])
            return {"consult": ["doc:x1"]}

    report = adapter.run("turn-1", mind, gateway, Adversarial(), "Inspect release")
    assert report.rejected and not report.accepted
    assert report.revision_after == report.revision_before
    assert adapter.run("turn-1", mind, gateway, Adversarial(), "Inspect release") is None


def test_quiet_once_yields_and_only_publishes_a_current_authorised_result():
    job = PendingWork("comparison", "audit", "rev-2", "reconsideration")
    foreground = False
    current = True
    published = []
    failure = None

    class Runner:
        def reflect(self, material):
            assert material == {"purpose": "Review the recorded change"}
            if failure is not None:
                raise failure
            return {"status": "no_change"}

    def publish(ref, outcome):
        if not current or published:
            return False
        published.append((ref, outcome))
        return True

    options = dict(
        foreground_active=lambda: foreground, read_current=lambda _: {"purpose": "Review the recorded change"},
        runner=Runner(), publish_current=publish,
    )
    foreground = True
    assert run_once(job, **options) == "deferred"
    foreground = False
    failure = InterruptedError()
    assert run_once(job, **options) == "deferred"
    failure = ModelUnavailable("frontier unavailable")
    assert run_once(job, **options) == "deferred"
    failure = None
    current = False
    assert run_once(job, **options) == "unavailable"
    assert published == []
    current = True
    assert run_once(job, **options) == "published"
    assert run_once(job, **options) == "unavailable"
    assert published == [(job, {"status": "no_change"})]


def test_turn_rechecks_consultation_after_scope_is_revoked(tz, tmp_path):
    world = scenarios.build(tz, tmp_path / "revoked.json", x1="authorised")
    mind = world.mind()
    gateway = world.gateway(["x1"])
    observed = []

    class RevokingHost:
        name = "deterministic-revocation"

        def reflect(self, material):
            observed.append([item["handle"] for item in material["unread"]])
            if len(observed) == 1:
                engine = world.engine()
                revision = engine.revision(scenarios.HOST, "authorised-trial")
                with engine.edit(scenarios.HOST, revision) as change:
                    change.grant(scenarios.MIND, "authorised-trial", set())
                return {"consult": ["doc:x1"]}
            return {}

    report = HarnessTurns().run("revoked", mind, gateway, RevokingHost(), "Inspect release")
    assert observed == [["doc:x1"], []]
    assert not report.accepted
    assert mind.acquired() == set()
