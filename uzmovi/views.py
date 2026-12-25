import json

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm
from django.core.cache import cache
from django.core.serializers import serialize
from django.db.models import F, Q
from django.forms import modelform_factory
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import MovieForm
from .models import (
    AdminActionLog,
    Aktyor,
    Categoriya,
    ContentComplaint,
    Davomiyligi,
    Janri,
    Main_banner,
    Mamlakati,
    MissedSearchQuery,
    Movies,
    Multfilmlar,
    Rejisyor,
    Reklama,
    SiteSettings,
    Story,
    Yangiliklar,
    Yili,
    Yosh_chegarasi,
)


def is_admin_user(user):
    return bool(user and user.is_active and (user.is_staff or user.is_superuser))


def admin_guard(view_func):
    return login_required(login_url="/dashboard/login/")(
        user_passes_test(is_admin_user, login_url="/dashboard/login/")(view_func)
    )


def get_site_settings():
    obj, _ = SiteSettings.objects.get_or_create(pk=1)
    return obj


def log_admin_action(request, action, target_model, target_name=""):
    AdminActionLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        target_model=target_model,
        target_name=str(target_name)[:200],
    )


def get_client_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def published_filter():
    now = timezone.now()
    return Q(is_published=True) & (Q(publish_at__isnull=True) | Q(publish_at__lte=now))


def nav_context():
    """Navbar dropdown'lari hamda sayt sozlamalari."""
    return {
        "nav_janrlar": Janri.objects.all(),
        "nav_yillar": Yili.objects.all().order_by("-yil"),
        "nav_mamlakatlar": Mamlakati.objects.all(),
        "site_settings": get_site_settings(),
    }


def admin_login_view(request):
    if request.user.is_authenticated and is_admin_user(request.user):
        return redirect("dashboard")

    error = None
    ip = get_client_ip(request)
    cache_key = f"admin_login_fail_{ip}"
    attempts = cache.get(cache_key, 0)

    if attempts >= 5:
        error = "Xato urinishlar ko'payib ketdi. 10 daqiqadan so'ng qayta urinib ko'ring."
        return render(request, "admin_login.html", {"error": error, "blocked": True})

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)

        if user is not None and is_admin_user(user):
            cache.delete(cache_key)
            login(request, user)
            log_admin_action(request, "Kirish (Login)", "Auth", user.username)
            next_url = request.GET.get("next") or "/dashboard/"
            return redirect(next_url)

        attempts += 1
        cache.set(cache_key, attempts, timeout=600)
        qolgan = max(0, 5 - attempts)
        error = f"Login yoki parol noto'g'ri, yoki admin huquqi yo'q. (Qolgan urinishlar: {qolgan})"

    return render(request, "admin_login.html", {"error": error, "blocked": False})


@admin_guard
def admin_logout_view(request):
    log_admin_action(request, "Chiqish (Logout)", "Auth", request.user.username)
    logout(request)
    return redirect("admin_login")


def admin_forgot_password_view(request):
    sent = False
    error = None
    if request.method == "POST":
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                request=request,
                use_https=request.is_secure(),
                email_template_name="registration/password_reset_email.html",
                subject_template_name="registration/password_reset_subject.txt",
            )
            sent = True
        else:
            error = "Email manzilni to'g'ri kiriting."
    else:
        form = PasswordResetForm()

    return render(
        request,
        "admin_forgot_password.html",
        {"form": form, "sent": sent, "error": error},
    )


def home(request):
    site_cfg = get_site_settings()
    if site_cfg.maintenance_mode and not is_admin_user(request.user):
        return render(request, "maintenance.html", {"site_settings": site_cfg}, status=503)

    q = request.GET.get("q", "").strip()
    pub_q = published_filter()

    story = Story.objects.all() if site_cfg.show_stories else []
    main_banner = Main_banner.objects.all() if site_cfg.show_banner else []
    movies = Movies.objects.filter(pub_q).order_by("-id")
    multfilms = Multfilmlar.objects.filter(pub_q).order_by("-id")
    yangiliklar = Yangiliklar.objects.filter(pub_q).order_by("-id") if site_cfg.show_news else []

    if q:
        movies = movies.filter(Q(kino_nomi__icontains=q) | Q(kino_haqida_qisqacha__icontains=q))
        multfilms = multfilms.filter(Q(multfilm_nomi__icontains=q) | Q(multfilm_haqida_qisqacha__icontains=q))
        if not movies.exists() and not multfilms.exists():
            obj, created = MissedSearchQuery.objects.get_or_create(query=q[:150])
            if not created:
                MissedSearchQuery.objects.filter(pk=obj.pk).update(hits=F("hits") + 1)

    reklamas = Reklama.objects.all() if site_cfg.ads_enabled else []
    ads = Reklama.objects.order_by("-id") if site_cfg.ads_enabled else []
    if site_cfg.ads_enabled and reklamas:
        Reklama.objects.filter(pk__in=[r.pk for r in reklamas]).update(views_count=F("views_count") + 1)

    context = {
        "story": story,
        "main_banner": main_banner,
        "movies": movies,
        "multfilms": multfilms,
        "reklamas": reklamas,
        "ads": ads,
        "yangiliklar": yangiliklar,
        "search_query": q,
    }
    context.update(nav_context())
    return render(request, "home.html", context)


