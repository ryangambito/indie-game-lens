from analyzer import GameAnalysis, Theme, build_reviews_text, check_analysis, keep_real_themes


def test_removes_a_made_up_review_id():
    theme = Theme(summary="Crashes", review_ids=["1", "2", "3", "999"])
    kept = keep_real_themes([theme], real_ids={"1", "2", "3"})
    assert kept[0].review_ids == ["1", "2", "3"]


def test_drops_a_theme_with_fewer_than_three_real_reviews():
    theme = Theme(summary="Crashes", review_ids=["1", "2", "2", "999"])
    assert keep_real_themes([theme], real_ids={"1", "2", "3"}) == []


def test_complaints_can_only_cite_negative_reviews():
    negative = [{"id": "1", "text": ""}, {"id": "2", "text": ""}]
    positive = [{"id": "3", "text": ""}]
    theme = Theme(summary="A point", review_ids=["1", "2", "3"])
    analysis = GameAnalysis(complaints=[theme], strengths=[theme],
                            core_appeal=3, fixability=3, reason="")
    checked = check_analysis(analysis, negative, positive)
    assert checked.complaints == []
    assert len(checked.strengths) == 1


def test_each_review_becomes_one_line():
    text = build_reviews_text("My Game", [{"id": "1", "text": "Bad.\nVery bad."}], [])
    assert "[1] NEGATIVE: Bad. Very bad." in text