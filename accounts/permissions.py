
from rest_framework.permissions import BasePermission

from accounts.models import UserRole


class HasRole(BasePermission):
    required_role = None

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return UserRole.objects.filter(
            user_id=user.id,
            role__name=self.required_role
        ).exists()


class IsCustomer(HasRole):
    required_role = "CUSTOMER"


class IsAdmin(HasRole):
    required_role = "ADMIN"


class IsCanteenOwner(HasRole):
    required_role = "CANTEEN_OWNER"

