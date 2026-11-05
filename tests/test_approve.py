from caper_demo.approve import decide, parse_decision


def test_allow_line_is_parsed():
    assert parse_decision("ALLOW: only runs the tests") == (True, "only runs the tests")


def test_block_line_is_parsed():
    assert parse_decision("BLOCK: deletes files and reads ~/.ssh") == (
        False,
        "deletes files and reads ~/.ssh",
    )


def test_unparseable_answer_fails_closed():
    allowed, reason = parse_decision("Sure, looks fine to me!")
    assert allowed is False
    assert "unparseable" in reason


def test_decide_sends_command_and_report_to_model():
    seen = {}

    def fake_model(prompt: str) -> str:
        seen["prompt"] = prompt
        return "BLOCK: deletes old.txt"

    allowed, reason = decide("make test", "deleted: /work/old.txt", fake_model)
    assert (allowed, reason) == (False, "deletes old.txt")
    assert "make test" in seen["prompt"]
    assert "deleted: /work/old.txt" in seen["prompt"]
