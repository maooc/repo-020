from rest_framework import serializers
from .models import Store, Employee
from users.serializers import UserSerializer


class StoreSerializer(serializers.ModelSerializer):
    manager_name = serializers.SerializerMethodField()

    class Meta:
        model = Store
        fields = ['id', 'name', 'address', 'manager', 'manager_name', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_manager_name(self, obj):
        if obj.manager:
            return obj.manager.get_full_name() or obj.manager.username
        return None


class EmployeeSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.IntegerField(write_only=True, required=False)
    store_name = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = ['id', 'user', 'user_id', 'store', 'store_name', 'hourly_rate', 'position', 'is_active']
        read_only_fields = ['id', 'user', 'store_name']

    def get_store_name(self, obj):
        return obj.store.name if obj.store else None


class EmployeeListSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', read_only=True)
    phone = serializers.CharField(source='user.phone', read_only=True)

    class Meta:
        model = Employee
        fields = ['id', 'username', 'full_name', 'email', 'phone', 'hourly_rate', 'position', 'is_active']
        read_only_fields = ['id', 'username', 'full_name', 'email', 'phone']

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