# ==================== ADMIN DASHBOARD ====================

@admin_guard
def dashboard_view(request):
    context = {
        "movies_count": Movies.objects.count(),
        "multfilmlar_count": Multfilmlar.objects.count(),
        "story_count": Story.objects.count(),
        "banner_count": Main_banner.objects.count(),
        "janri_count": Janri.objects.count(),
        "categoriya_count": Categoriya.objects.count(),
        "yili_count": Yili.objects.count(),
        "mamlakati_count": Mamlakati.objects.count(),
        "rejisyor_count": Rejisyor.objects.count(),
        "aktyor_count": Aktyor.objects.count(),
        "davomiyligi_count": Davomiyligi.objects.count(),
        "yosh_chegarasi_count": Yosh_chegarasi.objects.count(),
        "reklama_count": Reklama.objects.count(),
        "yangiliklar_count": Yangiliklar.objects.count(),
        "complaints_new_count": ContentComplaint.objects.filter(status="new").count(),
        "recent_movies": Movies.objects.order_by("-id")[:8],
        "recent_multfilmlar": Multfilmlar.objects.order_by("-id")[:8],
        "top_movies": Movies.objects.order_by("-views_count")[:5],
        "top_ads": Reklama.objects.order_by("-clicks_count", "-views_count")[:5],
        "missed_searches": MissedSearchQuery.objects.all()[:8],
        "recent_complaints": ContentComplaint.objects.all()[:8],
        "recent_logs": AdminActionLog.objects.all()[:10],
    }
    context.update(nav_context())
    return render(request, "dashboard.html", context)


@admin_guard
def admin_settings_view(request):
    site_cfg = get_site_settings()
    pwd_form = PasswordChangeForm(user=request.user)
    settings_saved = False
    password_changed = False
    profile_saved = False
    logs_cleared = False
    cache_cleared = False

    log_action_filter = request.GET.get("log_action", "").strip()

    if request.method == "POST":
        form_type = request.POST.get("form_type")

        if form_type == "site_settings":
            site_cfg.site_name = request.POST.get("site_name", "UZMOVI").strip() or "UZMOVI"
            site_cfg.accent_color = request.POST.get("accent_color", "#84bf43").strip() or "#84bf43"
            try:
                sec = int(request.POST.get("default_ad_seconds", 5))
                site_cfg.default_ad_seconds = max(1, min(120, sec))
            except ValueError:
                site_cfg.default_ad_seconds = 5
            site_cfg.ads_enabled = request.POST.get("ads_enabled") == "on"
            site_cfg.show_stories = request.POST.get("show_stories") == "on"
            site_cfg.show_banner = request.POST.get("show_banner") == "on"
            site_cfg.show_news = request.POST.get("show_news") == "on"
            site_cfg.maintenance_mode = request.POST.get("maintenance_mode") == "on"
            site_cfg.maintenance_message = request.POST.get("maintenance_message", "").strip()
            site_cfg.telegram_url = request.POST.get("telegram_url", "").strip() or None
            site_cfg.youtube_url = request.POST.get("youtube_url", "").strip() or None
            site_cfg.tiktok_url = request.POST.get("tiktok_url", "").strip() or None
            site_cfg.instagram_url = request.POST.get("instagram_url", "").strip() or None
            site_cfg.save()
            log_admin_action(request, "Sozlamani yangilash", "SiteSettings", site_cfg.site_name)
            settings_saved = True

        elif form_type == "update_profile":
            request.user.first_name = request.POST.get("first_name", "").strip()
            request.user.last_name = request.POST.get("last_name", "").strip()
            request.user.email = request.POST.get("email", "").strip()
            request.user.save()
            log_admin_action(request, "Profil yangilandi", "User", request.user.username)
            profile_saved = True

        elif form_type == "change_password":
            pwd_form = PasswordChangeForm(user=request.user, data=request.POST)
            if pwd_form.is_valid():
                user = pwd_form.save()
                update_session_auth_hash(request, user)
                log_admin_action(request, "Parol o'zgartirildi", "User", user.username)
                password_changed = True
                pwd_form = PasswordChangeForm(user=request.user)

        elif form_type == "clear_logs":
            AdminActionLog.objects.all().delete()
            log_admin_action(request, "Loglar tozalandi", "AdminActionLog", "Barcha yozuvlar")
            logs_cleared = True

        elif form_type == "clear_cache":
            cache.clear()
            log_admin_action(request, "Kesh tozalandi", "Cache", "Barcha kesh")
            cache_cleared = True

    logs_qs = AdminActionLog.objects.all()
    if log_action_filter:
        logs_qs = logs_qs.filter(action__icontains=log_action_filter)

    context = {
        "site_cfg": site_cfg,
        "pwd_form": pwd_form,
        "settings_saved": settings_saved,
        "password_changed": password_changed,
        "profile_saved": profile_saved,
        "logs_cleared": logs_cleared,
        "cache_cleared": cache_cleared,
        "log_action_filter": log_action_filter,
        "action_logs": logs_qs[:40],
    }
    context.update(nav_context())
    return render(request, "admin_settings.html", context)


