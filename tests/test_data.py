"""레퍼런스 데이터 파일 자체의 정합성 검사."""


def test_catalog_loads(catalog):
    assert len(catalog.courses) == 50
    assert catalog.rules.total_min == 130
    assert catalog.rules.major_min == 72


def test_ge_required_sums_to_17(catalog):
    assert sum(r.credits for r in catalog.rules.ge_required) == catalog.rules.general_required_total == 17


def test_major_required_credits_match_handbook(catalog):
    # 편람(2026): 학부공통 전필 14 + 전공 전필 10
    assert sum(c.credits for c in catalog.courses if c.category == "전공필수") == 24


def test_prerequisites_reference_existing_courses(catalog):
    codes = catalog.by_code()
    for p in catalog.prerequisites:
        assert p.course_code in codes, p
        assert p.prereq_code in codes, p


def test_prerequisites_point_backwards_in_curriculum(catalog):
    codes = catalog.by_code()
    for p in catalog.prerequisites:
        assert codes[p.prereq_code].year <= codes[p.course_code].year, p
