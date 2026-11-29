# Run This code in shell
# python manage.py shell

from django.core.management.base import BaseCommand
from accounts.models import User
from restaurants.models import Restaurant
from datetime import time

class Command(BaseCommand):
    help = "Create and configure CampusEats restaurant managers"

    def handle(self, *args, **options):

        PASSWORD = "ChangeThisPassword123!"

        outlets = [
        {
            "name": "B1 Café",
            "username": "b1_manager",
            "email": "manager@b1.com",
            "description": "Campus café serving homemade food and beverages.",
            "location": "IIM Raipur Campus",
            "opening_time": time(10, 0),
            "closing_time": time(20, 0),
        },
        {
            "name": "Amul",
            "username": "amul_manager",
            "email": "manager@amul.com",
            "description": "Campus store offering snacks, packaged food and everyday essentials.",
            "location": "IIM Raipur Campus - Mess/Hostel Area",
            "opening_time": time(10, 0),
            "closing_time": time(3, 0),
        },
        {
            "name": "Nescafé",
            "username": "nescafe_manager",
            "email": "manager@nescafe.com",
            "description": "Campus café serving beverages, snacks and quick refreshments.",
            "location": "IIM Raipur Campus - Mess/Hostel Area",
            "opening_time": time(10, 0),
            "closing_time": time(20, 0),
        },
        {
            "name": "Café Coffee Day",
            "username": "ccd_manager",
            "email": "manager@ccd.com",
            "description": "Campus café serving coffee, beverages and light snacks.",
            "location": "Near Gyanshilla, Academic Block, IIM Raipur",
            "opening_time": time(10, 0),
            "closing_time": time(20, 0),
        },
        {
            "name": "Pizza Box",
            "username": "pizza_manager",
            "email": "manager@pizzabox.com",
            "description": "Campus pizza outlet serving pizzas and other food items during evening and night hours.",
            "location": "IIM Raipur Campus - Mess/Hostel Area",
            "opening_time": time(18, 0),
            "closing_time": time(1, 0),
        },
        ]

        for data in outlets:
            restaurant = Restaurant.objects.get(name__iexact=data["name"])

            manager, created = User.objects.get_or_create(
                username=data["username"],
                defaults={
                    "role": User.Role.RESTAURANT_MANAGER,
                    "first_name": data["name"],
                }
            )

            manager.role = User.Role.RESTAURANT_MANAGER
            manager.set_password(PASSWORD)
            manager.save()

            restaurant.manager = manager
            restaurant.description = data["description"]
            restaurant.location = data["location"]
            restaurant.opening_time = data["opening_time"]
            restaurant.closing_time = data["closing_time"]
            restaurant.is_active = True
            restaurant.save()

            print(
                f"{'Created' if created else 'Updated'}: "
                f"{restaurant.name} -> {manager.username}"
            )

        self.stdout.write(
            self.style.SUCCESS("Manager setup completed successfully.")
        )