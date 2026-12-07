from django.conf import settings


def ad_tags(request):
    return {"META_PIXEL_ID": settings.META_PIXEL_ID, "GOOGLE_TAG_ID": settings.GOOGLE_TAG_ID}
