from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),

    path("login/", views.AppLoginView.as_view(), name="login"),
    path("logout/", views.AppLogoutView.as_view(), name="logout"),
    path("register/", views.register_view, name="register"),

    path("profile/", views.profile_view, name="profile"),
    path("account/delete/", views.account_delete_view, name="account_delete"),

    path("tasks/", views.task_list_view, name="task_list"),
    path("tasks/new/", views.task_create_view, name="task_create"),
    path("tasks/<int:pk>/", views.task_detail_view, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_edit_view, name="task_edit"),
    path("tasks/<int:pk>/delete/", views.task_delete_view, name="task_delete"),
    path("tasks/<int:pk>/toggle-done/", views.task_toggle_done_view, name="task_toggle_done"),

    path("courses/", views.course_list_view, name="course_list"),
    path("courses/new/", views.course_create_view, name="course_create"),
    path("courses/<int:pk>/edit/", views.course_edit_view, name="course_edit"),
    path("courses/<int:pk>/delete/", views.course_delete_view, name="course_delete"),
]
