from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ShiftTemplateViewSet, ScheduleViewSet

router = DefaultRouter()
router.register(r'shift-templates', ShiftTemplateViewSet, basename='shift-template')
router.register(r'schedules', ScheduleViewSet, basename='schedule')

urlpatterns = [
    path('', include(router.urls)),
]
