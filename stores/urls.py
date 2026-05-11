from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import StoreViewSet, EmployeeViewSet

router = DefaultRouter()
router.register(r'stores', StoreViewSet, basename='store')
router.register(r'employees', EmployeeViewSet, basename='employee')

urlpatterns = [
    path('', include(router.urls)),
]
