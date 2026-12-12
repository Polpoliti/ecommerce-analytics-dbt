import hashlib

from ecommerce.ingest import count_rows, sha256


def test_count_rows_counts_records_not_lines(tmp_path):
    path = tmp_path / "reviews.csv"
    path.write_text('id,comment\n1,"line one\nline two"\n2,ok\n', encoding="utf-8")
    assert count_rows(path) == 2


def test_sha256_matches_hashlib(tmp_path):
    path = tmp_path / "f.bin"
    path.write_bytes(b"cookie cats" * 1000)
    assert sha256(path) == hashlib.sha256(b"cookie cats" * 1000).hexdigest()
