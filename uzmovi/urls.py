from django.contrib.auth import views as auth_views
from django.urls import include, path
from . import views

urlpatterns = [
    path("", views.splash, name="index"),
    path("home/", views.home, name="home"),

    # Shikoyat va reklama statistikasi
    path("complaint/submit/", views.submit_complaint, name="submit_complaint"),
    path("ad/<int:pk>/click/", views.track_ad_click, name="track_ad_click"),

    # Admin auth, sozlamalar va vositalar
    path("dashboard/login/", views.admin_login_view, name="admin_login"),
    path("dashboard/logout/", views.admin_logout_view, name="admin_logout"),
    path("dashboard/forgot-password/", views.admin_forgot_password_view, name="admin_forgot_password"),
    path(
        "dashboard/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="admin_reset_confirm.html",
            success_url="/dashboard/reset/complete/",
        ),
        name="password_reset_confirm",
    ),
    path(
        "dashboard/reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="admin_reset_complete.html",
        ),
        name="password_reset_complete",
    ),
    path("dashboard/settings/", views.admin_settings_view, name="admin_settings"),
    path("dashboard/complaints/", views.admin_complaints_view, name="admin_complaints"),
    path("dashboard/backup.json", views.admin_backup_json, name="admin_backup_json"),
    path("dashboard/", views.dashboard_view, name="dashboard"),

    # Sayt sahifalari
    path("navigation/", views.navigation, name="navigation"),
    path("detail_view/<int:id>/", views.detail_view, name="detail_view"),
    path("multfilm/<int:id>/", views.multfilm_detail, name="multfilm_detail"),
    path("yangilik/<int:id>/", views.yangilik_detail, name="yangilik_detail"),
    path("reklama/<int:id>/", views.reklama_detail, name="reklama_detail"),
    path("janr/<int:id>/", views.movies_by_janr, name="movies_by_janr"),
    path("yil/<int:id>/", views.movies_by_yil, name="movies_by_yil"),
    path("mamlakat/<int:id>/", views.movies_by_mamlakat, name="movies_by_mamlakat"),

    # Dashboard CRUD
    path("dashboard/movies/add/", views.movie_create, name="movie_create"),
    path("dashboard/movies/<int:pk>/edit/", views.movie_edit, name="movie_edit"),
    path("dashboard/manage/<str:model_name>/", views.admin_model_list, name="admin_model_list"),
    path("dashboard/manage/<str:model_name>/add/", views.admin_model_form, name="admin_model_add"),
    path("dashboard/manage/<str:model_name>/<int:pk>/edit/", views.admin_model_form, name="admin_model_edit"),
    path("dashboard/manage/<str:model_name>/<int:pk>/delete/", views.admin_model_delete, name="admin_model_delete"),
    path("dashboard/quick-add/<str:model_name>/", views.admin_quick_add, name="admin_quick_add"),

    path("auth/", include("authentication.urls")),
]