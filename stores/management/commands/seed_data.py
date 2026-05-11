from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction

from stores.models import Store, Employee
from schedules.models import ShiftTemplate

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed initial data: stores, users, employees, and shift templates'

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write('Starting data seeding...')

        manager_user = self.create_manager()
        store = self.create_store(manager_user)
        employees = self.create_employees(store)
        self.create_shift_templates(store)

        self.stdout.write(self.style.SUCCESS('Data seeding completed successfully!'))
        self.stdout.write(f'\nManager account: {manager_user.username} / password: manager123')
        self.stdout.write(f'Store: {store.name}')
        self.stdout.write('\nEmployee accounts:')
        for emp in employees:
            self.stdout.write(f'  - {emp.user.username} / password: employee123')

    def create_manager(self):
        self.stdout.write('Creating manager user...')

        manager, created = User.objects.get_or_create(
            username='manager01',
            defaults={
                'email': 'manager01@example.com',
                'first_name': '张',
                'last_name': '店长',
                'role': 'manager',
                'phone': '13800138001',
                'is_staff': True,
                'is_active': True,
            }
        )

        if created:
            manager.set_password('manager123')
            manager.save()
            self.stdout.write(self.style.SUCCESS('Manager user created'))
        else:
            self.stdout.write('Manager user already exists')

        return manager

    def create_store(self, manager):
        self.stdout.write('Creating store...')

        store, created = Store.objects.get_or_create(
            name='中心广场店',
            defaults={
                'address': '上海市浦东新区中心广场101号',
                'manager': manager,
                'is_active': True,
            }
        )

        if created:
            self.stdout.write(self.style.SUCCESS('Store created'))
        else:
            self.stdout.write('Store already exists')

        return store

    def create_employees(self, store):
        self.stdout.write('Creating employees...')

        employee_data = [
            {
                'username': 'employee01',
                'email': 'employee01@example.com',
                'first_name': '李',
                'last_name': '小明',
                'phone': '13800138002',
                'hourly_rate': 25.00,
                'position': '服务员',
            },
            {
                'username': 'employee02',
                'email': 'employee02@example.com',
                'first_name': '王',
                'last_name': '小红',
                'phone': '13800138003',
                'hourly_rate': 28.00,
                'position': '收银员',
            },
            {
                'username': 'employee03',
                'email': 'employee03@example.com',
                'first_name': '赵',
                'last_name': '大厨',
                'phone': '13800138004',
                'hourly_rate': 35.00,
                'position': '厨师',
            },
        ]

        employees = []

        for data in employee_data:
            user, user_created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'email': data['email'],
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'role': 'employee',
                    'phone': data['phone'],
                    'is_active': True,
                }
            )

            if user_created:
                user.set_password('employee123')
                user.save()

            employee, emp_created = Employee.objects.get_or_create(
                user=user,
                defaults={
                    'store': store,
                    'hourly_rate': data['hourly_rate'],
                    'position': data['position'],
                    'is_active': True,
                }
            )

            employees.append(employee)

            if user_created or emp_created:
                self.stdout.write(self.style.SUCCESS(f'Employee {data["username"]} created'))
            else:
                self.stdout.write(f'Employee {data["username"]} already exists')

        return employees

    def create_shift_templates(self, store):
        self.stdout.write('Creating shift templates...')

        shift_data = [
            {
                'name': '早班',
                'start_time': '08:00',
                'end_time': '16:00',
            },
            {
                'name': '中班',
                'start_time': '12:00',
                'end_time': '20:00',
            },
            {
                'name': '晚班',
                'start_time': '16:00',
                'end_time': '00:00',
            },
            {
                'name': '晚班2',
                'start_time': '18:00',
                'end_time': '02:00',
            },
        ]

        for data in shift_data:
            template, created = ShiftTemplate.objects.get_or_create(
                store=store,
                name=data['name'],
                defaults={
                    'start_time': data['start_time'],
                    'end_time': data['end_time'],
                    'is_active': True,
                }
            )

            if created:
                self.stdout.write(self.style.SUCCESS(f'Shift template {data["name"]} created'))
            else:
                self.stdout.write(f'Shift template {data["name"]} already exists')
