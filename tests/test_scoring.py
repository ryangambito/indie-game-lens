from scoring import opportunity_score, repetition_rating


def test_example_score():
    assert opportunity_score(fixability=4, core_appeal=5, repetition=3) == 82


def test_lowest_and_highest_score():
    assert opportunity_score(1, 1, 1) == 20
    assert opportunity_score(5, 5, 5) == 100


def test_repetition_limits():
    ratings = [repetition_rating(count, 100) for count in (9, 10, 20, 30, 40)]
    assert ratings == [1, 2, 3, 4, 5]


def test_no_negative_reviews():
    assert repetition_rating(0, 0) == 1