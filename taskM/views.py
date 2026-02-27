from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .forms import CourseForm, ProfileForm, RegisterForm, TaskForm, TaskNoteForm
from .models import Course, Task, UserProfile


class AppLoginView(LoginView):
    template_name = "auth/login.html"


class AppLogoutView(LogoutView):
    next_page = "login"


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        UserProfile.objects.get_or_create(user=user)
        login(request, user)
        messages.success(request, "Account created. Welcome!")
        return redirect("dashboard")

    return render(request, "auth/register.html", {"form": form})


@login_required
def dashboard_view(request):
    user = request.user
    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    priority = (request.GET.get("priority") or "").strip()

    courses = Course.objects.filter(user=user).order_by("code")
    tasks_qs = Task.objects.filter(user=user).select_related("course")

    if q:
        tasks_qs = tasks_qs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(course__code__icontains=q)
            | Q(course__title__icontains=q)
        )
    if status:
        tasks_qs = tasks_qs.filter(status=status)
    if priority:
        tasks_qs = tasks_qs.filter(priority=priority)

    tasks = list(tasks_qs.order_by("status", "due_date", "-updated_at"))

    grouped = [(c, [t for t in tasks if t.course_id == c.id]) for c in courses]
    unassigned = [t for t in tasks if t.course_id is None]

    return render(
        request,
        "dashboard/board.html",
        {"grouped": grouped, "unassigned": unassigned, "filters": {"q": q, "status": status, "priority": priority}},
    )


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=profile)

    return render(request, "account/profile.html", {"form": form, "profile": profile})


@login_required
@require_http_methods(["GET", "POST"])
def account_delete_view(request):
    if request.method == "POST":
        password = (request.POST.get("password") or "").strip()
        if not password:
            messages.error(request, "Please enter your password to confirm.")
            return redirect("account_delete")

        if not request.user.check_password(password):
            messages.error(request, "Incorrect password.")
            return redirect("account_delete")

        request.user.delete()
        messages.success(request, "Your account has been deleted.")
        return redirect("login")

    return render(request, "account/account_delete.html")


@login_required
def task_list_view(request):
    user = request.user
    qs = Task.objects.filter(user=user).select_related("course").order_by("due_date")
    courses = Course.objects.filter(user=user).order_by("code")
    return render(request, "tasks/task_list.html", {"tasks": qs, "courses": courses, "filters": {}})


@login_required
def task_create_view(request):
    user = request.user
    courses = Course.objects.filter(user=user).order_by("code")

    form = TaskForm(request.POST or None, user=user)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.user = user
        task.save()
        messages.success(request, "Task created.")
        return redirect("dashboard")

    return render(request, "tasks/task_form.html", {"form": form, "courses": courses, "is_edit": False})


@login_required
def task_edit_view(request, pk: int):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    courses = Course.objects.filter(user=request.user).order_by("code")

    form = TaskForm(request.POST or None, instance=task, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Task updated.")
        return redirect("task_detail", pk=task.id)

    return render(request, "tasks/task_form.html", {"form": form, "courses": courses, "is_edit": True})


@login_required
def task_delete_view(request, pk: int):
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == "POST":
        task.delete()
        messages.success(request, "Task deleted.")
        return redirect("dashboard")

    return render(request, "tasks/task_confirm_delete.html", {"task": task})


@login_required
@require_POST
def task_toggle_done_view(request, pk: int):
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if task.status == Task.Status.DONE:
        task.status = Task.Status.TODO
        task.completed_at = None
        task.save(update_fields=["status", "completed_at", "updated_at"])
        return JsonResponse({"ok": True, "done": False, "message": "Task marked as NOT done.", "completed_at": None})

    now = timezone.localtime(timezone.now())
    task.status = Task.Status.DONE
    task.completed_at = now
    task.save(update_fields=["status", "completed_at", "updated_at"])
    return JsonResponse(
        {
            "ok": True,
            "done": True,
            "message": f"Task marked as done. Completed at {now.strftime('%Y-%m-%d %H:%M')}.",
            "completed_at": now.strftime("%Y-%m-%d %H:%M"),
        }
    )


@login_required
def task_detail_view(request, pk: int):
    task = get_object_or_404(Task.objects.select_related("course"), pk=pk, user=request.user)

    if request.method == "POST":
        form = TaskNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.task = task
            note.user = request.user
            note.save()
            messages.success(request, "Note added.")
            return redirect("task_detail", pk=task.id)
    else:
        form = TaskNoteForm()

    notes = task.notes.all()
    return render(request, "tasks/task_detail.html", {"task": task, "notes": notes, "form": form})


@login_required
def course_list_view(request):
    # annotate task count so you can display “3 tasks”
    courses = (
        Course.objects.filter(user=request.user)
        .annotate(task_count=Count("tasks"))
        .order_by("code")
    )
    return render(request, "courses/course_list.html", {"courses": courses})


@login_required
def course_create_view(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        course = form.save(commit=False)
        course.user = request.user
        course.save()
        messages.success(request, "Course created.")
        return redirect("course_list")
    return render(request, "courses/course_form.html", {"form": form, "is_edit": False})


@login_required
def course_edit_view(request, pk: int):
    course = get_object_or_404(Course, pk=pk, user=request.user)
    form = CourseForm(request.POST or None, instance=course)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Course updated.")
        return redirect("course_list")
    return render(request, "courses/course_form.html", {"form": form, "is_edit": True})


@login_required
@require_http_methods(["GET", "POST"])
def course_delete_view(request, pk: int):
    """
    Delete a course and ALL tasks in it (CASCADE).
    Shows a confirmation page before deletion.
    """
    course = get_object_or_404(Course, pk=pk, user=request.user)

    if request.method == "POST":
        code = course.code
        count = course.tasks.count()
        course.delete()
        messages.success(request, f"Course {code} deleted. {count} related task(s) were also deleted.")
        return redirect("course_list")

    return render(request, "courses/course_confirm_delete.html", {"course": course})
