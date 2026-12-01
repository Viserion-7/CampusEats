from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from inventory.models import Inventory, InventoryMovement


class Command(BaseCommand):
    help = "Reset restaurant inventory to daily opening stock."

    def handle(self, *args, **options):
        today = timezone.localdate()

        inventories = Inventory.objects.select_related(
            'menu_item'
        ).filter(
            menu_item__restaurant__is_active=True
        ).exclude(
            last_daily_reset_date=today
        )

        reset_count = 0

        for inventory in inventories:
            with transaction.atomic():
                inventory = Inventory.objects.select_for_update().get(
                    pk=inventory.pk
                )

                if inventory.last_daily_reset_date == today:
                    continue

                old_quantity = inventory.quantity
                new_quantity = inventory.daily_stock_quantity
                difference = new_quantity - old_quantity

                inventory.quantity = new_quantity
                inventory.last_daily_reset_date = today
                inventory.save()

                item = inventory.menu_item
                item.is_available = new_quantity > 0
                item.save(update_fields=['is_available'])

                if difference != 0:
                    InventoryMovement.objects.create(
                        menu_item=item,
                        movement_type=InventoryMovement.MovementType.DAILY_RESET,
                        quantity_change=difference,
                        balance_after=new_quantity,
                        note=f'Daily stock reset for {today}'
                    )

                reset_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Daily stock reset completed. {reset_count} items processed.'
            )
        )