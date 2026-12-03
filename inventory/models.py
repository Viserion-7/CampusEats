from django.db import models
from django.db.models import Q
from menu.models import MenuItem


class Inventory(models.Model):

    menu_item = models.OneToOneField(
        MenuItem,
        on_delete=models.CASCADE,
        related_name='inventory'
    )

    quantity = models.PositiveIntegerField(default=50)

    daily_stock_quantity = models.PositiveIntegerField(default=100)

    last_daily_reset_date = models.DateField(null=True, blank=True)

    low_stock_threshold = models.PositiveIntegerField(default=5)

    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_low_stock(self):
        return self.quantity <= self.low_stock_threshold

    def __str__(self):
        return f"{self.menu_item.name}: {self.quantity}"


class InventoryMovement(models.Model):

    class MovementType(models.TextChoices):
        RESTOCK = 'RESTOCK', 'Restock'
        ORDER = 'ORDER', 'Order Consumption'
        RESTORE = 'RESTORE', 'Cancellation Restore'
        ADJUSTMENT = 'ADJUSTMENT', 'Manual Adjustment'
        DAILY_RESET = 'DAILY_RESET', 'Daily Stock Reset'

    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.PROTECT,
        related_name='stock_movements'
    )

    movement_type = models.CharField(
        max_length=15,
        choices=MovementType.choices
    )

    quantity_change = models.IntegerField()

    balance_after = models.PositiveIntegerField()

    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='inventory_movements'
    )

    changed_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    note = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=~Q(quantity_change=0),
                name='inventory_movement_nonzero'
            )
        ]

    def __str__(self):
        return f"{self.menu_item.name}: {self.quantity_change}"