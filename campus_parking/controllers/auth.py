from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import AuthenticationError, BusinessRuleError, ValidationError
from campus_parking.models.enums import Role
from campus_parking.models.users import USER_CLASSES, UniversityMember


class AuthController(BaseController):
    """FR11: registration of accounts, login, lock-out after 5 wrong passwords."""

    def create_user(self, role: Role, name: str, email: str, password: str, **extra):
        email = email.strip().lower()
        if not name or "@" not in email or len(password) < 6:
            raise ValidationError("Name, a valid e-mail and a password of 6+ characters are required.")
        if self.db.users.find_one(lambda u: u.email == email):
            raise BusinessRuleError("E-mail already registered.")
        user = USER_CLASSES[role](name=name, email=email, **extra)
        if isinstance(user, UniversityMember):
            if user.university_id not in self.db.university_directory:
                raise BusinessRuleError("University ID is not in the university records.")
        user.set_password(password)
        self.db.users.add(user)
        self._commit()
        return user

    def login(self, email: str, password: str):
        user = self.db.users.find_one(lambda u: u.email == email.strip().lower())
        if user is None:
            raise AuthenticationError("Wrong email or password.")
        try:
            user.authenticate(password, self.clock.now())
        finally:
            self._commit()   # persist the failed-attempt counter / lock
        return user
