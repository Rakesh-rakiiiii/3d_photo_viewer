from django.shortcuts import render
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import ProductModel
from .serializers import ProductModelSerializer
from .tasks import start_reconstruction_job


def index(request):
    #use for Render the UI in browser

    return render(request, "viewer3d/index.html")


# ──────────────────────────────────────────────
# POST /api/upload/
# Was: @api_view(["POST"]) upload_image
# ──────────────────────────────────────────────
class UploadImageView(generics.CreateAPIView):
    """
    Accepts a multipart/form-data POST with an "image" file field.
    Creates a ProductModel job, starts background reconstruction,
    and returns the job id + status for polling.
    """
    serializer_class = ProductModelSerializer
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        image_file = request.FILES.get("image")
        if not image_file:
            return Response(
                {"error": "No image file provided. Use form field name 'image'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        title = request.data.get("title", "")

        product = ProductModel.objects.create(source_image=image_file, title=title)
        start_reconstruction_job(product.id)

        serializer = self.get_serializer(product, context={"request": request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# ──────────────────────────────────────────────
# GET /api/jobs/<job_id>/
# Was: @api_view(["GET"]) job_status
# ──────────────────────────────────────────────
class JobStatusView(generics.RetrieveAPIView):
    """
    Returns the current status (and result URLs once done) for a job.
    Used by the frontend for polling.
    """
    queryset = ProductModel.objects.all()
    serializer_class = ProductModelSerializer
    lookup_field = "id"
    lookup_url_kwarg = "job_id"

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


# ──────────────────────────────────────────────
# GET /api/jobs/
# Was: @api_view(["GET"]) job_list
# ──────────────────────────────────────────────
class JobListView(generics.ListAPIView):
    """
    Returns recent jobs (most recent first) — useful for a simple
    history/gallery view in the frontend.
    """
    queryset = ProductModel.objects.all()[:20]
    serializer_class = ProductModelSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context

























# from django.shortcuts import render
# from rest_framework import status
# from rest_framework.decorators import api_view
# from rest_framework.response import Response

# from .models import ProductModel
# from .serializers import ProductModelSerializer
# from .tasks import start_reconstruction_job


# def index(request):
#     """
#     Renders the single-page upload + 3D viewer UI.
#     """
#     return render(request, "viewer3d/index.html")


# @api_view(["POST"])
# def upload_image(request):
#     """
#     Accepts a multipart/form-data POST with an "image" file field.
#     Creates a ProductModel job, starts background reconstruction,
#     and returns the job id + status for polling.
#     """
#     image_file = request.FILES.get("image")
#     if not image_file:
#         return Response(
#             {"error": "No image file provided. Use form field name 'image'."},
#             status=status.HTTP_400_BAD_REQUEST,
#         )

#     title = request.data.get("title", "")

#     product = ProductModel.objects.create(source_image=image_file, title=title)
#     start_reconstruction_job(product.id)

#     serializer = ProductModelSerializer(product, context={"request": request})
#     return Response(serializer.data, status=status.HTTP_201_CREATED)


# @api_view(["GET"])
# def job_status(request, job_id):
#     """
#     Returns the current status (and result URLs once done) for a job.
#     Used by the frontend for polling.
#     """
#     try:
#         product = ProductModel.objects.get(id=job_id)
#     except ProductModel.DoesNotExist:
#         return Response({"error": "Job not found."}, status=status.HTTP_404_NOT_FOUND)

#     serializer = ProductModelSerializer(product, context={"request": request})
#     return Response(serializer.data)


# @api_view(["GET"])
# def job_list(request):
#     """
#     Returns recent jobs (most recent first) — useful for a simple
#     history/gallery view in the frontend.
#     """
#     products = ProductModel.objects.all()[:20]
#     serializer = ProductModelSerializer(products, many=True, context={"request": request})
#     return Response(serializer.data)
