import dedupe_csv as d

rows = [["A", "10"], ["B", "20"], ["A", "10"], ["A", "11"], ["B", "20"]]

def test_keep_first_removes_only_exact_dupes():
    kept, n = d.dedupe(rows, "first")
    assert kept == [["A", "10"], ["B", "20"], ["A", "11"]] and n == 2

def test_keep_last_keeps_later_copy_and_order():
    kept, n = d.dedupe(rows, "last")
    assert kept == [["A", "10"], ["A", "11"], ["B", "20"]] and n == 2

def test_near_duplicates_untouched():
    kept, n = d.dedupe([["A", "1"], ["a", "1"], ["A", "1 "]], "first")
    assert len(kept) == 3 and n == 0