@admin_guard
def admin_backup_json(request):
    payload = {
        "exported_at": timezone.now().isoformat(),
        "movies": json.loads(serialize("json", Movies.objects.all())),
        "multfilmlar": json.loads(serialize("json", Multfilmlar.objects.all())),
        "reklama": json.loads(serialize("json", Reklama.objects.all())),
        "yangiliklar": json.loads(serialize("json", Yangiliklar.objects.all())),
        "complaints": json.loads(serialize("json", ContentComplaint.objects.all())),
    }
    log_admin_action(request, "Zaxira nusxa (JSON)", "Backup", "Sayt ma'lumotlari")
    response = HttpResponse(
        json.dumps(payload, indent=2, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = 'attachment; filename="uzmovi_backup.json"'
    return response


@admin_guard
def admin_complaints_view(request):
    if request.method == "POST":
        comp_id = request.POST.get("complaint_id")
        action = request.POST.get("action")
        comp = get_object_or_404(ContentComplaint, pk=comp_id)
        if action == "resolve":
            comp.status = "resolved"
            comp.save()
            log_admin_action(request, "Shikoyat yopildi", "ContentComplaint", comp.content_title)
        elif action == "delete":
            title = comp.content_title
            comp.delete()
            log_admin_action(request, "Shikoyat o'chirildi", "ContentComplaint", title)
        return redirect("admin_complaints")

    context = {
        "complaints": ContentComplaint.objects.all()[:50],
    }
    context.update(nav_context())
    return render(request, "admin_complaints.html", context)


def submit_complaint(request):
    if request.method != "POST":
        return redirect("home")
    ContentComplaint.objects.create(
        content_type=request.POST.get("content_type", "Kino")[:30],
        content_id=int(request.POST.get("content_id") or 0),
        content_title=request.POST.get("content_title", "Noma'lum kontent")[:200],
        reason=request.POST.get("reason", "Video muammosi")[:120],
        message=request.POST.get("message", "").strip(),
    )
    return redirect(request.META.get("HTTP_REFERER") or "home")


def track_ad_click(request, pk):
    ad = get_object_or_404(Reklama, pk=pk)
    Reklama.objects.filter(pk=ad.pk).update(clicks_count=F("clicks_count") + 1)
    if ad.havola:
        return redirect(ad.havola)
    return redirect("reklama_detail", id=ad.pk)


# ==================== FILTR SAHIFALARI ====================

def filter_page(request, movies, sarlavha):
    """Janr / Yil / Mamlakat sahifalari uchun umumiy funksiya."""
    movies = movies.filter(published_filter())
    sort = request.GET.get("sort", "sana")
    if sort == "alfavit":
        movies = movies.order_by("kino_nomi")
    else:
        sort = "sana"
        movies = movies.order_by("-id")

    context = {
        "movies": movies,
        "sarlavha": sarlavha,
        "sort": sort,
        "tasodifiy": Movies.objects.filter(published_filter()).order_by("?")[:3],
        "story": Story.objects.all(),
    }
    context.update(nav_context())
    return render(request, "filter_list.html", context)


def movies_by_janr(request, id):
    janr = get_object_or_404(Janri, id=id)
    movies = Movies.objects.filter(janri=janr)
    return filter_page(request, movies, janr.janri)


def movies_by_yil(request, id):
    yil = get_object_or_404(Yili, id=id)
    movies = Movies.objects.filter(yil=yil)
    return filter_page(request, movies, yil.yil)


def movies_by_mamlakat(request, id):
    mamlakat = get_object_or_404(Mamlakati, id=id)
    movies = Movies.objects.filter(mamlakat=mamlakat)
    return filter_page(request, movies, mamlakat.mamlakat)


# ==================== BOSHQA SAHIFALAR ====================

def multfilm_detail(request, id):
    multfilm = get_object_or_404(Multfilmlar, id=id)
    Multfilmlar.objects.filter(pk=multfilm.pk).update(views_count=F("views_count") + 1)
    multfilm.refresh_from_db()
    boshqalar = Multfilmlar.objects.filter(published_filter()).exclude(id=id)[:6]
    context = {
        "multfilm": multfilm,
        "boshqalar": boshqalar,
    }
    context.update(nav_context())
    return render(request, "multfilm_detail.html", context)


def reklama_detail(request, id):
    reklama = get_object_or_404(Reklama, id=id)
    Reklama.objects.filter(pk=reklama.pk).update(views_count=F("views_count") + 1)
    reklama.refresh_from_db()
    boshqalar = Reklama.objects.exclude(id=id)[:5]
    context = {
        "reklama": reklama,
        "boshqalar": boshqalar,
    }
    context.update(nav_context())
    return render(request, "reklama_detail.html", context)


def yangilik_detail(request, id):
    yangilik = get_object_or_404(Yangiliklar, id=id)
    boshqalar = Yangiliklar.objects.filter(published_filter()).exclude(id=id)[:5]
    context = {
        "yangilik": yangilik,
        "boshqalar": boshqalar,
    }
    context.update(nav_context())
    return render(request, "yangilik_detail.html", context)


def splash(request):
    return render(request, "splash.html")


def navigation(request):
    story = Story.objects.all()
    context = {"story": story}
    context.update(nav_context())
    return render(request, "navigation.html", context)


def detail_view(request, id):
    movies = get_object_or_404(Movies, id=id)
    Movies.objects.filter(pk=movies.pk).update(views_count=F("views_count") + 1)
    movies.refresh_from_db()
    story = Story.objects.all()
    context = {"movies": movies, "story": story}
    context.update(nav_context())
    return render(request, "detail_view.html", context)


@admin_guard
def movie_create(request):
    if request.method == "POST":
        form = MovieForm(request.POST, request.FILES)
        if form.is_valid():
            movie = form.save()
            log_admin_action(request, "Qo'shildi", "Movies", movie.kino_nomi)
            return redirect("dashboard")
    else:
        form = MovieForm()

    context = {
        "form": form,
        "page_title": "Yangi kino qo'shish",
        "submit_label": "Saqlash",
    }
    context.update(nav_context())
    return render(request, "movie_form.html", context)


@admin_guard
def movie_edit(request, pk):
    movie = get_object_or_404(Movies, pk=pk)
    if request.method == "POST":
        form = MovieForm(request.POST, request.FILES, instance=movie)
        if form.is_valid():
            updated = form.save()
            log_admin_action(request, "Tahrirlandi", "Movies", updated.kino_nomi)
            return redirect("dashboard")
    else:
        form = MovieForm(instance=movie)

    context = {
        "form": form,
        "movie": movie,
        "page_title": f"Tahrirlash: {movie.kino_nomi}",
        "submit_label": "Yangilash",
    }
    context.update(nav_context())
    return render(request, "movie_form.html", context)


ADMIN_MODELS = {
    "movies": ("Kinolar (Movies)", Movies),
    "multfilmlar": ("Multfilmlar", Multfilmlar),
    "story": ("Story", Story),
    "main_banner": ("Main Banner", Main_banner),
    "reklama": ("Reklama", Reklama),
    "ads": ("Ads", Reklama),
    "yangiliklar": ("Yangiliklar", Yangiliklar),
    "janri": ("Janri", Janri),
    "categoriya": ("Categoriya", Categoriya),
    "yili": ("Yili", Yili),
    "mamlakati": ("Mamlakati", Mamlakati),
    "rejisyor": ("Rejisyor", Rejisyor),
    "aktyor": ("Aktyor", Aktyor),
    "davomiyligi": ("Davomiyligi", Davomiyligi),
    "yosh_chegarasi": ("Yosh chegarasi", Yosh_chegarasi),
}


@admin_guard
def admin_model_list(request, model_name):
    title, model = ADMIN_MODELS[model_name]

    if request.method == "POST":
        bulk_action = request.POST.get("bulk_action")
        selected_ids = request.POST.getlist("selected_ids")
        if selected_ids:
            qs = model.objects.filter(pk__in=selected_ids)
            if bulk_action == "delete":
                count = qs.count()
                qs.delete()
                log_admin_action(request, "Ommaviy o'chirish", title, f"{count} ta yozuv")
            elif bulk_action == "publish" and hasattr(model, "is_published"):
                count = qs.update(is_published=True)
                log_admin_action(request, "Ommaviy nashr", title, f"{count} ta yozuv")
            elif bulk_action == "unpublish" and hasattr(model, "is_published"):
                count = qs.update(is_published=False)
                log_admin_action(request, "Ommaviy yashirish", title, f"{count} ta yozuv")
        return redirect("admin_model_list", model_name=model_name)

    items = model.objects.all().order_by("-id")
    context = {
        "model_name": model_name,
        "page_title": title,
        "items": items,
    }
    context.update(nav_context())
    return render(request, "admin_model_list.html", context)


@admin_guard
def admin_model_form(request, model_name, pk=None):
    title, model = ADMIN_MODELS[model_name]
    FormClass = modelform_factory(model, fields="__all__")
    instance = get_object_or_404(model, pk=pk) if pk else None

    if request.method == "POST":
        form = FormClass(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            saved_obj = form.save()
            action_label = "Tahrirlandi" if pk else "Qo'shildi"
            log_admin_action(request, action_label, title, str(saved_obj))
            return redirect("admin_model_list", model_name=model_name)
    else:
        form = FormClass(instance=instance)

    context = {
        "model_name": model_name,
        "page_title": f"{title} — {'Tahrirlash' if pk else 'Yangi qo‘shish'}",
        "form": form,
        "instance": instance,
    }
    context.update(nav_context())
    return render(request, "admin_model_form.html", context)


@admin_guard
def admin_model_delete(request, model_name, pk):
    title, model = ADMIN_MODELS[model_name]
    instance = get_object_or_404(model, pk=pk)
    if request.method == "POST":
        obj_name = str(instance)
        instance.delete()
        log_admin_action(request, "O'chirildi", title, obj_name)
    return redirect("admin_model_list", model_name=model_name)


@admin_guard
def admin_quick_add(request, model_name):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Faqat POST so'rov qabul qilinadi."}, status=405)

    if model_name not in ADMIN_MODELS:
        return JsonResponse({"ok": False, "error": "Bunday model topilmadi."}, status=404)

    title, model = ADMIN_MODELS[model_name]
    value = request.POST.get("value", "").strip()
    image_file = request.FILES.get("image")

    if not value:
        return JsonResponse({"ok": False, "error": "Qiymat kiritilmadi."}, status=400)

    field_map = {
        "janri": "janri",
        "categoriya": "kino_categoriyasi",
        "yili": "yil",
        "mamlakati": "mamlakat",
        "rejisyor": "rejisyor_nomi",
        "aktyor": "aktyor_nomi",
        "davomiyligi": "davomiyligi",
        "yosh_chegarasi": "yosh_chegarasi",
    }

    image_field_map = {
        "rejisyor": "rejisyor_rasmi",
        "aktyor": "aktyor_rasmi",
    }

    field_name = field_map.get(model_name)
    if not field_name or not hasattr(model, field_name):
        for f in model._meta.fields:
            if f.name != "id":
                field_name = f.name
                break

    create_kwargs = {field_name: value}
    img_field = image_field_map.get(model_name)
    if img_field and image_file and hasattr(model, img_field):
        create_kwargs[img_field] = image_file

    try:
        obj = model.objects.create(**create_kwargs)
        log_admin_action(request, "Tezkor qo'shildi", title, str(obj))
        return JsonResponse({
            "ok": True,
            "id": obj.pk,
            "text": str(obj),
            "has_image": bool(img_field and getattr(obj, img_field, None)),
        })
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)[cite: 1]