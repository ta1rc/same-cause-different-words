from samecause.data import Report
from samecause.links import statements
from samecause.training import batches, plan


def issue(n, day, *comments, later=()):
    nodes = [{"body": b, "createdAt": day, "authorAssociation": "MEMBER"} for b in comments]
    nodes += [{"body": b, "createdAt": "2022-01-01", "authorAssociation": "MEMBER"} for b in later]
    return {"number": n, "createdAt": day, "comments": {"nodes": nodes}, "timelineItems": {"nodes": []}}


def test_a_bot_is_never_counted_as_a_person():
    bot = issue(9, "2020-02-01", "(Experimental duplicate detection)\nThanks! Potential duplicates:\n* #5 title")
    assert [(s.who, s.number) for s in statements(bot)] == [("bot", 5)]
    assert [(s.who, s.number) for s in statements(issue(9, "2020-02-01", "Duplicate of #5"))] == [("staff", 5)]
    assert statements(issue(9, "2020-02-01", "> Duplicate of #5\nsee #7")) == []


def world(*issues):
    found = {i["number"]: i for i in issues}
    return {n: Report(n, "t", "b", i["createdAt"]) for n, i in found.items()}, found


def test_training_never_touches_validation_or_later_causes():
    reports, issues = world(
        issue(1, "2020-01-01"), issue(2, "2020-02-01", "duplicate of #1"),      # fine to learn from
        issue(3, "2020-03-01"), issue(4, "2020-04-01", "duplicate of #3"),      # a 2021 report joins this cause
        issue(5, "2020-05-01"), issue(6, "2020-11-01", "duplicate of #5"),      # reaches into validation
        issue(7, "2020-10-05"), issue(8, "2020-12-01", "duplicate of #7"),      # validation
        issue(10, "2020-06-01"), issue(11, "2020-06-02", later=["duplicate of #10"]))  # only known later
    p = plan(reports, issues, {99: issue(99, "2021-02-01", "duplicate of #4")})
    assert list(p.train.values()) == [[1, 2]] and p.dropped == 1
    assert [(c.query, c.answers) for c in p.validate] == [(8, frozenset([7]))]


def test_two_reports_of_an_older_unfetched_issue_share_a_cause():
    reports, issues = world(issue(21, "2020-01-01", "duplicate of #3"), issue(22, "2020-02-01", "duplicate of #3"))
    assert list(plan(reports, issues, {}).train.values()) == [[21, 22]]


def test_batches_pair_new_with_old_and_never_repeat_a_cause():
    train = {g: list(range(g, g + 6)) for g in range(0, 100, 10)}
    made = batches(train, 4, seed=1)
    assert made == batches(train, 4, seed=1) != batches(train, 4, seed=2)
    for batch in made:
        assert all(new > old and new // 10 == old // 10 for new, old in batch)
        assert len({new // 10 for new, _ in batch}) == len(batch) <= 4
    assert max(sum(new // 10 == g for b in made for new, _ in b) for g in range(10)) <= 4
