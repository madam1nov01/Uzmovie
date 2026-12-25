from django.conf import settings
from django.db import models


class SiteSettings(models.Model):
    site_name = models.CharField(max_length=120, default="UZMOVI")
    accent_color = models.CharField(max_length=20, default="#84bf43")
    default_ad_seconds = models.PositiveIntegerField(default=5)
    ads_enabled = models.BooleanField(default=True)
    show_stories = models.BooleanField(default=True)
    show_banner = models.BooleanField(default=True)
    show_news = models.BooleanField(default=True)
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.CharField(
        max_length=255,
        default="Saytda vaqtinchalik texnik ishlar olib borilmoqda.",
    )
    telegram_url = models.URLField(blank=True, null=True)
    youtube_url = models.URLField(blank=True, null=True)
    tiktok_url = models.URLField(blank=True, null=True)
    instagram_url = models.URLField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sayt sozlamasi"
        verbose_name_plural = "Sayt sozlamalari"

    def __str__(self):
        return f"{self.site_name} sozlamalari"


class AdminActionLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=60)
    target_model = models.CharField(max_length=80)
    target_name = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} — {self.action} ({self.target_model})"


class ContentComplaint(models.Model):
    STATUS_CHOICES = [
        ("new", "Yangi"),
        ("resolved", "Hal qilindi"),
    ]
    content_type = models.CharField(max_length=30, default="Kino")
    content_id = models.PositiveIntegerField(default=0)
    content_title = models.CharField(max_length=200)
    reason = models.CharField(max_length=120)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.content_title} — {self.reason} ({self.get_status_display()})"


class MissedSearchQuery(models.Model):
    query = models.CharField(max_length=150, unique=True)
    hits = models.PositiveIntegerField(default=1)
    last_searched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-hits", "-last_searched_at"]

    def __str__(self):
        return f"{self.query} ({self.hits})"


class Story(models.Model):
    img = models.ImageField(upload_to="story")
    story_nom = models.CharField(max_length=100)

    def __str__(self):
        return self.story_nom


class Main_banner(models.Model):
    img = models.ImageField(upload_to="banner/")
    banner_nom = models.CharField(max_length=100)
    banner_tavsifi = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.banner_nom


class Categoriya(models.Model):
    kino_categoriyasi = models.CharField(max_length=100)

    def __str__(self):
        return self.kino_categoriyasi


class Janri(models.Model):
    janri = models.CharField(max_length=100)

    def __str__(self):
        return self.janri


class Yili(models.Model):
    yil = models.CharField(max_length=100)

    def __str__(self):
        return self.yil


class Mamlakati(models.Model):
    mamlakat = models.CharField(max_length=100)

    def __str__(self):
        return self.mamlakat


class Rejisyor(models.Model):
    rejisyor_nomi = models.CharField(max_length=100)
    rejisyor_rasmi = models.ImageField(upload_to="rejisyor", blank=True, null=True)

    def __str__(self):
        return self.rejisyor_nomi


class Aktyor(models.Model):
    aktyor_nomi = models.CharField(max_length=100)
    aktyor_rasmi = models.ImageField(upload_to="aktyor", blank=True, null=True)

    def __str__(self):
        return self.aktyor_nomi


class Davomiyligi(models.Model):
    davomiyligi = models.CharField(max_length=100)

    def __str__(self):
        return self.davomiyligi


class Yosh_chegarasi(models.Model):
    yosh_chegarasi = models.CharField(max_length=100)

    def __str__(self):
        return self.yosh_chegarasi


class Multfilmlar(models.Model):
    multfilm_rasmi = models.ImageField(upload_to="multfilm", blank=True, null=True)
    multfilm_nomi = models.CharField(max_length=100)
    multfilm_haqida_qisqacha = models.TextField(blank=True, null=True)
    janri = models.ForeignKey(Janri, on_delete=models.CASCADE, blank=True, null=True)
    yil = models.ForeignKey(Yili, on_delete=models.CASCADE, blank=True, null=True)
    mamlakat = models.ForeignKey(Mamlakati, on_delete=models.CASCADE, blank=True, null=True)
    multfilm_categoriyasi = models.ForeignKey(Categoriya, on_delete=models.CASCADE, blank=True, null=True)
    davomiyligi = models.ForeignKey(Davomiyligi, on_delete=models.SET_NULL, null=True, blank=True)
    yosh_chegarasi = models.ForeignKey(Yosh_chegarasi, on_delete=models.SET_NULL, null=True, blank=True)
    rejisyorlar = models.ManyToManyField(Rejisyor, blank=True)
    aktyorlar = models.ManyToManyField(Aktyor, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    publish_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.multfilm_nomi


class Reklama(models.Model):
    reklama_rasmi = models.ImageField(upload_to="reklama")
    reklama_tavsifi = models.CharField(max_length=100)
    havola = models.URLField(blank=True, null=True)
    sekund = models.PositiveIntegerField(default=5)
    views_count = models.PositiveIntegerField(default=0)
    clicks_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.reklama_tavsifi} ({self.sekund}s)"


class Yangiliklar(models.Model):
    yangilik_rasmi = models.ImageField(upload_to="yangilik", blank=True, null=True)
    yangilik_tavsifi = models.CharField(max_length=100)
    is_published = models.BooleanField(default=True)
    publish_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.yangilik_tavsifi


class Movies(models.Model):
    kino_rasmi = models.ImageField(upload_to="kino", blank=True, null=True)
    kino_nomi = models.CharField(max_length=100)
    kino_haqida_qisqacha = models.TextField(blank=True, null=True)
    janri = models.ForeignKey(Janri, on_delete=models.CASCADE, blank=True, null=True)
    yil = models.ForeignKey(Yili, on_delete=models.CASCADE, blank=True, null=True)
    mamlakat = models.ForeignKey(Mamlakati, on_delete=models.CASCADE, blank=True, null=True)
    kino_categoriyasi = models.ForeignKey(Categoriya, on_delete=models.CASCADE, blank=True, null=True)
    davomiyligi = models.ForeignKey(Davomiyligi, on_delete=models.SET_NULL, null=True, blank=True)
    yosh_chegarasi = models.ForeignKey(Yosh_chegarasi, on_delete=models.SET_NULL, null=True, blank=True)
    rejisyorlar = models.ManyToManyField(Rejisyor, blank=True)
    aktyorlar = models.ManyToManyField(Aktyor, blank=True)
    views_count = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=True)
    publish_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.kino_nomi[cite: 3]