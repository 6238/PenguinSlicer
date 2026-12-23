"""What the warning answers ask of the printer's camera (docs/specs/2026-12-22-printer-warnings-design.md,
"The camera's place"): the one small interface between the two.

The relay holds one object of this form as `relay.pictures`. `NoPictures` stands until the camera
is joined: no picture can be taken of any printer, so no warning that needs one can be answered.
"""


class NoPictures:
    """No camera: every printer answers that no picture can be taken."""

    def can_take(self, group, printer):
        """Can a camera picture be taken of this printer (its id) now?"""
        return False

    def asked_at(self, group, printer, picture, user_key):
        """When this picture was asked for, in seconds on the relay's clock; None unless it is a
        complete picture of this printer that the user of this key has been given. The moment
        of the asking, not of the arrival: the picture was taken after it."""
        return None
