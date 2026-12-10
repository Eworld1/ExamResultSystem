"""
controllers/grading_controller.py
Configurable grading scale. Changes are made to a WORKING COPY in memory
and only written to PostgreSQL when the super administrator presses
'Save scale' - then all bands are replaced in ONE transaction.
"""
from models import GradingScale, ValidationError


class GradingController:
    PERMISSION = "manage_grading_scale"

    def __init__(self, database, auth_service):
        self.__db = database
        self.__auth = auth_service
        self.__scale = None
        self.__unsaved = False

    # ---- Loading -----------------------------------------------------------
    def load(self) -> GradingScale:
        self.__scale = self.__db.get_grading_scale()
        self.__unsaved = False
        return self.__scale

    @property
    def bands(self) -> tuple:
        return self.__scale.bands if self.__scale else ()

    @property
    def has_unsaved_changes(self) -> bool:
        return self.__unsaved

    def can_edit(self) -> bool:
        return self.__auth.has_permission(self.PERMISSION)

    def get_band(self, letter: str):
        return next((b for b in self.bands if b.letter == letter), None)

    # ---- Editing the working copy ----------------------------------------
    def add_band(self, letter, min_percent, grade_point, remark, is_pass):
        self.__auth.require_permission(self.PERMISSION)
        band = self.__scale.add_band(letter, min_percent, grade_point, remark, is_pass)
        self.__unsaved = True
        return band

    def update_band(self, old_letter, letter, min_percent, grade_point, remark, is_pass):
        """Replace one band. If the new values are invalid, the old band is put back."""
        self.__auth.require_permission(self.PERMISSION)
        old_band = self.get_band(old_letter)
        if old_band is None:
            raise ValidationError(f"Grade '{old_letter}' does not exist.")
        self.__scale.remove_band(old_letter)
        try:
            band = self.__scale.add_band(letter, min_percent, grade_point, remark, is_pass)
        except ValidationError:
            self.__scale.add_band(*old_band)            # undo
            raise
        self.__unsaved = True
        return band

    def remove_band(self, letter: str) -> None:
        self.__auth.require_permission(self.PERMISSION)
        self.__scale.remove_band(letter)
        self.__unsaved = True

    # ---- Using the scale ---------------------------------------------------
    def grade_for_percentage(self, percentage):
        return self.__scale.get_band(percentage)

    def impact_of_changes(self) -> int:
        """How many existing results would get a DIFFERENT grade with the working copy."""
        self.__scale.validate()
        changed = 0
        for result in self.__db.get_all_results():
            if self.__scale.get_band(result.percentage).letter != result.grade:
                changed += 1
        return changed

    def save(self) -> GradingScale:
        self.__auth.require_permission(self.PERMISSION)
        self.__scale.validate()
        self.__scale = self.__db.save_grading_scale(self.__scale, self.__auth.current_admin.admin_id)
        self.__unsaved = False
        return self.__scale
