
from django.db import models


class User(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    email = models.CharField(max_length=255, null=True, blank=True, unique=True)
    phone = models.CharField(max_length=255, null=True, blank=True, unique=True)
    created_at = models.DateTimeField(null=True, blank=True)
    password = models.CharField(max_length=255, null=True, blank=True)
    is_active = models.BooleanField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "users"
        
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def __str__(self):
        return self.email or f"User {self.id}"


class Role(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255, null=True, blank=True, unique=True)
    description = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "roles"

    def __str__(self):
        return self.name or f"Role {self.id}"


class UserRole(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="user_id",
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.DO_NOTHING,
        db_column="role_id",
    )

    pk = models.CompositePrimaryKey("user_id", "role_id")

    class Meta:
        managed = False
        db_table = "user_roles"


class AuditLog(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="user_id",
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "audit_logs"

    def __str__(self):
        return self.action or f"AuditLog {self.id}"
