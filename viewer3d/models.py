import uuid

from django.db import models


class ProductModel(models.Model):
    """
    Represents one "photo -> 3D model" conversion job.
    """

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("done", "Done"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, blank=True, default="")

    source_image = models.ImageField(upload_to="uploads/")
    cleaned_image = models.ImageField(upload_to="uploads/cleaned/", blank=True, null=True)

    glb_file = models.FileField(upload_to="models/", blank=True, null=True)
    obj_file = models.FileField(upload_to="models/", blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    error_message = models.TextField(blank=True, default="")

    description = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"ProductModel({self.id}) - {self.status}"
