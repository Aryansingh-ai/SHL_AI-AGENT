from retrieval import Assessment, _score


def test_score_prefers_matching_tokens() -> None:
    a = Assessment(name="Core Java (Advanced Level) (New)", url="u", test_type="K", description="Java test")
    b = Assessment(name="Sales Transformation 2.0 - Individual Contributor", url="u2", test_type="P", description="Sales")
    assert _score(a, "Java Spring SQL") > _score(b, "Java Spring SQL")


def test_assessment_round_trip() -> None:
    a = Assessment(name="A", url="u", test_type="K")
    assert a.to_dict()["name"] == "A"
