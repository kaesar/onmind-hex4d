"""Django ORM entity for role persistence.

Persistence entities are the *infrastructure* representation of a role; the
domain's pure `Role` model is mapped to/from this by the repository adapter.
"""
from django.db import models


class RoleEntity(models.Model):
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "hex4d_role"
        verbose_name = "Role"
        verbose_name_plural = "Roles"

    def __str__(self) -> str:
        return self.name
