from django.test import TestCase
from rest_framework.test import APIClient, APIRequestFactory
from rest_framework import status
from django.contrib.auth import get_user_model

from stores.models import Store, Employee
from stores.permissions import IsStoreOwner

User = get_user_model()


class TestBase(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.client = APIClient()

        self.store1 = Store.objects.create(
            name='门店A',
            address='地址A'
        )
        self.store2 = Store.objects.create(
            name='门店B',
            address='地址B'
        )

        self.manager_store1 = User.objects.create_user(
            username='manager_store1',
            password='testpass123',
            role='manager'
        )
        self.store1.manager = self.manager_store1
        self.store1.save()

        self.manager_store2 = User.objects.create_user(
            username='manager_store2',
            password='testpass123',
            role='manager'
        )
        self.store2.manager = self.manager_store2
        self.store2.save()

        self.employee_store1 = User.objects.create_user(
            username='employee_store1',
            password='testpass123',
            role='employee'
        )
        self.employee_profile_store1 = Employee.objects.create(
            user=self.employee_store1,
            store=self.store1,
            hourly_rate=20.00,
            position='服务员'
        )

        self.employee_store2 = User.objects.create_user(
            username='employee_store2',
            password='testpass123',
            role='employee'
        )
        self.employee_profile_store2 = Employee.objects.create(
            user=self.employee_store2,
            store=self.store2,
            hourly_rate=25.00,
            position='收银员'
        )

        self.inactive_employee_store1 = User.objects.create_user(
            username='inactive_employee',
            password='testpass123',
            role='employee'
        )
        self.inactive_profile_store1 = Employee.objects.create(
            user=self.inactive_employee_store1,
            store=self.store1,
            hourly_rate=18.00,
            position='清洁工',
            is_active=False
        )

        self.user_without_profile = User.objects.create_user(
            username='no_profile',
            password='testpass123',
            role='employee'
        )


class IsStoreOwnerPermissionTests(TestBase):
    def test_has_permission_unauthenticated_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = type('AnonymousUser', (), {'is_authenticated': False})()
        permission = IsStoreOwner()
        result = permission.has_permission(request, None)
        self.assertFalse(result)

    def test_has_permission_manager_returns_true(self):
        request = self.factory.get('/api/employees/')
        request.user = self.manager_store1
        permission = IsStoreOwner()
        result = permission.has_permission(request, None)
        self.assertTrue(result)

    def test_has_permission_employee_with_profile_returns_true(self):
        request = self.factory.get('/api/employees/')
        request.user = self.employee_store1
        permission = IsStoreOwner()
        result = permission.has_permission(request, None)
        self.assertTrue(result)

    def test_has_permission_employee_without_profile_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = self.user_without_profile
        permission = IsStoreOwner()
        result = permission.has_permission(request, None)
        self.assertFalse(result)

    def test_has_object_permission_manager_same_store_returns_true(self):
        request = self.factory.get('/api/employees/')
        request.user = self.manager_store1
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, self.employee_profile_store1)
        self.assertTrue(result)

    def test_has_object_permission_manager_different_store_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = self.manager_store1
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, self.employee_profile_store2)
        self.assertFalse(result)

    def test_has_object_permission_employee_same_store_returns_true(self):
        request = self.factory.get('/api/employees/')
        request.user = self.employee_store1
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, self.employee_profile_store1)
        self.assertTrue(result)

    def test_has_object_permission_employee_different_store_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = self.employee_store1
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, self.employee_profile_store2)
        self.assertFalse(result)

    def test_has_object_permission_employee_without_profile_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = self.user_without_profile
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, self.employee_profile_store1)
        self.assertFalse(result)

    def test_has_object_permission_object_without_store_returns_false(self):
        request = self.factory.get('/api/employees/')
        request.user = self.manager_store1
        obj_without_store = type('NoStoreObj', (), {'store': None})()
        permission = IsStoreOwner()
        result = permission.has_object_permission(request, None, obj_without_store)
        self.assertFalse(result)


class EmployeeViewSetListTests(TestBase):
    def test_manager_can_only_see_own_store_employees(self):
        self.client.force_authenticate(user=self.manager_store1)
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data.get('results', response.data)
        usernames = [emp['username'] for emp in results]
        
        self.assertIn('employee_store1', usernames)
        self.assertNotIn('employee_store2', usernames)

    def test_employee_can_only_see_own_store_employees(self):
        self.client.force_authenticate(user=self.employee_store1)
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data.get('results', response.data)
        usernames = [emp['username'] for emp in results]
        
        self.assertIn('employee_store1', usernames)
        self.assertNotIn('employee_store2', usernames)

    def test_inactive_employees_not_in_list(self):
        self.client.force_authenticate(user=self.manager_store1)
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data.get('results', response.data)
        usernames = [emp['username'] for emp in results]
        
        self.assertIn('employee_store1', usernames)
        self.assertNotIn('inactive_employee', usernames)

    def test_unauthenticated_user_access_denied(self):
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_without_profile_access_denied(self):
        self.client.force_authenticate(user=self.user_without_profile)
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_store2_sees_only_store2_employees(self):
        self.client.force_authenticate(user=self.manager_store2)
        response = self.client.get('/api/employees/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        results = response.data.get('results', response.data)
        usernames = [emp['username'] for emp in results]
        
        self.assertIn('employee_store2', usernames)
        self.assertNotIn('employee_store1', usernames)


class EmployeeViewSetMeTests(TestBase):
    def test_employee_with_profile_returns_own_profile(self):
        self.client.force_authenticate(user=self.employee_store1)
        response = self.client.get('/api/employees/me/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.assertEqual(response.data['id'], self.employee_profile_store1.id)
        self.assertEqual(response.data['user']['username'], 'employee_store1')
        self.assertEqual(response.data['hourly_rate'], '20.00')
        self.assertEqual(response.data['position'], '服务员')

    def test_manager_without_employee_profile_returns_error(self):
        self.client.force_authenticate(user=self.manager_store1)
        response = self.client.get('/api/employees/me/')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], '用户没有员工资料')

    def test_employee_without_profile_returns_404(self):
        self.client.force_authenticate(user=self.user_without_profile)
        response = self.client.get('/api/employees/me/')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error'], '用户没有员工资料')

    def test_unauthenticated_user_access_denied(self):
        response = self.client.get('/api/employees/me/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_manager_with_employee_profile_can_access_me(self):
        manager_with_profile = User.objects.create_user(
            username='manager_with_profile',
            password='testpass123',
            role='manager'
        )
        store3 = Store.objects.create(
            name='门店C',
            address='地址C',
            manager=manager_with_profile
        )
        Employee.objects.create(
            user=manager_with_profile,
            store=store3,
            hourly_rate=50.00,
            position='店长'
        )
        
        self.client.force_authenticate(user=manager_with_profile)
        response = self.client.get('/api/employees/me/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['username'], 'manager_with_profile')
