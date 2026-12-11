"""
tests/test_student.py
Unit tests for Person / Student / Administrator and RecordCollection.
They need no database. Run from the DESRMS folder:  python -m pytest -v
All data is fictional demonstration data.
"""
import pytest

from models import Administrator, Person, RecordCollection, Student, ValidationError

DEMO_HASH = "pbkdf2_sha256$260000$abc123$def456"


def make_student(**changes) -> Student:
    data = dict(first_name="Aminata", last_name="Kamara", gender="Female",
                date_of_birth="2004-03-14", email="aminata@demo.desrms.local",
                phone="+232 76 000 001", department_id=1, level=200,
                student_id="STU-2026-0001")
    data.update(changes)
    return Student(**data)


# ---- Objects and encapsulation -------------------------------------
def test_valid_student_is_created():
    student = make_student()
    assert student.full_name == "Aminata Kamara"
    assert student.student_id == "STU-2026-0001"


def test_email_is_cleaned_and_validated():
    assert make_student(email="  Aminata@Demo.Desrms.Local ").email == "aminata@demo.desrms.local"
    with pytest.raises(ValidationError):
        make_student(email="not-an-email")


@pytest.mark.parametrize("level", [0, 150, 500, "abc"])
def test_invalid_level_is_rejected(level):
    with pytest.raises(ValidationError):
        make_student(level=level)


def test_invalid_gender_phone_and_future_birthday_are_rejected():
    with pytest.raises(ValidationError):
        make_student(gender="Unknown")
    with pytest.raises(ValidationError):
        make_student(phone="12ab")
    with pytest.raises(ValidationError):
        make_student(date_of_birth="2999-01-01")


def test_student_id_is_read_only_and_assigned_once():
    student = make_student(student_id=None)
    assert student.student_id is None
    student.assign_id("STU-2026-0099")
    assert student.student_id == "STU-2026-0099"
    with pytest.raises(ValidationError):
        student.assign_id("STU-2026-0100")
    with pytest.raises(AttributeError):
        student.student_id = "STU-2026-0101"


def test_promote_moves_to_next_level_and_stops_at_400():
    student = make_student(level=300)
    assert student.promote() == 400
    with pytest.raises(ValidationError):
        student.promote()


# ---- Inheritance, abstraction and polymorphism ---------------------
def test_person_is_abstract():
    with pytest.raises(TypeError):
        Person("A", "B", "a@b.com")


def test_inheritance_structure():
    assert issubclass(Student, Person)
    assert issubclass(Administrator, Person)
    assert Administrator.__bases__ == (Person,)                      # single
    assert len(Student.__bases__) == 2                               # multiple


def test_polymorphic_get_role():
    admin = Administrator("admin", "Demo Admin", "admin@demo.desrms.local", DEMO_HASH,
                          role="super_admin")
    roles = [person.get_role() for person in (make_student(), admin)]
    assert roles == ["Student", "Super Administrator"]


def test_administrator_rejects_plain_text_password():
    with pytest.raises(ValidationError):
        Administrator("staff", "Demo Staff", "staff@demo.desrms.local", "Staff@123")


def test_permissions_depend_on_role():
    admin = Administrator("staff", "Demo Staff", "staff@demo.desrms.local", DEMO_HASH)
    assert admin.has_permission("manage_results")
    assert not admin.has_permission("manage_grading_scale")


def test_password_strength_check():
    assert Administrator.is_strong_password("Weak")[0] is False
    assert Administrator.is_strong_password("Strong123")[0] is True


def test_to_dict_never_contains_password_hash():
    admin = Administrator("staff", "Demo Staff", "staff@demo.desrms.local", DEMO_HASH)
    assert "password_hash" not in admin.to_dict()


def test_csv_row_matches_headers():
    student = make_student()
    assert len(student.to_csv_row()) == len(Student.csv_headers())
    assert student.to_csv_row()[0] == "STU-2026-0001"


# ---- Data structures -------------------------------------------------
def test_record_collection_add_update_search_delete():
    collection = RecordCollection("student_id")
    first = make_student()
    second = make_student(first_name="Mohamed", last_name="Sesay", gender="Male",
                          email="mohamed@demo.desrms.local", student_id="STU-2026-0002")
    collection.add(first)
    collection.add(second)
    assert len(collection) == 2
    assert collection.get("STU-2026-0002") is second

    with pytest.raises(ValidationError):
        collection.add(first)                         # duplicate key

    assert collection.search("sesay", ("full_name",)) == [second]
    assert collection.count_by("gender") == {"Female": 1, "Male": 1}

    collection.remove("STU-2026-0001")
    assert "STU-2026-0001" not in collection
    assert collection.all() == [second]
