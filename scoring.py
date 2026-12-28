def repetition_rating(top_complaint_count, negative_count):
    """Turn how often the top complaint appears into a 1-5 rating."""
    if negative_count == 0:
        return 1
    share = top_complaint_count / negative_count * 100
    if share >= 40:
        return 5
    if share >= 30:
        return 4
    if share >= 20:
        return 3
    if share >= 10:
        return 2
    return 1


def opportunity_score(fixability, core_appeal, repetition):
    """Combine three 1-5 ratings into a score out of 100."""
    average = fixability * 0.40 + core_appeal * 0.35 + repetition * 0.25
    return round(average / 5 * 100)