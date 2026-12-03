document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-instant-search]").forEach(function (input) {
        const targetSelector = input.dataset.target;
        const target = document.querySelector(targetSelector);

        if (!target) return;

        const items = target.querySelectorAll("[data-search-item]");
        const emptyMessage = document.querySelector(
            input.dataset.emptyMessage || ""
        );

        function filterItems() {
            const query = input.value.trim().toLowerCase();
            let visibleCount = 0;

            items.forEach(function (item) {
                const searchableText = item.textContent.toLowerCase();
                const matches = searchableText.includes(query);

                item.hidden = !matches;

                if (matches) visibleCount++;
            });

            if (emptyMessage) {
                emptyMessage.hidden = visibleCount !== 0;
            }
        }

        input.addEventListener("input", filterItems);
        filterItems();
    });
});