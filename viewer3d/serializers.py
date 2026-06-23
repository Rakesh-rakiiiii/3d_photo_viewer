from rest_framework import serializers

from .models import ProductModel


class ProductModelSerializer(serializers.ModelSerializer):
    glb_url = serializers.SerializerMethodField()
    obj_url = serializers.SerializerMethodField()
    cleaned_image_url = serializers.SerializerMethodField()
    source_image_url = serializers.SerializerMethodField()

    class Meta:
        model = ProductModel
        fields = [
            "id",
            "title",
            "status",
            "error_message",
            "description",
            "source_image_url",
            "cleaned_image_url",
            "glb_url",
            "obj_url",
            "created_at",
            "updated_at",
        ]

    def _build_url(self, file_field):
        request = self.context.get("request")
        if not file_field:
            return None
        url = file_field.url
        if request is not None:
            return request.build_absolute_uri(url)
        return url

    def get_glb_url(self, obj):
        return self._build_url(obj.glb_file)

    def get_obj_url(self, obj):
        return self._build_url(obj.obj_file)

    def get_cleaned_image_url(self, obj):
        return self._build_url(obj.cleaned_image)

    def get_source_image_url(self, obj):
        return self._build_url(obj.source_image)
