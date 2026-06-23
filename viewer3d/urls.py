# from django.urls import path

# from . import views

# app_name = "viewer3d"

# urlpatterns = [
#     path("", views.index, name="index"),
#     path("api/upload/", views.upload_image, name="upload"),
#     path("api/status/<uuid:job_id>/", views.job_status, name="status"),
#     path("api/jobs/", views.job_list, name="job_list"),
# ]

from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/upload/", views.UploadImageView.as_view(), name="upload-image"),
    path("api/jobs/", views.JobListView.as_view(), name="job-list"),
    path("api/jobs/<int:job_id>/", views.JobStatusView.as_view(), name="job-status"),

    # ✅ Add this — your frontend polls /api/status/<job_id>/
    path("api/status/<uuid:job_id>/", views.JobStatusView.as_view(), name="job-status-poll"),
]