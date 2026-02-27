from django.conf import settings
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=80, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user_id})"

    @property
    def initials(self) -> str:
        base = (self.display_name or getattr(self.user, "username", "") or "").strip()
        if not base:
            return "U"
        return base[:2].upper()


class Course(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="courses")
    code = models.CharField(max_length=20)
    title = models.CharField(max_length=120)
    semester = models.CharField(max_length=40, blank=True, null=True)

    class Meta:
        unique_together = ("user", "code")
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.title}"


class Task(models.Model):
    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        TODO = "todo", "To-do"
        DOING = "doing", "Doing"
        DONE = "done", "Done"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tasks")

    # ✅ delete course -> delete related tasks
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="tasks", null=True, blank=True)

    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    due_date = models.DateTimeField()

    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.TODO)

    completed_at = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date", "-updated_at"]

    def __str__(self):
        return self.title

    @property
    def is_due_soon(self):
        if not self.due_date:
            return False
        now = timezone.now()
        return now <= self.due_date <= (now + timezone.timedelta(hours=48))


class TaskNote(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="notes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="task_notes")
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note({self.task_id})"
