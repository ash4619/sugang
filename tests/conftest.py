import pytest

from sugang.models import Enrollment
from sugang.repository import Store, load_catalog


@pytest.fixture(scope="session")
def catalog():
    return load_catalog()


@pytest.fixture
def store():
    s = Store(":memory:")
    yield s
    s.close()


def make(name, credits=3, category="전공선택", year=2024, term="1", grade="A+", code="", ge_area=""):
    return Enrollment(
        name=name, credits=credits, category=category, taken_year=year, term=term, grade=grade, code=code,
        ge_area=ge_area,
    )
