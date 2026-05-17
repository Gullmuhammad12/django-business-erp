from .models import Notification

def notifications_context(request):
    if request.user.is_authenticated:
        company = request.user.profile.company
        unread_count = Notification.objects.filter(company=company, user=request.user, is_read=False).count()
        recent = Notification.objects.filter(company=company, user=request.user)[:5]
        return {
            'unread_notifications_count': unread_count,
            'recent_notifications': recent
        }
    return {'unread_notifications_count': 0, 'recent_notifications': []}